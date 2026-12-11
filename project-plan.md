# Smart Canteen Food-Waste Planner

**Status**: Approved
**Created**: 2026-12-11
**Mode**: Local implementation

## 1. Project Overview

Build a runnable local smart-canteen application that combines operational CRUD workflows, SQLite persistence, and scikit-learn demand forecasting. The system reduces avoidable food waste by forecasting expected demand, supporting menu and production planning, recording actual waste, and exposing measurable results through a web dashboard.

- **Target runtime:** Python 3.11
- **Deployment scope:** localhost only; no Azure or third-party hosted services
- **Primary users:** Canteen manager and kitchen staff
- **Success criterion:** Start the API and web UI locally, seed/use data, train or refresh a forecast, and view daily recommendations and waste metrics.

## 2. Requirements Summary

- Implement the complete specification using FastAPI, SQLite, scikit-learn, and a React/TypeScript web client.
- Keep all credentials, data, models, logs, and configuration on the local machine.
- Provide menu-item, sales-history, production, waste-log, forecast, and dashboard workflows.
- Support reproducible setup with Python virtual environments and documented commands.
- Include input validation, clear API errors, automated tests, and model fallback behavior.
- Store persistent application data in one local SQLite database.

## 3. Architecture

### Backend

- FastAPI application with modular routers for menu items, sales, production, waste, forecasts, dashboard, and health.
- Pydantic v2 request/response schemas and SQLAlchemy or a small typed repository layer for SQLite.
- SQLite database through a local file, with migrations or deterministic initialization.
- scikit-learn pipelines for demand forecasting, model evaluation, persistence, and prediction.

### Frontend

- React 18+ with Vite and TypeScript.
- Fluent UI v9 component library for consistent forms, tables, cards, navigation, charts, and alerts.
- Axios or Fetch API client for FastAPI endpoints.
- Responsive dashboard and management views with loading, empty, and error states.

### Local Data Flow

1. Staff maintains menu items and records sales, production, or waste.
2. FastAPI validates and stores records in SQLite.
3. Forecast service prepares historical feature rows and trains or loads a local model.
4. Prediction endpoints return recommended quantity with confidence or fallback information.
5. Dashboard aggregates SQLite results and displays waste KPIs and trends.

## 4. Technology Stack

| Area | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Pydantic v2 |
| Database | SQLite |
| Machine learning | scikit-learn, pandas, NumPy, joblib |
| Frontend | React, TypeScript, Vite |
| UI | Fluent UI v9 |
| HTTP client | Axios or native Fetch |
| Testing | pytest, pytest-asyncio/httpx; Vitest and React Testing Library |

No Azure SDK, Azure Functions, cloud database, or cloud model service is used.

## 5. Data Model

Design normalized SQLite entities, migrations/initialization, and relationships:

- `menu_items`: id, name, category, active flag, default unit, cost/portion fields as specified, timestamps.
- `sales_records`: id, menu_item_id, quantity sold, timestamp/date, optional service period, source metadata.
- `production_records`: id, menu_item_id, quantity planned, quantity prepared, date, service period.
- `waste_records`: id, menu_item_id, quantity wasted, waste reason, date, optional unit/cost metadata.
- `forecast_runs`: id, menu_item_id, model name/parameters, training window, evaluation metrics, generated_at.
- `forecast_predictions`: id, forecast_run_id, target_date, predicted quantity, lower/upper range if available, status.

Use foreign keys, indexes on item/date fields, transactions for bulk operations, and UTC timestamp consistency unless the specification defines otherwise.

## 6. Design System & UI

**Component Library**: Fluent UI v9

- Use Fluent UI design tokens, cards, tables, fields, buttons, tabs, dialogs, toasts, and navigation.
- Default to an accessible light theme with a neutral canteen operations palette and status colors.
- Main routes: Dashboard, Menu, Sales, Production, Waste, and Forecasts.
- Dashboard: date range, top waste items, forecast-vs-actual table, and summary KPI cards.
- Menu: searchable/filterable item table and create/edit dialog.
- Sales/Production/Waste: validated entry forms, historical lists, filters, and CSV-friendly exports if included by the specification.
- Forecast view: item/date controls, predicted quantity, confidence range, model status, and refresh action.
- Responsive layouts adapt from desktop operational tables to stacked mobile cards.

## 7. API and Integration

Provide versioned REST routes under `/api/v1`, plus `/health`.

- `GET/POST /menu-items` and `GET/PATCH/DELETE /menu-items/{id}`
- `GET/POST /sales`
- `GET/POST /production`
- `GET/POST /waste`
- `POST /forecasts/train`, `GET /forecasts`, and `GET /forecasts/{item_id}`
- `GET /dashboard/summary`
- `GET /dashboard/trends`

Return consistent JSON, HTTP 404/422/409 status codes, and paginated list responses where applicable. Enable CORS only for the local Vite origin. Do not expose debug mode or development database controls in production-like execution.

## 8. Machine-Learning Plan

- Aggregate historical quantity and date features for each menu item.
- Engineering features may include day of week, month, weekend/holiday indicator, rolling demand averages, lag values, and item-level seasonality.
- Start with a scikit-learn baseline pipeline such as Ridge or Random Forest, using time-aware validation rather than random splitting.
- Save fitted artifacts locally under a designated models directory.
- Fall back to a deterministic mean or seasonal baseline when a model has insufficient history.
- Record MAE, RMSE, and optional MAPE-like metrics; avoid adding a metric when zero quantities make it undefined.
- Retrain on explicit staff action and optionally expose a model freshness indicator.

## 9. Implementation Plan

1. Create the project structure and local environment configuration.
2. Implement Pydantic settings, SQLite initialization, models, and migrations.
3. Add menu, sales, production, and waste CRUD services.
4. Implement forecast feature extraction, training, evaluation, model persistence, and predictions.
5. Add dashboard aggregation and API routes.
6. Scaffold the React/TypeScript client and integrate all endpoints.
7. Seed deterministic demo data and provide reset/seed scripts.
8. Add backend and frontend tests.
9. Add setup, development, seed, test, and shutdown documentation.

## 10. Testing and Quality

- Test database initialization and relationship constraints.
- Test CRUD validation and filtering.
- Test time-series split, fallback behavior, and model artifact round trips.
- Test representative forecast endpoint responses and dashboard calculations.
- Test frontend forms, API loading/error states, empty states, and navigation.
- Run backend and frontend test suites before completion.
- Run Ruff/Black or equivalent formatting and linting for Python.

## 11. Security and Local Operations

- Use environment variables for local settings and keep secrets optional and uncommitted.
- Bind development servers to localhost.
- Validate file paths and model artifacts.
- Use parameterized database access through SQLAlchemy or repository helpers.
- Never require Azure credentials or external network access.
- Provide graceful startup, migration, and database-lock error handling.

## 12. Deliverables

- Runnable FastAPI application.
- React/TypeScript dashboard.
- SQLite database initialization and seed utilities.
- scikit-learn forecasting implementation and local model storage.
- API documentation through FastAPI OpenAPI.
- Automated tests and setup/run documentation.
- Clear commands for backend, frontend, database setup, and tests.
