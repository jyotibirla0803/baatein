import { useState } from 'react';
import { Linking, Pressable, ScrollView, View } from 'react-native';
import { api, site } from './api';
import { Btn, C, Card, Chip, Field, Icon, T, fail } from './ui';

const LANGS = ['Hindi', 'Gujarati', 'Tamil', 'English'];

export default function Login({ onToken }) {
  const [f, set] = useState({ phone: '', code: '', dob: '', name: '', language: 'Hindi', role: 'caller', consent: false });
  const [sent, setSent] = useState(false);
  const bind = (key) => ({ value: f[key], onChangeText: (v) => set({ ...f, [key]: v }) });
  async function send() {
    try {
      const r = await api('otp/send', { phone: f.phone });
      set({ ...f, code: r.dev_code || '' });
      setSent(true);
    } catch (e) { fail(e); }
  }
  async function verify() {
    try { onToken((await api('otp/verify', f)).token); } catch (e) { fail(e); }
  }
  const Role = ({ id, icon, title, note }) => (
    <Pressable style={{ flex: 1 }} onPress={() => set({ ...f, role: id })} accessibilityRole="button">
      <Card style={f.role === id && { borderColor: C.brand, borderWidth: 2 }}>
        <Icon name={icon} size={24} color={C.brand} /><T style={{ fontWeight: '700' }}>{title}</T><T small>{note}</T>
      </Card>
    </Pressable>
  );
  return (
    <ScrollView keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
      <View style={{ backgroundColor: C.deep, borderRadius: 24, padding: 24, marginBottom: 12 }}>
        <Icon name="chatbubbles" size={36} color={C.sun} />
        <T big color="#fff">Baatein</T>
        <T color="#CFE3E0">Someone to talk to, in your language.</T>
      </View>
      <Field label="Mobile number" placeholder="10 digit number" keyboardType="phone-pad" maxLength={10} editable={!sent} {...bind('phone')} />
      {!sent ? <Btn title="Send code" onPress={send} /> : (
        <>
          <Field label="Verification code" keyboardType="number-pad" maxLength={6} {...bind('code')} />
          <T h style={{ marginTop: 20, marginBottom: 8 }}>New here?</T>
          <View style={{ flexDirection: 'row', gap: 10 }}>
            <Role id="caller" icon="headset" title="I want to talk" note="Chat or call hosts" />
            <Role id="host" icon="mic" title="I want to host" note="Earn by talking" />
          </View>
          <Field label="Name" {...bind('name')} />
          <Field label="Date of birth" placeholder="YYYY-MM-DD" {...bind('dob')} />
          <T small style={{ marginVertical: 8 }}>Language</T>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
            {LANGS.map((l) => <Chip key={l} title={l} on={f.language === l} onPress={() => set({ ...f, language: l })} />)}
          </View>
          <Pressable accessibilityRole="checkbox" accessibilityState={{ checked: f.consent }} onPress={() => set({ ...f, consent: !f.consent })}
            style={{ flexDirection: 'row', gap: 10, marginTop: 16 }}>
            <Icon name={f.consent ? 'checkbox' : 'square-outline'} size={24} color={C.brand} />
            <T small style={{ flex: 1 }}>I am 18 or older and accept the terms and privacy notice.</T>
          </Pressable>
          <View style={{ flexDirection: 'row', gap: 10 }}>
            <Btn alt style={{ flex: 1 }} title="Terms" onPress={() => Linking.openURL(site('terms'))} />
            <Btn alt style={{ flex: 1 }} title="Privacy" onPress={() => Linking.openURL(site('privacy'))} />
          </View>
          <Btn title="Continue" onPress={verify} />
          <Btn alt title="Change number" onPress={() => setSent(false)} />
        </>
      )}
    </ScrollView>
  );
}
