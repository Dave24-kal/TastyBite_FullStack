# TastyBite

A food-ordering system for a single restaurant:

| Part | Folder | Stack |
|---|---|---|
| Customer app | [frontend/restourant_app](frontend/restourant_app) | Flutter (Android, iOS, web) |
| Admin dashboard | [admin-dashboard](admin-dashboard) | React + Vite |
| API | [backend](backend) | FastAPI, SQLAlchemy, PostgreSQL, Alembic |

Customers browse the menu (as guests or signed in), order for cash-on-delivery,
track and cancel orders, save addresses and favourites, and rate meals they
received. Admins manage foods (with photos), orders, customers and reviews.

## Running it locally

### 1. Backend (port 8000)

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # then fill in DATABASE_URL and JWT_SECRET_KEY
.venv/bin/alembic upgrade head
.venv/bin/python create_admin.py you@example.com   # first admin account
.venv/bin/uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

### 2. Admin dashboard (port 5173)

```bash
cd admin-dashboard
npm install
npm run dev
```

Sign in with the admin account created above.

### 3. Customer app

```bash
cd frontend/restourant_app
flutter pub get
flutter run -d chrome --web-port 8080
```

On a phone, point the app at your computer's address:
`flutter run --dart-define=API_BASE_URL=http://192.168.x.x:8000`

## Before going live

- Set `CORS_ORIGINS` in `backend/.env` to your real app and admin domains.
- Build the app with `--dart-define=API_BASE_URL=https://your-api` and the
  dashboard with `VITE_API_BASE_URL=https://your-api`.
- Configure SMTP so password-reset emails are sent.
- Review the Terms & Conditions and Privacy Policy text in
  `frontend/restourant_app/lib/screens/legal/legal_screen.dart`.
