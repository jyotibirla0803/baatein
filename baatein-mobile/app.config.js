const fs = require('fs');
// Adds Firebase only when its file is present, so the app still builds without it.
module.exports = ({ config }) => ({
  ...config,
  extra: {
    ...config.extra,
    appVersion: process.env.EXPO_PUBLIC_APP_VERSION || config.version || '0.1.0',
  },
  android: {
    ...config.android,
    ...(process.env.EXPO_PUBLIC_ANDROID_PACKAGE && { package: process.env.EXPO_PUBLIC_ANDROID_PACKAGE }),
    ...(fs.existsSync('./google-services.json') && { googleServicesFile: './google-services.json' }),
  },
});
