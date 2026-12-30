import { useState } from 'react';
import { Linking, Pressable, ScrollView, View } from 'react-native';
import { api, setToken, site } from './api';
import DateField from './DateField';
import { GENDERS } from './gender';
import { Btn, C, Card, Chip, Field, Icon, T, fail } from './ui';

const LANGS = ['Hindi', 'Gujarati', 'Tamil', 'English'];

export default function Login({ onToken }) {
  const [f, set] = useState({ phone: '', code: '', dob: '', name: '', language: 'Hindi', role: 'caller', consent: false, gender: '' });
  const [sent, setSent] = useState(false);
  const [isNew, setNew] = useState(false); // known only after the code is checked
  const bind = (key) => ({ value: f[key], onChangeText: (v) => set({ ...f, [key]: v }) });
  async function send() {
    try {
      const r = await api('otp/send', { phone: f.phone });
      set({ ...f, code: r.dev_code || '' });
      setSent(true);
    } catch (e) { fail(e); }
  }
  async function verify() {
    if (isNew && !(f.name.trim() && f.dob && f.gender && f.consent))
      return fail(new Error('Fill in your name, date of birth and gender, and tick the box.'));
    try {
      // Existing accounts need only the number and code.
      const { token } = await api('otp/verify', isNew ? f : { phone: f.phone, code: f.code });
      setToken(token);
      if (isNew) await api('me/gender', { gender: f.gender }).catch(() => {});
      onToken(token);
    } catch (e) {
      if (!isNew && e.data?.dob) return setNew(true);
      fail(e);
    }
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
          {isNew && <>
            <T h style={{ marginTop: 20, marginBottom: 8 }}>Create your account</T>
            <View style={{ flexDirection: 'row', gap: 10 }}>
              <Role id="caller" icon="headset" title="I want to talk" note="Chat or call hosts" />
              <Role id="host" icon="mic" title="I want to host" note="Earn by talking" />
            </View>
            <Field label="Name" {...bind('name')} />
            <DateField label="Date of birth" value={f.dob} onChange={(dob) => set({ ...f, dob })} />
            <T small style={{ marginVertical: 8 }}>Gender</T>
            <View style={{ flexDirection: 'row', gap: 8 }}>
              {GENDERS.map(([id, title]) => <Chip key={id} title={title} on={f.gender === id} onPress={() => set({ ...f, gender: id })} />)}
            </View>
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
          </>}
          <Btn title={isNew ? 'Create account' : 'Log in'} onPress={verify} />
          <Btn alt title="Send a new code" onPress={send} />
          <Btn alt title="Change number" onPress={() => { setSent(false); setNew(false); }} />
        </>
      )}
    </ScrollView>
  );
}
