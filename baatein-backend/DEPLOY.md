# Deploy (Ubuntu server with Docker)
1. Point an A record for your domain at the server. Open ports 80 and 443 (and SSH) only.
2. Copy this folder to the server. `cp .env.example .env`, fill it, `chmod 600 .env`.
   Make SECRET_KEY and POSTGRES_PASSWORD with `openssl rand -hex 32`.
3. `mkdir -p secrets` and add firebase.json (readable by the container user).
4. `docker compose up -d --build`
5. `docker compose exec web python manage.py createsuperuser`
6. Check https://<domain>/privacy and /admin. Add the Razorpay webhook.
7. App: `EXPO_PUBLIC_API=https://<domain>/api/` when building.
Backups: run `./backup.sh` daily from cron and practise a restore.
Updates: `git pull && docker compose up -d --build`
