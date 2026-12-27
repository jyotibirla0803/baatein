# Baatein mobile (Expo)
1. Backend: `DEBUG=1 python manage.py runserver`
2. Here: `npm install`, then `npx expo run:android` (needs Android Studio; Expo Go can’t run LiveKit)

Android emulator works as is. For a real phone on the same Wi-Fi:
    DEBUG=1 ALLOWED_HOSTS=<your-ip> python manage.py runserver 0.0.0.0:8000
    EXPO_PUBLIC_API=http://<your-ip>:8000/api/ npx expo run:android --device
Plain http is for local testing only.
