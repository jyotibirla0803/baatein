import { useEffect, useState } from 'react';
import { AudioSession, LiveKitRoom, useConnectionState, useLocalParticipant, useRemoteParticipants } from '@livekit/react-native';
import { api } from './api';
import { Btn, T } from './ui';

function Controls() {
  const state = useConnectionState();
  const others = useRemoteParticipants();
  const { localParticipant, isMicrophoneEnabled } = useLocalParticipant();
  return (
    <>
      <T>{state !== 'connected' ? 'Connecting…' : others.length ? 'Connected' : 'Waiting for the other person…'}</T>
      <Btn alt title={isMicrophoneEnabled ? 'Mute' : 'Unmute'}
        onPress={() => localParticipant.setMicrophoneEnabled(!isMicrophoneEnabled)} />
    </>
  );
}

export default function CallAudio({ path }) {
  const [join, setJoin] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let live = true;
    AudioSession.startAudioSession()
      .then(() => api(path + 'audio', {}))
      .then((j) => live && setJoin(j))
      .catch((e) => live && setError(e.message));
    return () => { live = false; AudioSession.stopAudioSession(); };
  }, [path]);
  if (error) return <T>{error}</T>;
  if (!join) return <T>Connecting…</T>;
  return (
    <LiveKitRoom serverUrl={join.url} token={join.token} connect audio video={false}
      onError={(e) => setError(e.message)}>
      <Controls />
    </LiveKitRoom>
  );
}
