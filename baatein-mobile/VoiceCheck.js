import { useState } from 'react';
import { RecordingPresets, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioRecorder } from 'expo-audio';
import { upload } from './api';
import { Btn, C, Card, Icon, T, fail } from './ui';

export default function VoiceCheck({ sent, onSent }) {
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const [recording, setRecording] = useState(false);

  async function start() {
    try {
      const { granted } = await requestRecordingPermissionsAsync();
      if (!granted) return fail(new Error('Allow the microphone to record.'));
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      await recorder.prepareToRecordAsync();
      recorder.record({ forDuration: 30 });
      setRecording(true);
    } catch (e) { fail(e); }
  }
  async function stop() {
    try {
      await recorder.stop();
      setRecording(false);
      await upload('me/voice', 'clip', recorder.uri);
      onSent();
    } catch (e) { setRecording(false); fail(e); }
  }

  return (
    <Card>
      <Icon name="mic-circle" size={56} color={C.brand} />
      <T>{sent ? 'Clip sent. Waiting for approval.' : 'Record a short introduction to get approved.'}</T>
      <T>Say your name and the languages you speak.</T>
      <Btn title={recording ? 'Stop and send' : sent ? 'Record again' : 'Record'} onPress={recording ? stop : start} />
    </Card>
  );
}
