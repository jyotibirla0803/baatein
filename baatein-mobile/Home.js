import { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';
import { api } from './api';
import VoiceCheck from './VoiceCheck';
import { Btn, C, Card, Chip, Face, Field, Icon, Pill, T, fail } from './ui';

const row = { flexDirection: 'row', alignItems: 'center', gap: 12 };

export default function Home({ me, go, refresh }) {
  const [hosts, setHosts] = useState([]);
  const [filter, setFilter] = useState('All');
  const [extra, setExtra] = useState({ favourites: [], genders: {} });
  const [who, setWho] = useState('');
  const [query, setQuery] = useState('');
  const host = me.role === 'host';
  const load = useCallback(() => {
    if (host) return;
    api('hosts').then(setHosts).catch(() => {});
    api('me/extra').then(setExtra).catch(() => {});
  }, [host]);
  useEffect(() => { load(); const t = setInterval(load, 10000); return () => clearInterval(t); }, [load]);
  const run = (path, body) => api(path, body).then(refresh).catch(fail);
  const start = (id, kind) => run('sessions', { host: id, kind });
  const fav = (id) => extra.favourites.includes(id);
  const like = (id) => api('favourites', { host: id, on: !fav(id) }).then(load).catch(fail);
  const match = query.trim().toLowerCase();
  const shown = hosts.filter((h) => (filter === 'All' || (filter === 'Star' ? h.rating >= 4.8 : filter === 'Favourites' ? fav(h.id) : h.category === filter))
    && (!who || extra.genders[h.id] === who)
    && (!match || `${h.name} ${h.city}`.toLowerCase().includes(match)));
  const random = () => shown.length ? start(shown[Math.floor(Math.random() * shown.length)].id, 'call')
    : fail(new Error('No hosts are free right now.'));

  return (
    <View style={{ flex: 1 }}>
      <View style={[row, { marginBottom: 14 }]}>
        <T h color={C.brand} style={{ flex: 1, fontSize: 30, lineHeight: 38, fontStyle: 'italic' }}>Baatein</T>
        <Pill balance={me.balance} onPress={() => go('Wallet')} />
        <Pressable onPress={() => go('Profile')} accessibilityLabel="My profile" accessibilityRole="button">
          <Face id={me.avatar} size={44} />
        </Pressable>
      </View>
      <ScrollView showsVerticalScrollIndicator={false}>
        {host ? (
          !me.verified ? <VoiceCheck sent={me.voice_sent} onSent={refresh} /> : !me.rules_accepted ? (
            <Card>
              <T h>Host rules</T>
              {['Keep every conversation respectful. No sexual talk.', 'Never ask for money or gifts.',
                'Never share your number, address or payment ID.', 'Report and end any call that makes you uncomfortable.']
                .map((r) => <T key={r} style={{ marginTop: 8 }}>• {r}</T>)}
              <Btn title="I agree" onPress={() => run('me/rules', {})} />
            </Card>
          ) : (
            <>
              <Card style={{ backgroundColor: C.deep }}>
                <T small color="#CFE3E0">Current earnings</T><T big color="#fff">₹{me.balance}</T>
              </Card>
              <Card>
                <T h color={me.online ? C.good : C.ink}>{me.online ? 'You’re online' : 'You’re offline'}</T>
                <T small>{me.online ? 'Requests wait 60 seconds for you.' : 'Go online to receive calls and chats.'}</T>
                <Btn icon="power" title={me.online ? 'Go offline' : 'Go online'} onPress={() => run('hosts/online', { online: !me.online })} />
              </Card>
              <Btn alt icon="create-outline" title="Complete your public profile" onPress={() => go('Edit')} />
            </>
          )
        ) : (
          <>
            {me.bonus_percent > 0 && (
              <Card style={[row, { backgroundColor: '#3B1F4E' }]}>
                <View style={{ flex: 1 }}><T color="#EBDCF5">Recharge offer</T><T h color={C.sun}>{me.bonus_percent}% cashback</T></View>
                <Btn alt title="Buy now" style={{ marginTop: 0 }} onPress={() => go('Wallet')} />
              </Card>
            )}
            <Card style={[row, { borderColor: C.brand }]}>
              <Icon name="shuffle" size={28} color={C.brand} />
              <View style={{ flex: 1 }}><T style={{ fontWeight: '800' }}>Connect and make friends</T>
                <T small color={C.brand}>₹{me.rates.call}/min</T></View>
              <Btn title="Random call" style={{ marginTop: 0 }} onPress={random} />
            </Card>
            <T h style={{ marginVertical: 6 }}>Featured hosts</T>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }} style={{ marginBottom: 12 }}>
              {['All', 'Favourites', 'Star', 'Friendship', 'Relationship', 'Marriage', 'Confidence', 'Career'].map((x) =>
                <Chip key={x} title={x} on={x === filter} onPress={() => setFilter(x)} />)}
            </ScrollView>
            <Field placeholder="Search name or city" value={query} onChangeText={setQuery} style={{ marginTop: 0, marginBottom: 10 }} />
            <View style={{ flexDirection: 'row', gap: 8, marginBottom: 12 }}>
              {[['', 'Everyone'], ['female', 'Female'], ['male', 'Male']].map(([id, title]) =>
                <Chip key={title} title={title} on={who === id} onPress={() => setWho(id)} />)}
            </View>
            {shown.length === 0 && <T small center style={{ padding: 24 }}>No hosts are free here right now.</T>}
            {shown.map((h) => (
              <Card key={h.id}>
                <View style={{ flexDirection: 'row', gap: 14 }}>
                  <View style={{ alignItems: 'center', gap: 4 }}>
                    <Face id={h.avatar} size={72} online />
                    <T small color={C.good}>Online</T>
                    <View style={[row, { gap: 4 }]}><Icon name="star" size={14} color={C.sun} /><T small>{h.rating ?? 'New'}</T></View>
                  </View>
                  <View style={{ flex: 1 }}>
                    <View style={row}>
                      <T h numberOfLines={1} style={{ flex: 1 }}>{h.name || 'Host'} <T small>· {h.age} Y</T></T>
                      <Pressable onPress={() => like(h.id)} accessibilityLabel={fav(h.id) ? 'Remove favourite' : 'Add favourite'} style={{ padding: 4 }}>
                        <Icon name={fav(h.id) ? 'heart' : 'heart-outline'} size={24} color={C.brand} />
                      </Pressable>
                    </View>
                    <T small>{[h.city, h.language].filter(Boolean).join(' · ')}</T>
                    <T style={{ fontWeight: '800', marginTop: 4 }}>₹{me.rates.call}/min</T>
                    <View style={{ flexDirection: 'row', gap: 8 }}>
                      <Btn icon="call" title="Call" style={{ flex: 1 }} onPress={() => start(h.id, 'call')} />
                      <Btn alt icon="chatbubble-outline" title={`₹${me.rates.chat}`} onPress={() => start(h.id, 'chat')} />
                    </View>
                  </View>
                </View>
                {!!h.bio && <T small style={{ marginTop: 8 }}>“{h.bio}”</T>}
              </Card>
            ))}
          </>
        )}
      </ScrollView>
    </View>
  );
}
