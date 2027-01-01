import { useCallback, useEffect, useRef, useState } from 'react';
import { Linking, Pressable, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import * as Store from 'expo-secure-store';
import { api, setToken } from './api';
import Guest from './Guest';
import Home from './Home';
import Edit from './EditProfile';
import Recents from './Recents';
import Monthly from './Monthly';
import { Profile, Settings, Transactions, Wallet } from './Pages';
import Session from './Session';
import { registerPush, clearPush } from './push';
import { Btn, Face, C, Icon, T, fail } from './ui';

export default function App() {
  const [authed, setAuthed] = useState(null);
  const [me, setMe] = useState(null);
  const [active, setActive] = useState(null);
  const [toRate, setToRate] = useState(null);
  const [tab, setTab] = useState('Home');
  const [update, setUpdate] = useState(null);

  const activeRef = useRef(null);

  const logout = useCallback(async () => {
    activeRef.current = null;
    setTab('Home');
    await clearPush();
    await Store.deleteItemAsync('token');
    setToken(null); setMe(null); setActive(null); setToRate(null); setAuthed(false);
  }, []);
  const refresh = useCallback(async () => {
    try {
      const [user, list] = await Promise.all([api('me'), api('sessions')]);
      setMe(user);
      const open = list.find((s) => !s.ended) || null;
      const last = activeRef.current && list.find((s) => s.id === activeRef.current.id);
      if (last?.ended && last.cost && user.role === 'caller') setToRate(last);
      activeRef.current = open;
      setActive(open);
    } catch (e) { if (e.status === 401) logout(); }
  }, [logout]);
  const login = async (token) => {
    await Store.setItemAsync('token', token);
    setToken(token); setAuthed(true);
  };
  useEffect(() => {
    Store.getItemAsync('token').then((t) => { setToken(t); setAuthed(!!t); });
  }, []);
  useEffect(() => {
    api('app/config').then((config) => {
      const current = process.env.EXPO_PUBLIC_APP_VERSION || '0.1.0';
      const parts = (v) => String(v).split('.').slice(0, 3).map((x) => Number.parseInt(x, 10) || 0);
      const a = parts(config.latest_version);
      const b = parts(current);
      // The first part that differs decides, so 0.2.0 is not treated as newer than 1.0.0.
      const at = a.findIndex((n, i) => n !== (b[i] || 0));
      const newer = config.latest_version && at >= 0 && a[at] > (b[at] || 0);
      if (config.force_update || newer) setUpdate(config);
    }).catch(() => {});
  }, []);
  // Polling also shows hosts new sessions, until push notifications are added.
  useEffect(() => {
    if (!authed) return;
    refresh();
    const t = setInterval(refresh, 4000);
    return () => clearInterval(t);
  }, [authed, refresh]);

  const isHost = me?.role === 'host';
  useEffect(() => (isHost ? registerPush() : undefined), [isHost]);

  let screen;
  if (update) screen = (
    <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center', gap: 12, padding: 24 }}>
      <T h center>Update Baatein</T>
      <T small center>{update.force_update ? 'Update to keep using the app.' : 'A newer version is available.'}</T>
      <Btn title="Update now" onPress={() => Linking.openURL(update.store_url || `https://play.google.com/store/apps/details?id=${process.env.EXPO_PUBLIC_ANDROID_PACKAGE || 'com.example.baatein'}`).catch(fail)} />
      {!update.force_update && <Btn alt title="Later" onPress={() => setUpdate(null)} />}
    </View>
  );
  else if (authed === false) screen = <Guest onToken={login} />;
  else if (!me) screen = <><T>Connecting…</T><Btn alt title="Log out" onPress={logout} /></>;
  else if (active) screen = <Session session={active} me={me} onAccept={(s) => { activeRef.current = s; setActive(s); }}
    onEnd={(s) => { activeRef.current = null; setActive(null); if (s?.cost && me.role === 'caller') setToRate(s); refresh(); }} />;
  else if (toRate) screen = (
    <View style={{ flex: 1, justifyContent: 'center', alignItems: 'center', gap: 12 }}>
      <Face id={toRate.host.avatar} size={96} />
      <T h>How was your {toRate.kind}?</T>
      <T small>You paid ₹{toRate.cost}</T>
      <View style={{ flexDirection: 'row' }}>
        {[1, 2, 3, 4, 5].map((n) => (
          <Pressable key={n} accessibilityLabel={`${n} stars`} style={{ padding: 8 }}
            onPress={() => api(`sessions/${toRate.id}/rate`, { stars: n }).catch(() => {}).finally(() => setToRate(null))}>
            <Icon name="star" size={38} color={C.sun} />
          </Pressable>
        ))}
      </View>
      <Btn alt title="Skip" onPress={() => setToRate(null)} />
    </View>
  );
  else {
    const props = { me, refresh, go: setTab, back: () => setTab(tab === 'Profile' ? 'Home' : 'Profile'), onLogout: logout };
    const Page = { Home, Monthly, Recents, Profile, Edit, Wallet, Transactions, Settings }[tab];
    screen = <Page {...props} />;
  }

  return (
    <SafeAreaProvider>
      <SafeAreaView style={{ flex: 1, backgroundColor: C.bg, padding: 16 }}>
        <View style={{ flex: 1 }}>{screen}</View>
        {me && !active && !toRate && ['Home', 'Monthly', 'Recents'].includes(tab) && (
          <View style={{ flexDirection: 'row', borderTopWidth: 1, borderColor: C.line, paddingTop: 8 }}>
            {[['Home', 'home'], ['Monthly', 'calendar'], ['Recents', 'time']].map(([x, icon]) => (
              <Pressable key={x} accessibilityRole="tab" accessibilityState={{ selected: x === tab }}
                onPress={() => setTab(x)} style={{ flex: 1, alignItems: 'center', gap: 2 }}>
                <Icon name={x === tab ? icon : `${icon}-outline`} size={24} color={x === tab ? C.brand : C.mut} />
                <T small color={x === tab ? C.brand : C.mut}>{x}</T>
              </Pressable>
            ))}
          </View>
        )}
      </SafeAreaView>
    </SafeAreaProvider>
  );
}
