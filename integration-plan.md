# Integration Plan

This is a scaffold hand-off artifact. No Azure infrastructure is included.

## Backend
- Folder: project root
- Run: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
- Health: `GET /health`
- Database: SQLite `canteen.db`, SQLAlchemy, deterministic `Base.metadata.create_all`
- Seed: `python scripts/seed_demo.py`
- Test: `python -m pytest -q`
- No seed data is required by this hand-off; demo seeding is an optional explicit script.

## Frontend
- Folder: `static/`
- Served by FastAPI; no build or dev server is needed.
- Entry: `static/index.html`
- CSS: `static/styles.css`
- API seam: `static/app.js`
- There are no React/TypeScript files or mock-data files.

## API routes
- `GET /health`
- `GET/POST /api/v1/menu-items`
- `GET/PATCH/DELETE /api/v1/menu-items/{id}`
- `GET/POST /api/v1/sales`
- `GET/POST /api/v1/production`
- `GET/POST /api/v1/waste`
- `POST /api/v1/forecasts/train`
- `GET /api/v1/forecasts`
- `GET /api/v1/forecasts/{item_id}`
- `GET /api/v1/dashboard/summary`
- `GET /api/v1/dashboard/trends`

## Database
- SQLite only.
- Environment override: `CANTEEN_DATABASE_URL`.
- Models: menu_items, sales_records, production_records, waste_records, forecast_runs, forecast_predictions.
