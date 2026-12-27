import Ionicons from '@expo/vector-icons/Ionicons';
import { Alert, Image, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

export const C = { bg: '#FBF1F3', card: '#FFFFFF', ink: '#102F2E', mut: '#637B79', line: '#E0E9E7',
  brand: '#C92F6A', deep: '#0F3D3B', sun: '#FFC94D', good: '#1F9D63' };
export const fail = (e) => Alert.alert('Baatein', e.message);
export const Icon = ({ name, size = 20, color = C.ink }) => <Ionicons name={name} size={size} color={color} />;

export const T = ({ children, big, h, small, color, center, style }) => (
  <Text style={[s.text, big && s.big, h && s.h, small && s.small, color && { color }, center && { textAlign: 'center' }, style]}>{children}</Text>
);
export const Btn = ({ title, onPress, alt, icon, style }) => (
  <Pressable accessibilityRole="button" onPress={onPress}
    style={({ pressed }) => [s.btn, alt && s.alt, pressed && { opacity: 0.75 }, style]}>
    {icon && <Icon name={icon} size={18} color={alt ? C.ink : '#fff'} />}
    <Text style={{ color: alt ? C.ink : '#fff', fontWeight: '700', fontSize: 15 }}>{title}</Text>
  </Pressable>
);
export const Card = ({ children, style }) => <View style={[s.card, style]}>{children}</View>;
export const Field = ({ label, style, ...p }) => (
  <View style={[{ marginTop: 12 }, style]}>
    {label && <T small style={{ marginBottom: 6 }}>{label}</T>}
    <TextInput placeholderTextColor="#8AA19F" accessibilityLabel={label} {...p} style={s.input} />
  </View>
);
export const Chip = ({ title, on, onPress }) => (
  <Pressable accessibilityRole="button" accessibilityState={{ selected: on }} onPress={onPress}
    style={[s.chip, on && { backgroundColor: C.deep, borderColor: C.deep }]}>
    <Text style={{ color: on ? '#fff' : C.ink, fontWeight: '600' }}>{title}</Text>
  </Pressable>
);
const tones = ['#FFE1A8', '#F8C8DA', '#BFE5DA', '#CDD9F7'];
export const Avatar = ({ name = '?', size = 52 }) => (
  <View style={{ width: size, height: size, borderRadius: size / 2, alignItems: 'center', justifyContent: 'center',
    backgroundColor: tones[(name.charCodeAt(0) || 0) % tones.length] }}>
    <Text style={{ fontSize: size * 0.4, fontWeight: '800', color: C.deep }}>{(name[0] || '?').toUpperCase()}</Text>
  </View>
);

const s = StyleSheet.create({
  text: { color: C.ink, fontSize: 15, lineHeight: 21 },
  big: { fontSize: 34, lineHeight: 42, fontWeight: '800' },
  h: { fontSize: 20, lineHeight: 26, fontWeight: '800' },
  small: { fontSize: 13, lineHeight: 18, color: C.mut },
  btn: { flexDirection: 'row', gap: 8, backgroundColor: C.brand, minHeight: 48, paddingHorizontal: 18, borderRadius: 14, alignItems: 'center', justifyContent: 'center', marginTop: 10 },
  alt: { backgroundColor: C.card, borderWidth: 1, borderColor: C.line },
  card: { backgroundColor: C.card, borderRadius: 18, padding: 16, marginBottom: 12, borderWidth: 1, borderColor: C.line },
  input: { backgroundColor: C.card, color: C.ink, borderRadius: 14, borderWidth: 1, borderColor: C.line, paddingHorizontal: 14, minHeight: 50, fontSize: 16 },
  chip: { paddingHorizontal: 16, paddingVertical: 8, borderRadius: 20, borderWidth: 1, borderColor: C.line, backgroundColor: C.card },
});

const faces = [require('./assets/avatars/a0.png'), require('./assets/avatars/a1.png'), require('./assets/avatars/a2.png'),
  require('./assets/avatars/a3.png'), require('./assets/avatars/a4.png'), require('./assets/avatars/a5.png'),
  require('./assets/avatars/a6.png'), require('./assets/avatars/a7.png')];
export const Face = ({ id = 0, size = 64, online }) => (
  <View style={{ width: size, height: size }}>
    <Image source={faces[id % 8]} style={{ width: size, height: size, borderRadius: size / 2 }} />
    {online && <View style={{ position: 'absolute', right: 2, top: 2, width: 16, height: 16, borderRadius: 8, backgroundColor: C.good, borderWidth: 2, borderColor: '#fff' }} />}
  </View>
);
export const Pill = ({ balance, onPress }) => (
  <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel="Add balance"
    style={{ flexDirection: 'row', alignItems: 'center', gap: 8, backgroundColor: C.deep, borderRadius: 24, paddingVertical: 7, paddingLeft: 16, paddingRight: 7 }}>
    <T color="#fff" style={{ fontWeight: '800' }}>₹{balance}</T>
    <View style={{ backgroundColor: '#fff', borderRadius: 12, padding: 2 }}><Icon name="add" size={18} color={C.deep} /></View>
  </Pressable>
);
