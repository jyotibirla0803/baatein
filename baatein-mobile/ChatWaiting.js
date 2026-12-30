import { View } from 'react-native';
import { Btn, C, Card, Face, Icon, T } from './ui';

// Shown until the host accepts a chat. Deliberately looks like a chat, not a ringing call.
export default function ChatWaiting({ other, host, onAccept, onEnd }) {
  return (
    <View style={{ flex: 1 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, marginBottom: 12 }}>
        <Face id={other.avatar} size={44} />
        <View style={{ flex: 1 }}><T h numberOfLines={1}>{other.name || 'User'}</T><T small>Chat</T></View>
      </View>
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', gap: 10, padding: 16 }}>
        <Icon name="chatbubbles-outline" size={56} color={C.brand} />
        <T h center>{host ? 'New chat request' : 'Chat request sent'}</T>
        <Card style={{ marginBottom: 0 }}>
          <T small center>{host ? 'Accept to start messaging.' : 'You can type once the host accepts. You pay only after that.'}</T>
        </Card>
      </View>
      {host && <Btn icon="checkmark" title="Accept chat" style={{ backgroundColor: C.good }} onPress={onAccept} />}
      <Btn alt icon="close" title={host ? 'Decline' : 'Cancel request'} onPress={onEnd} />
    </View>
  );
}
