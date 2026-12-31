# Baatein backend
    pip install -r requirements.txt
    export DEBUG=1
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver
    python manage.py test

Approve hosts in /admin (tick "verified"). Send the token as `Authorization: Token <key>`.

## API (under /api/)
- POST otp/send {phone}; otp/verify {phone, code, dob, role, name, language} (dob etc. for new users)
- GET me; GET hosts?language=; POST hosts/online {online}
- POST wallet/order {amount}; wallet/verify; razorpay/webhook; wallet/withdraw {amount}
- GET/POST sessions {host, kind: chat|call}; POST sessions/<id>/end
- GET/POST sessions/<id>/messages {text}; POST sessions/<id>/rate {stars}; sessions/<id>/report {reason}

## Before launch
- Connect payouts; handle refunds
- Add live audio (Agora or LiveKit), push notifications, live chat
- PostgreSQL, a shared cache (Redis) for OTP and limits, HTTPS, admin audit

## Live audio (LiveKit)
Create a LiveKit Cloud project or self-host, then set before `runserver`:
    export LIVEKIT_URL=wss://... LIVEKIT_API_KEY=... LIVEKIT_API_SECRET=...
Never put the secret in the mobile app. Endpoint: POST sessions/<id>/audio

## Accepting and expiry
The host must POST sessions/<id>/accept within 60 seconds. Billing starts then.
Keep this running next to the server: `python manage.py expire_sessions --loop`
Run `python manage.py migrate` after updating.

## Razorpay
Set RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET (start with test keys) and RAZORPAY_WEBHOOK_SECRET.
In the Razorpay dashboard add a webhook to https://<your-domain>/api/razorpay/webhook for
`payment.captured`, and keep automatic capture on.
Google Play: live 1:1 sessions that cannot be replayed are exempt from Play billing. A prepaid
wallet is not spelled out there, so confirm before release. Do not record sessions or let users reopen chats.

## SMS (MSG91)
Set MSG91_AUTH_KEY and MSG91_TEMPLATE_ID. In India, register on DLT and get the OTP template
approved first. Without these two, DEBUG mode shows the code in the app.

## Push notifications (Firebase)
1. In Firebase add an Android app with the package name in app.json.
2. Put `google-services.json` in baatein-mobile/ and rebuild.
3. Download a service account key, keep it out of git, and set FIREBASE_CREDENTIALS=/path/key.json.
Run migrate after updating.

## Verification and deletion
Hosts upload a voice clip; in /admin open the user, listen, then tick verified (or use the reject action).
POST me/delete {"confirm":"DELETE"} erases personal data; money records are kept.
Run migrate after updating.

## Web pages
/privacy, /terms, /refund-policy, /community-guidelines, /contact, /delete-account.
Set BUSINESS_NAME, SUPPORT_EMAIL, GRIEVANCE_OFFICER and fill the [bracketed] parts after
qualified legal review. Set APP_LATEST_VERSION and APP_STORE_URL for app update prompts;
APP_FORCE_UPDATE=1 blocks older app sessions regardless of version comparison.

## Moderation
Check /admin Reports daily; use "Suspend reported user". Pay Withdrawals to the shown UPI ID, then tick paid.
Run migrate after updating.

## Host approval
A host can go online only when both "verified" (voice) and "18+ personally confirmed" are ticked. Admin records who ticked it and when.

## Calls
Billing starts only when LiveKit shows both people in the room, and stops if one side is gone for 30s.
Keep `expire_sessions --loop` running. If you self-host LiveKit, set `room: { auto_create: false }`.
