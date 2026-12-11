# Smart Canteen Food-Waste Planner

Local-only FastAPI + SQLite application. The approved React/Vite plan conflict is intentionally overridden: the frontend is static vanilla HTML/CSS/JavaScript, with no build step or TypeScript.

## Requirements
- Python 3.11
- Windows, macOS, or Linux localhost

## Setup
```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/seed_demo.py
```

## Run
```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. New installations redirect to the registration/login flow; create an account to access the dashboard. Existing menu, sales, production, waste, and forecast data is preserved when the new account/session tables are initialized.

Sessions are stored in SQLite and can be revoked by signing out. Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes, never as plain text. Normal sessions expire after 12 hours; selecting **Remember me** keeps the session for 30 days. The application is intended for localhost use. Password recovery is administrator-managed because the local application does not send email.

## Tests
```powershell
pytest -q
```

## API
- `GET /health`
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`
- Menu: `GET/POST /api/v1/menu-items`, `GET/PATCH/DELETE /api/v1/menu-items/{id}`
- `GET/POST /api/v1/sales`
- `GET/POST /api/v1/production`
- `GET/POST /api/v1/waste`
- `POST /api/v1/forecasts/train`
- `GET /api/v1/forecasts`, `GET /api/v1/forecasts/{item_id}`
- `GET /api/v1/dashboard/summary`
- `GET /api/v1/dashboard/trends`

`canteen.db` is created locally. Set `CANTEEN_DATABASE_URL` to override the SQLite file. No Azure services or credentials are used.
