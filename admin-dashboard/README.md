# TastyBite Admin Dashboard

React + Vite dashboard for restaurant staff: overview stats and revenue,
food management (with photo upload), orders and status changes, customers
(disable / re-enable accounts) and review moderation.

```bash
npm install
npm run dev      # http://localhost:5173
npm run lint
npm run build
```

Only users with the `admin` role can sign in. Create one from the backend
folder with `.venv/bin/python create_admin.py you@example.com`.

The API address defaults to `http://127.0.0.1:8000`. For another backend,
create `admin-dashboard/.env` with:

```
VITE_API_BASE_URL=https://api.example.com
```
