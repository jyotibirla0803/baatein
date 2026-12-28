const fs = require('fs');
// Adds Firebase only when its file is present, so the app still builds without it.
module.exports = ({ config }) => ({
  ...config,
  android: {
    ...config.android,
    ...(fs.existsSync('./google-services.json') && { googleServicesFile: './google-services.json' }),
  },
});
