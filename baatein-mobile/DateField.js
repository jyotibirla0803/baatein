import { useState } from 'react';
import { Modal, Pressable, ScrollView, View } from 'react-native';
import { Btn, C, Card, Icon, T } from './ui';

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const range = (from, to) => Array.from({ length: to - from + 1 }, (_, i) => from + i);
const pad = (n) => String(n).padStart(2, '0');

// Day, month and year picker that needs no native module, so it also works in a browser.
export default function DateField({ label, value, onChange }) {
  const [open, setOpen] = useState(false);
  const [y, m, d] = value ? value.split('-').map(Number) : [];
  const [pick, setPick] = useState({ y, m, d });
  const thisYear = new Date().getFullYear();
  const days = new Date(pick.y || 2000, pick.m || 1, 0).getDate();
  const done = () => {
    onChange(`${pick.y}-${pad(pick.m)}-${pad(Math.min(pick.d, days))}`);
    setOpen(false);
  };
  const column = (key, list, name) => (
    <ScrollView style={{ flex: 1, height: 240 }}>
      {list.map((n) => (
        <Pressable key={n} accessibilityRole="button" accessibilityLabel={`${key} ${n}`} onPress={() => setPick({ ...pick, [key]: n })}
          style={{ padding: 10, borderRadius: 10, alignItems: 'center', backgroundColor: pick[key] === n ? C.deep : 'transparent' }}>
          <T color={pick[key] === n ? '#fff' : C.ink}>{name ? name(n) : n}</T>
        </Pressable>
      ))}
    </ScrollView>
  );
  return (
    <View style={{ marginTop: 12 }}>
      <T small style={{ marginBottom: 6 }}>{label}</T>
      <Pressable accessibilityRole="button" accessibilityLabel={label} onPress={() => setOpen(true)}>
        <Card style={{ flexDirection: 'row', gap: 10, marginBottom: 0 }}>
          <Icon name="calendar-outline" color={C.brand} />
          <T style={{ flex: 1 }}>{value ? `${d} ${MONTHS[m - 1]} ${y}` : 'Select date'}</T>
        </Card>
      </Pressable>
      <Modal visible={open} transparent animationType="slide" onRequestClose={() => setOpen(false)}>
        <View style={{ flex: 1, justifyContent: 'flex-end', backgroundColor: '#0008' }}>
          <View style={{ backgroundColor: C.card, padding: 16, borderTopLeftRadius: 24, borderTopRightRadius: 24 }}>
            <T h style={{ marginBottom: 8 }}>{label}</T>
            <View style={{ flexDirection: 'row', gap: 8 }}>
              {column('d', range(1, days))}
              {column('m', range(1, 12), (n) => MONTHS[n - 1])}
              {column('y', range(thisYear - 90, thisYear).reverse())}
            </View>
            {pick.d && pick.m && pick.y ? <Btn title="Done" onPress={done} /> : <T small center>Pick day, month and year.</T>}
            <Btn alt title="Cancel" onPress={() => setOpen(false)} />
          </View>
        </View>
      </Modal>
    </View>
  );
}
