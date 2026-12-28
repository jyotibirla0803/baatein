import { useEffect, useRef } from 'react';
import { Animated, View } from 'react-native';
import { Btn, C, Face, Icon, T } from './ui';

export default function Connecting({ me, other, host, kind, onAccept, onEnd }) {
  const pulse = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    const loop = Animated.loop(Animated.timing(pulse, { toValue: 1, duration: 1400, useNativeDriver: true }));
    loop.start();
    return () => loop.stop();
  }, []);
  return (
    <View style={{ flex: 1, backgroundColor: '#141A33', borderRadius: 24, padding: 20, alignItems: 'center', justifyContent: 'space-between' }}>
      <View style={{ alignItems: 'center', gap: 8 }}>
        <T h color="#FF8FB8" style={{ fontStyle: 'italic', fontSize: 30, lineHeight: 38 }}>Baatein</T>
        <T color="#55D98D">{host ? `Incoming ${kind}` : 'Connecting…'}</T>
      </View>
      <View style={{ alignItems: 'center', gap: 8 }}><Face id={other.avatar} size={120} /><T h color="#fff">{other.name || 'User'}</T></View>
      <View style={{ width: 120, height: 120, alignItems: 'center', justifyContent: 'center' }}>
        <Animated.View style={{ position: 'absolute', width: 70, height: 70, borderRadius: 35, backgroundColor: C.brand,
          opacity: pulse.interpolate({ inputRange: [0, 1], outputRange: [0.6, 0] }),
          transform: [{ scale: pulse.interpolate({ inputRange: [0, 1], outputRange: [1, 1.9] }) }] }} />
        <View style={{ backgroundColor: C.brand, borderRadius: 35, padding: 20 }}><Icon name="call" size={30} color="#fff" /></View>
      </View>
      <View style={{ alignItems: 'center', gap: 8 }}><Face id={me.avatar} size={96} /><T h color="#fff">You</T></View>
      <View style={{ alignSelf: 'stretch' }}>
        <T color="#C9D0EA" center>🎧 Headphones make calls sound better</T>
        {host && <Btn icon="checkmark" title="Accept" style={{ backgroundColor: C.good }} onPress={onAccept} />}
        <Btn alt icon="close" title={host ? 'Decline' : 'Cancel'} onPress={onEnd} />
      </View>
    </View>
  );
}
