import { useEffect, useState } from 'react';
import { Alert, Linking, Pressable, ScrollView, Share, View } from 'react-native';
import RazorpayCheckout from 'react-native-razorpay';
import { api, site } from './api';
import { Btn, C, Card, Chip, Face, Field, Icon, Pill, T, fail } from './ui';

const row = { flexDirection: 'row', alignItems: 'center', gap: 12 };
const APP_ID = 'com.example.baatein';
const SUPPORT = process.env.EXPO_PUBLIC_SUPPORT_EMAIL || 'support@example.com';

export const Screen = ({ title, onBack, right, children }) => (
  <View style={{ flex: 1 }}>
    <View style={[row, { marginBottom: 14 }]}>
      {onBack && <Pressable onPress={onBack} accessibilityLabel="Back" style={{ padding: 4 }}><Icon name="chevron-back" size={24} /></Pressable>}
      <T h style={{ flex: 1 }}>{title}</T>{right}
    </View>
    <ScrollView showsVerticalScrollIndicator={false} keyboardShouldPersistTaps="handled">{children}</ScrollView>
  </View>
);
const Item = ({ icon, title, value, onPress }) => (
  <Pressable onPress={onPress} accessibilityRole="button">
    <Card style={row}><Icon name={icon} size={22} color={C.brand} /><T style={{ flex: 1, fontWeight: '700' }}>{title}</T>
      {value && <T small color={C.brand}>{value}</T>}<Icon name="chevron-forward" size={18} color={C.mut} /></Card>
  </Pressable>
);

export function Profile({ me, go, back }) {
  return (
    <Screen title="My profile" onBack={back} right={<>
      <Pill balance={me.balance} onPress={() => go('Wallet')} />
      <Pressable onPress={() => go('Settings')} accessibilityLabel="Settings"><Icon name="settings-outline" size={26} /></Pressable>
    </>}>
      <Card style={{ alignItems: 'center' }}>
        <Face id={me.avatar} size={108} />
        <T h style={{ marginTop: 8 }}>{me.name || 'Add your name'}</T>
        <T small>Member since {new Date(me.member_since).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}</T>
        <View style={{ flexDirection: 'row', gap: 10, alignSelf: 'stretch' }}>
          <Btn alt title="Edit profile" style={{ flex: 1 }} onPress={() => go('Edit')} />
          <Btn title={me.role === 'host' ? 'Withdraw' : 'Add balance'} style={{ flex: 1 }} onPress={() => go('Wallet')} />
        </View>
      </Card>
      <Item icon="time-outline" title="Recents" onPress={() => go('Recents')} />
      <Item icon="swap-horizontal" title="Transactions" onPress={() => go('Transactions')} />
      <Item icon="language" title="Change language" value={me.language} onPress={() => go('Edit')} />
      <Item icon="star" title="Love Baatein? Rate us" onPress={() => Linking.openURL(`market://details?id=${APP_ID}`).catch(fail)} />
      <Item icon="share-social-outline" title="Share app" onPress={() => Share.share({ message: `Talk on Baatein: https://play.google.com/store/apps/details?id=${APP_ID}` })} />
      <Item icon="mail-outline" title="Contact us" onPress={() => Linking.openURL(`mailto:${SUPPORT}`).catch(fail)} />
    </Screen>
  );
}

export function Settings({ back, onLogout }) {
  const remove = () => Alert.alert('Delete account?',
    'This is permanent. Any remaining wallet balance or unwithdrawn earnings will be lost.',
    [{ text: 'Keep' }, { text: 'Delete', style: 'destructive', onPress: () => api('me/delete', { confirm: 'DELETE' }).then(onLogout).catch(fail) }]);
  return (
    <Screen title="Settings" onBack={back}>
      <Item icon="document-text-outline" title="Terms of use" onPress={() => Linking.openURL(site('terms'))} />
      <Item icon="shield-checkmark-outline" title="Privacy notice" onPress={() => Linking.openURL(site('privacy'))} />
      <Item icon="refresh-outline" title="Refund and cancellation" onPress={() => Linking.openURL(site('refund-policy'))} />
      <Item icon="people-outline" title="Community guidelines" onPress={() => Linking.openURL(site('community-guidelines'))} />
      <Item icon="mail-outline" title="Contact and grievances" onPress={() => Linking.openURL(site('contact'))} />
      <Item icon="log-out-outline" title="Log out" onPress={onLogout} />
      <Item icon="trash-outline" title="Delete account" onPress={remove} />
    </Screen>
  );
}

export function Edit({ me, back, refresh }) {
  const [f, set] = useState({ name: me.name, city: me.city, bio: me.bio, language: me.language, category: me.category, avatar: me.avatar });
  const chips = (key, list) => (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 8 }}>
      {list.map((x) => <Chip key={x} title={x} on={f[key] === x} onPress={() => set({ ...f, [key]: x })} />)}
    </View>
  );
  const save = () => api('me/profile', f).then(() => { refresh(); back(); }).catch(fail);
  return (
    <Screen title="Edit profile" onBack={back}>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 12, justifyContent: 'center' }}>
        {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => (
          <Pressable key={i} accessibilityLabel={`Avatar ${i + 1}`} onPress={() => set({ ...f, avatar: i })}
            style={{ padding: 3, borderRadius: 40, borderWidth: 3, borderColor: f.avatar === i ? C.brand : 'transparent' }}>
            <Face id={i} size={62} />
          </Pressable>
        ))}
      </View>
      <Field label="Name" value={f.name} onChangeText={(name) => set({ ...f, name })} maxLength={40} />
      <Field label="City" value={f.city} onChangeText={(city) => set({ ...f, city })} maxLength={40} />
      <T small style={{ marginTop: 12 }}>Language</T>{chips('language', ['Hindi', 'Gujarati', 'Tamil', 'Bangla', 'English'])}
      {me.role === 'host' && <>
        <Field label="Tagline (no phone numbers or links)" value={f.bio} onChangeText={(bio) => set({ ...f, bio })} maxLength={120} />
        <T small style={{ marginTop: 12 }}>I like to talk about</T>{chips('category', ['Friendship', 'Relationship', 'Marriage', 'Confidence', 'Career'])}
      </>}
      <Btn title="Save" onPress={save} />
    </Screen>
  );
}

export function Wallet({ me, back, refresh }) {
  const [amount, setAmount] = useState('');
  const [upi, setUpi] = useState(me.upi);
  const [paymentConsent, setPaymentConsent] = useState(false);
  async function pay(rupees) {
    if (!paymentConsent) {
      fail(new Error('Accept the terms and refund policy before making a payment.'));
      return;
    }
    try {
      const order = await api('wallet/order', { amount: rupees });
      const result = await RazorpayCheckout.open({ ...order, currency: 'INR', name: 'Baatein', theme: { color: C.deep } });
      const { credited } = await api('wallet/verify', result);
      if (!credited) fail(new Error('Payment received. Your balance will update shortly.'));
      refresh();
    } catch (e) { fail(new Error(e.description || e.message || 'Payment not completed.')); }
  }
  const host = me.role === 'host';
  return (
    <Screen title={host ? 'Earnings' : 'Add balance'} onBack={back}>
      <Card style={{ backgroundColor: C.deep }}><T small color="#CFE3E0">Available</T><T big color="#fff">₹{me.balance}</T></Card>
      {host ? <>
        <Field label="Your UPI ID" placeholder="name@bank" autoCapitalize="none" value={upi} onChangeText={setUpi} />
        <Btn alt title="Save UPI ID" onPress={() => api('me/profile', { upi }).then(refresh).catch(fail)} />
        <Field label="Amount (₹100 or more)" keyboardType="number-pad" value={amount} onChangeText={setAmount} />
        <Btn title="Request withdrawal" onPress={() => api('wallet/withdraw', { amount }).then(refresh).catch(fail)} />
      </> : [50, 100, 500].map((v) => (
        <Card key={v} style={row}>
          <View style={{ flex: 1 }}><T h>₹{v}</T>{me.bonus_percent > 0 && <T small color={C.good}>+ ₹{Math.floor(v * me.bonus_percent / 100)} cashback</T>}</View>
          <Btn title="Add" style={{ marginTop: 0, minWidth: 90 }} onPress={() => pay(v)} />
        </Card>
      ))}
      {!host && <>
        <Pressable accessibilityRole="checkbox" accessibilityState={{ checked: paymentConsent }}
          onPress={() => setPaymentConsent(!paymentConsent)} style={{ flexDirection: 'row', gap: 10, marginTop: 4 }}>
          <Icon name={paymentConsent ? 'checkbox' : 'square-outline'} size={24} color={C.brand} />
          <T small style={{ flex: 1 }}>I accept the payment terms and refund policy.</T>
        </Pressable>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <Btn alt style={{ flex: 1 }} title="Terms" onPress={() => Linking.openURL(site('terms'))} />
          <Btn alt style={{ flex: 1 }} title="Refund policy" onPress={() => Linking.openURL(site('refund-policy'))} />
        </View>
        <T small center style={{ marginTop: 8 }}>Secure payments are processed by Razorpay.</T>
      </>}
    </Screen>
  );
}

const when = (d) => new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });

export function Recents({ me }) {
  const [list, setList] = useState(null);
  useEffect(() => { api('sessions').then(setList).catch(fail); }, []);
  return (
    <Screen title="Recents">
      {list?.length === 0 && <T small center style={{ padding: 24 }}>No calls or chats yet.</T>}
      {list?.map((s) => {
        const other = me.role === 'host' ? s.caller : s.host;
        return (
          <Card key={s.id} style={row}>
            <Face id={other.avatar} size={50} />
            <View style={{ flex: 1 }}><T style={{ fontWeight: '800' }}>{other.name || 'User'}</T>
              <T small>{s.kind === 'call' ? 'Call' : 'Chat'} · {when(s.started)}</T></View>
            <T small>{s.accepted ? `₹${s.cost}` : 'Not connected'}</T>
          </Card>
        );
      })}
    </Screen>
  );
}

export function Transactions({ me, back }) {
  const names = { call: 'Voice call', chat: 'Chat', earning: 'Session earning', 'top-up': 'Money added', withdrawal: 'Withdrawal', cashback: 'Cashback' };
  return (
    <Screen title="Transactions" onBack={back}>
      {me.history.map((h, i) => (
        <Card key={i} style={row}>
          <Icon name={h.amount > 0 ? 'arrow-down-circle' : 'arrow-up-circle'} size={30} color={h.amount > 0 ? C.good : C.brand} />
          <View style={{ flex: 1 }}><T style={{ fontWeight: '700' }}>{names[h.note.split(' ')[0]] || h.note}</T><T small>{when(h.at)}</T></View>
          <T h color={h.amount > 0 ? C.good : C.ink}>{h.amount > 0 ? '+' : '−'}₹{Math.abs(h.amount)}</T>
        </Card>
      ))}
    </Screen>
  );
}
