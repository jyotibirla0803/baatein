import { useEffect, useState } from 'react';
import { ScrollView, View } from 'react-native';
import { api, setToken } from './api';
import Login from './Login';
import { Btn, C, Card, Face, Icon, T } from './ui';

const row = { flexDirection: 'row', alignItems: 'center', gap: 12 };

// Visitors can look around; signing in is asked for only when they want to talk.
export default function Guest({ onToken }) {
  const [signIn, setSignIn] = useState(false);
  const [data, setData] = useState({ hosts: [], rates: {} });

  useEffect(() => {
    setToken(null);
    const load = () => api('public/hosts').then(setData).catch(() => {});
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);
  const open = () => setSignIn(true);

  if (signIn) return (
    <View style={{ flex: 1 }}>
      <Btn alt icon="chevron-back" title="Back to hosts" onPress={() => setSignIn(false)} style={{ marginTop: 0, marginBottom: 12 }} />
      <Login onToken={onToken} />
    </View>
  );

  return (
    <View style={{ flex: 1 }}>
      <View style={[row, { marginBottom: 14 }]}>
        <T h color={C.brand} style={{ flex: 1, fontSize: 30, lineHeight: 38, fontStyle: 'italic' }}>Baatein</T>
        <Btn title="Log in" onPress={open} style={{ marginTop: 0, minHeight: 40 }} />
      </View>
      <ScrollView showsVerticalScrollIndicator={false}>
        <Card style={{ backgroundColor: C.deep, borderColor: C.deep }}>
          <T h color="#fff">Someone to talk to, in your language.</T>
          <T small color="#CFE3E0">For adults 18 and over.</T>
        </Card>
        <T h style={{ marginBottom: 10 }}>Online now</T>
        {data.hosts.length === 0 && <T small center style={{ padding: 24 }}>No hosts are online right now. Please check again soon.</T>}
        {data.hosts.map((h) => (
          <Card key={h.id}>
            <View style={row}>
              <Face id={h.avatar} size={60} online />
              <View style={{ flex: 1 }}>
                <T h numberOfLines={1}>{h.name || 'Host'}</T>
                <T small>{[h.language, h.category].filter(Boolean).join(' · ')}</T>
              </View>
              <Icon name="star" size={14} color={C.sun} /><T small>{h.rating ?? 'New'}</T>
            </View>
            <View style={{ flexDirection: 'row', gap: 10 }}>
              <Btn icon="call" title={`Call ₹${data.rates.call}/min`} style={{ flex: 1 }} onPress={open} />
              <Btn alt icon="chatbubble-outline" title={`Chat ₹${data.rates.chat}`} onPress={open} />
            </View>
          </Card>
        ))}
        <Btn alt icon="mic-outline" title="Want to be a host? Join" onPress={open} />
      </ScrollView>
    </View>
  );
}
