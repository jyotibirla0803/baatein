import { useEffect, useState } from 'react';
import { Pressable, View } from 'react-native';
import { api } from './api';
import { AVATARS, GENDERS } from './gender';
import { Screen } from './Pages';
import { Btn, C, Chip, Face, Field, T, fail } from './ui';

export default function EditProfile({ me, back, refresh }) {
  const [f, set] = useState({ name: me.name, city: me.city, bio: me.bio, language: me.language, category: me.category, avatar: me.avatar });
  const [gender, setGender] = useState('');
  useEffect(() => { api('me/extra').then((x) => setGender(x.gender)).catch(() => {}); }, []);
  const chips = (key, list) => (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 8 }}>
      {list.map((x) => <Chip key={x} title={x} on={f[key] === x} onPress={() => set({ ...f, [key]: x })} />)}
    </View>
  );
  const choose = (id) => {
    setGender(id);
    if (!AVATARS[id].includes(f.avatar)) set({ ...f, avatar: AVATARS[id][0] });
  };
  async function save() {
    try {
      if (gender) await api('me/gender', { gender });
      await api('me/profile', f);
      refresh();
      back();
    } catch (e) { fail(e); }
  }
  return (
    <Screen title="Edit profile" onBack={back}>
      <T small>Gender</T>
      <View style={{ flexDirection: 'row', gap: 8, marginVertical: 8 }}>
        {GENDERS.map(([id, title]) => <Chip key={id} title={title} on={gender === id} onPress={() => choose(id)} />)}
      </View>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 12, justifyContent: 'center' }}>
        {AVATARS[gender || 'other'].map((i) => (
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
