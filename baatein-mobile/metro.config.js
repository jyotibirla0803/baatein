const path = require('path');
const { getDefaultConfig } = require('expo/metro-config');

const config = getDefaultConfig(__dirname);
const webOnly = { 'expo-secure-store': 'web/store.js', 'react-native-razorpay': 'web/razorpay.js' };
config.resolver.resolveRequest = (context, name, platform) =>
  platform === 'web' && webOnly[name]
    ? { type: 'sourceFile', filePath: path.join(__dirname, webOnly[name]) }
    : context.resolveRequest(context, name, platform);
module.exports = config;
