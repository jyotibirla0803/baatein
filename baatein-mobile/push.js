import * as Notifications from 'expo-notifications';
import { Platform } from 'react-native';
import { api } from './api';

const save = (token) => api('me/push', { token }).catch(() => {});

// Android only for now: iPhone needs its own Firebase messaging setup.
export function registerPush() {
  if (Platform.OS !== 'android') return () => {};
  (async () => {
    await Notifications.setNotificationChannelAsync('calls', {
      name: 'Calls and chats',
      importance: Notifications.AndroidImportance.MAX,
      sound: 'default',
    });
    const { granted } = await Notifications.requestPermissionsAsync();
    if (granted) await save((await Notifications.getDevicePushTokenAsync()).data);
  })().catch((e) => console.warn('Push setup failed', e.message));
  const sub = Notifications.addPushTokenListener((t) => save(t.data));
  return () => sub.remove();
}

export const clearPush = () => save('');
