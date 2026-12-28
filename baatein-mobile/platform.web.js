import { Alert } from 'react-native';

// React Native’s Alert does nothing in a browser, so use the browser’s dialogs.
Alert.alert = (title, message, buttons) => {
  const action = buttons?.find((b) => b.style === 'destructive');
  if (!action) return window.alert(message || title);
  if (window.confirm(`${title}\n${message}`)) action.onPress?.();
};
