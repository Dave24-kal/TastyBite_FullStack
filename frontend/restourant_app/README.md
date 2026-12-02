# TastyBite Customer App

Flutter app for customers: browse and search the menu, order for cash on
delivery, follow and cancel orders, save addresses and favourites, and rate
delivered meals. Sign in with email/password or Google, or continue as a
guest (guests are asked to sign in at checkout).

```bash
flutter pub get
flutter run -d chrome --web-port 8080   # web; matches the backend's APP_URL
flutter test
flutter analyze
```

The API address defaults to `http://localhost:8000`. On a phone or for a
release build, pass the real address:

```bash
flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
```

Password-reset emails link to `{APP_URL}/reset-password?token=...`; the web
build opens the reset screen with the token filled in. On Android/iOS the
user pastes the token from the email instead ("Enter Token Manually").
