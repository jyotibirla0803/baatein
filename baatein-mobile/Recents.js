import { useCallback, useEffect, useState } from 'react';
import { Pressable, View } from 'react-native';
import { api } from './api';
import { Screen } from './Pages';
import { C, Card, Face, Icon, T, fail } from './ui';

const day = (d) => new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
const clock = (d) => new Date(d).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' });
const length = (s) => `${Math.floor(s / 60)}m ${s % 60}s`;
const ago = (d) => {
  const mins = Math.floor((Date.now() - new Date(d)) / 60000);
  if (mins < 2) return 'Active just now';
  if (mins < 60) return `Active ${mins} minutes ago`;
  const hours = Math.floor(mins / 60);
  return hours < 24 ? `Active ${hours} h ago` : `Active ${Math.floor(hours / 24)} d ago`;
};
const tone = { online: C.good, busy: C.sun, offline: '#AAB4B3' };

export default function Recents({ refresh }) {
  const [list, setList] = useState(null);
  const load = useCallback(() => api('me/recents').then(setList).catch(() => {}), []);
  useEffect(() => { load(); const t = setInterval(load, 10000); return () => clearInterval(t); }, [load]);
  const again = (r) => api('sessions', { host: r.host, kind: r.kind }).then(refresh).catch(fail);
  let shownDay = '';

  return (
    <Screen title="Recents">
      {list?.length === 0 && <T small center style={{ padding: 24 }}>No calls or chats yet.</T>}
      {list?.map((r) => {
        const header = day(r.started) !== shownDay ? (shownDay = day(r.started)) : null;
        return (
          <View key={r.id}>
            {header && <T style={{ fontWeight: '700', marginVertical: 8 }}>{header}</T>}
            <Card style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
              <View style={{ alignItems: 'center', gap: 2 }}>
                <Face id={r.avatar} size={52} />
                {r.status && <T small color={r.status === 'offline' ? C.mut : C.good}>{r.status[0].toUpperCase() + r.status.slice(1)}</T>}
              </View>
              <View style={{ flex: 1 }}>
                <T h numberOfLines={1}>{r.name || 'User'}</T>
                <T small>{r.seconds ? length(r.seconds) : 'Not connected'} · {clock(r.started)}{r.cost ? ` · ₹${r.cost}` : ''}</T>
                {r.last_active && r.status === 'offline' && <T small>{ago(r.last_active)}</T>}
                {r.rating && <T small>{'★'.repeat(r.rating)}</T>}
              </View>
              {r.host && (
                <Pressable disabled={r.status !== 'online'} onPress={() => again(r)}
                  accessibilityRole="button" accessibilityLabel={`${r.kind === 'call' ? 'Call' : 'Chat'} again`}
                  style={{ backgroundColor: r.status === 'online' ? C.brand : tone.offline, borderRadius: 28, padding: 14 }}>
                  <Icon name={r.kind === 'call' ? 'call' : 'chatbubble'} color="#fff" />
                </Pressable>
              )}
            </Card>
          </View>
        );
      })}
    </Screen>
  );
}
