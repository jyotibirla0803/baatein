#!/usr/bin/env bash
# Build the app for the browser. Django serves it at /.
set -e
cd "$(dirname "$0")/../baatein-mobile"
command -v npm >/dev/null || { echo "Node is missing: rebuild the Codespace container."; exit 1; }
npm install --no-audit --no-fund
CI=1 EXPO_PUBLIC_API=/api/ npx expo export --platform web --output-dir ../baatein-backend/webapp
echo "App built. Reload the port 8000 page."
