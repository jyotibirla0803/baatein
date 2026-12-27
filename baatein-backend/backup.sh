#!/bin/sh
# Daily from cron. Copy the backups folder off the server too.
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p backups
day=$(date +%F)
docker compose exec -T db pg_dump -U baatein -Fc baatein > "backups/db-$day.dump"
docker compose exec -T web tar -C /app/private_media -cz . > "backups/media-$day.tar.gz"
find backups -type f -mtime +14 -delete
