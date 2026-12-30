import { useEffect, useRef, useState } from 'react';
import { KeyboardAvoidingView, Pressable, ScrollView, View } from 'react-native';
import { api } from './api';
import CallAudio from './CallAudio';
import Connecting from './Connecting';
import { Btn, C, Face, Field, Icon, T, fail } from './ui';

export default function Session({ session, me, onAccept, onEnd }) {
  const [now, setNow] = useState(Date.now());
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState('');
  const list = useRef(null);
  const path = `sessions/${session.id}/`;
  // Count from the server's elapsed time, so a wrong phone clock cannot cut a call short.
  const base = useRef({ at: Date.now(), elapsed: session.elapsed });
  if (base.current.elapsed !== session.elapsed) base.current = { at: Date.now(), elapsed: session.elapsed };
  const secs = session.connected ? base.current.elapsed + Math.max(0, Math.floor((now - base.current.at) / 1000)) : 0;

  useEffect(() => {
    const load = () => session.kind === 'chat' && api(path + 'messages').then(setMessages).catch(() => {});
    load();
    const clock = setInterval(() => setNow(Date.now()), 1000);
    const poll = setInterval(load, 2000);
    return () => { clearInterval(clock); clearInterval(poll); };
  }, [session.id]);

  const end = () => api(path + 'end', {}).then(onEnd).catch(fail);
  const over = !!session.connected && secs >= session.max_minutes * 60;
  useEffect(() => { if (over) end(); }, [over]);

  const host = me.role === 'host';
  const time = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, '0')}`;
  const report = () => api(path + 'report', { reason: 'Reported in app' }).then(() => onEnd(null)).catch(fail);
  // Before the chat starts, messages go to 'chat'; a reply from the host starts it.
  const send = () => text.trim() && api(path + (session.accepted ? 'messages' : 'chat'), { text })
    .then((m) => { setMessages(m); setText(''); }).catch(fail);
  const centre = { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 12 };

  const other = host ? session.caller : session.host;
  const waiting = !session.accepted;
  if (waiting && session.kind === 'call') return (
    <Connecting me={me} other={other} host={host} kind={session.kind} onEnd={end}
      onAccept={() => api(path + 'accept', {}).then(onAccept).catch(fail)} />
  );

  if (session.kind === 'call') return (
    <View style={{ flex: 1 }}>
      <View style={centre}>
        <Face id={other.avatar} size={128} />
        <T h>{other.name || 'User'}</T>
        <T big>{time}</T>
        <T small>₹{session.rate} per minute</T>
        <CallAudio path={path} onSession={onAccept} />
      </View>
      <Btn icon="call" title="End call" onPress={end} />
      <Btn alt icon="flag-outline" title="Report and block" onPress={report} />
    </View>
  );

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior="padding">
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, marginBottom: 12 }}>
        <Face id={other.avatar} size={44} />
        <View style={{ flex: 1 }}><T h>{other.name || 'Chat'}</T><T small>{waiting ? 'Not charged yet' : `${time} · ₹${session.rate}/min`}</T></View>
        <Pressable onPress={report} accessibilityLabel="Report and block" style={{ padding: 8 }}><Icon name="flag-outline" /></Pressable>
        <Btn title={waiting ? (host ? 'Decline' : 'Cancel') : 'End'} onPress={end} style={{ marginTop: 0, minHeight: 40 }} />
      </View>
      {waiting && (
        <T small center style={{ marginBottom: 8 }}>
          {host ? 'Reply to start the chat.' : `Send your message. It’s free until the host replies, then ₹${session.rate}/min.`}
        </T>
      )}
      <ScrollView ref={list} onContentSizeChange={() => list.current?.scrollToEnd()} style={{ flex: 1 }}>
        {messages.map((m, i) => {
          const mine = m.sender_id === me.id;
          return (
            <View key={i} style={{ alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '80%', marginBottom: 8, padding: 12,
              borderRadius: 18, backgroundColor: mine ? C.deep : C.card }}>
              <T color={mine ? '#fff' : C.ink}>{m.text}</T>
            </View>
          );
        })}
      </ScrollView>
      <View style={{ flexDirection: 'row', alignItems: 'flex-end', gap: 8 }}>
        <Field placeholder="Type a message" value={text} onChangeText={setText} maxLength={500} style={{ flex: 1 }} />
        <Btn icon="send" title="Send" onPress={send} style={{ marginTop: 0 }} />
      </View>
    </KeyboardAvoidingView>
  );
}
