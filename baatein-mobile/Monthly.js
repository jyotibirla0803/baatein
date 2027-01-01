import { useCallback, useEffect, useState } from 'react';
import { Alert, View } from 'react-native';
import RazorpayCheckout from 'react-native-razorpay';
import { api } from './api';
import { registerPush } from './push';
import { Screen } from './Pages';
import { Btn, C, Card, Chip, Face, Field, T, fail } from './ui';

const row = { flexDirection: 'row', alignItems: 'center', gap: 12 };
const ask = (title, message, yes, action) =>
  Alert.alert(title, message, [{ text: 'Back' }, { text: yes, style: 'destructive', onPress: action }]);

const Slot = ({ s, children }) => (
  <Card>
    <View style={row}>
      <Face id={s.avatar} size={48} />
      <View style={{ flex: 1 }}>
        <T h>{s.start} to {s.end}</T>
        <T small>{s.host} · {s.language} · every day</T>
      </View>
      <T h color={C.brand}>₹{s.price}</T>
    </View>
    {children}
  </Card>
);

export default function Monthly({ me, refresh }) {
  const host = me.role === 'host';
  const [slots, setSlots] = useState([]);
  const [mine, setMine] = useState([]);
  const [f, set] = useState({ start: '', minutes: 30, price: '900' });
  const load = useCallback(() => {
    api('slots').then(setSlots).catch(() => {});
    if (!host) api('bookings').then(setMine).catch(() => {});
  }, [host]);
  useEffect(() => { load(); const t = setInterval(load, 10000); return () => clearInterval(t); }, [load]);
  const run = (path, body) => api(path, body).then(() => { load(); refresh(); }).catch(fail);
  // Callers need a push token for slot reminders; hosts already register one at sign-in.
  useEffect(() => (!host && mine.length ? registerPush() : undefined), [host, mine.length > 0]);

  // Pays only what the wallet is short of, then books.
  async function payAndBook(s) {
    try {
      const short = s.price - me.balance;
      if (short > 0) {
        const order = await api('wallet/order', { amount: Math.max(50, short) });
        const result = await RazorpayCheckout.open({ ...order, currency: 'INR', name: 'Baatein', theme: { color: C.deep } });
        const { credited } = await api('wallet/verify', result);
        if (!credited) throw new Error('Payment received. Book again once your balance updates.');
      }
      await api('bookings', { slot: s.id });
    } catch (e) {
      fail(new Error(e.description || e.message || 'Payment not completed.'));
    }
    load();
    refresh();
  }

  if (host) return (
    <Screen title="Monthly hire">
      <Card>
        <T h>Add a daily slot</T>
        <Field label="Start time (24 hour)" placeholder="19:30" maxLength={5} value={f.start} onChangeText={(start) => set({ ...f, start })} />
        <T small style={{ marginVertical: 8 }}>Length</T>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          {[15, 30, 60].map((m) => <Chip key={m} title={`${m} min`} on={f.minutes === m} onPress={() => set({ ...f, minutes: m })} />)}
        </View>
        <Field label="Price for 30 days (steps of ₹300)" keyboardType="number-pad" value={f.price} onChangeText={(price) => set({ ...f, price })} />
        <Btn title="Add slot" onPress={() => run('slots', f)} />
      </Card>
      {slots.map((s) => (
        <Slot key={s.id} s={s}>
          <T small color={s.booked_by ? C.good : C.mut} style={{ marginTop: 8 }}>
            {s.booked_by ? `Booked by ${s.booked_by}, ${s.days_left} days left` : 'Free to book'}
          </T>
          {s.booking && <Btn alt title="Cancel booking" onPress={() => ask('Cancel this booking?', 'The caller is refunded for the unused days.', 'Cancel booking',
            () => run(`bookings/${s.booking}/cancel`, {}))} />}
          <Btn alt title="Remove slot" onPress={() => run(`slots/${s.id}/remove`, {})} />
        </Slot>
      ))}
    </Screen>
  );

  return (
    <Screen title="Monthly hire">
      <T small style={{ marginBottom: 10 }}>Book one host at the same time every day for 30 days. Wallet balance: ₹{me.balance}</T>
      {mine.length > 0 && <T h style={{ marginBottom: 8 }}>My bookings</T>}
      {mine.map((b) => (
        <Slot key={b.booking} s={b}>
          <T small style={{ marginTop: 8 }}>{b.days_left} days left{b.now ? ' · Your time is now' : ''}</T>
          {b.now && <Btn icon="call" title="Call now" onPress={() => run(`bookings/${b.booking}/call`, {})} />}
          <Btn alt title="Cancel booking" onPress={() => ask('Cancel booking?', 'Unused days are refunded to your wallet.', 'Cancel booking',
            () => run(`bookings/${b.booking}/cancel`, {}))} />
        </Slot>
      ))}
      <T h style={{ marginVertical: 8 }}>Available slots</T>
      {slots.length === 0 && <T small center style={{ padding: 24 }}>No free slots right now.</T>}
      {slots.map((s) => (
        <Slot key={s.id} s={s}>
          <Btn title={me.balance < s.price ? `Pay ₹${Math.max(50, s.price - me.balance)} and book` : 'Book for 30 days'}
            onPress={() => ask('Book this slot?', `₹${s.price} for ${s.start} to ${s.end} daily, for 30 days.`, 'Book', () => payAndBook(s))} />
        </Slot>
      ))}
    </Screen>
  );
}
