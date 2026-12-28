#!/usr/bin/env bash
# Test server only. Keep port 8000 private: test mode shows OTP codes.
set -e
cd "$(dirname "$0")/../baatein-backend"
export DEBUG=1 DJANGO_SETTINGS_MODULE=config.codespace
python manage.py migrate --noinput
setsid nohup python manage.py runserver 0.0.0.0:8000 > /tmp/server.log 2>&1 &
setsid nohup python manage.py expire_sessions --loop > /tmp/expire.log 2>&1 &
sleep 2
if [ -n "$CODESPACE_NAME" ]; then
  echo "Open: https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}/admin/"
fi
