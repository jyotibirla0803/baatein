import { Card, T } from './ui';

export default function VoiceCheck() {
  return (
    <Card>
      <T h>Waiting for approval</T>
      <T>Voice recording works in the Android app. For testing, open /admin and tick “verified” and “18+ personally confirmed” for this host.</T>
    </Card>
  );
}
