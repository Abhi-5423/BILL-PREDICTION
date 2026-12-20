# BILL PREDICTION

**AI-Based Electricity Bill Prediction and Energy Consumption Management System**  
*Predict Your Bill. Power Your Savings.*

The application now covers the Phase 1–6 roadmap: local usage management, a bill calculator, baseline forecasts, imported-data regression models, energy planning, anomaly flags, configurable tariff profiles, offline/PWA support, OCR, reports, backup, local password protection, and deployment files. Model forecasts are experimental and are not utility guarantees.

## Requirements

- Python 3.11
- Node.js LTS with npm
- Windows, Linux, or macOS

## Setup and launch

Windows: run `setup.bat`, then `start.bat`.

Linux/macOS: run `chmod +x setup.sh start.sh`, then `./setup.sh` and `./start.sh`.

The web app opens at `http://127.0.0.1:5173`, the API at `http://127.0.0.1:8000`, and interactive API documentation at `http://127.0.0.1:8000/docs`. Both services bind to localhost. Stop the terminal windows (Windows) or press Ctrl+C (Linux/macOS) to stop the services.

For manual development, start the backend from `backend/` with `.venv` active using `uvicorn app.main:app --host 127.0.0.1 --port 8000`; start the frontend from `frontend/` using `npm run dev`.

## What works

- Dashboard summary cards, monthly consumption and bill charts, and recent records.
- Consumption records with unique billing month, validated readings, add/edit/delete, and month search.
- Flat-rate calculator: `(current - previous) × unit rate + fixed charges + additional charges`.
- Three-month moving-average next-month estimate after at least three records.
- Currency, default unit rate, default fixed charge, and light/dark appearance settings.
- Clearly labeled preview dataset for exploring the dashboard without writing sample records to SQLite.
- CSV dataset import with source tracking, linear regression and random forest evaluation, and holdout metrics.
- Appliance energy estimates, savings scenarios, a monthly budget, rule-based recommendations, and an unusual-usage indicator.
- Separate PNG meter-bill and LPG cylinder-purchase histories, user-entered rates/charges, CSV templates/import, and gas-only forecasts.
- User-entered progressive tariff profiles, CSV/PDF reports, versioned JSON backups, optional local password lock, service-worker shell caching, offline record queue, browser OCR, notifications, and English/Hindi navigation labels.

The calculator is an estimate using values you configure; it does not represent an official utility tariff. Tariff profiles are user-entered and must be verified with the utility. The model lab requires at least 12 monthly values; short histories produce unstable evaluation metrics. Offline queueing covers new consumption records, and OCR text must be reviewed before entry. Data is local by default; password protection is a single-user local lock. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md), and [docs/MODEL_METHODOLOGY.md](docs/MODEL_METHODOLOGY.md).

Gas rates and charges are never prefilled with unverified tariffs. PNG consumption uses the meter difference multiplied by the entered correction factor. LPG records represent cylinder purchases, not gas consumed; forecasts estimate purchase quantities from purchase history. Gas moving averages need three consecutive monthly records, while linear regression and random forest comparisons need at least 12 consecutive monthly records of the same gas type.

## API

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/dashboard` | Summary and recent saved records |
| GET/POST | `/api/consumption` | List/search and create monthly records |
| PUT/DELETE | `/api/consumption/{id}` | Edit and remove a record |
| POST | `/api/bill/calculate` | Validate and calculate a flat-rate estimate |
| POST | `/api/bill/predict` | Return baseline forecast availability and estimate |
| GET/PUT | `/api/settings` | Read/update defaults and appearance |
| POST | `/api/datasets/import` | Import sourced monthly CSV data |
| POST/GET | `/api/ml/train`, `/api/ml/evaluations` | Train and review model metrics |
| GET | `/api/ml/forecast` | Forecast with a selected supervised model |
| GET/POST/DELETE | `/api/appliances` | Appliance usage entries |
| GET/PUT | `/api/budget` | Monthly electricity budget |
| GET | `/api/analytics` | Anomaly flag and recommendations |
| GET/POST | `/api/tariffs` | List and configure tariff profiles |
| GET | `/api/reports/usage.csv` | Download CSV report |
| GET/POST | `/api/backup`, `/api/backup/restore` | Export and merge a JSON backup |
| GET/POST | `/api/auth/*` | Optional local password setup and login |
| POST | `/api/gas/calculate/png`, `/api/gas/calculate/lpg` | Calculate PNG bill or LPG purchase expense |
| GET/POST | `/api/gas/records` | List/filter or save separate PNG and LPG records |
| PUT/DELETE | `/api/gas/records/{id}` | Edit or delete a gas record |
| GET | `/api/gas/predict?gas_type=png|lpg` | Gas-specific baseline/model forecast |
| POST | `/api/gas/evaluate?gas_type=png|lpg` | Chronological gas-only model evaluation |
| POST | `/api/gas/import` | Import gas history from CSV |
| GET | `/api/gas/template.csv?gas_type=png|lpg` | Download a gas-specific CSV template |

## Verification

Run `python -m unittest discover -s tests` from the repository root. API docs are available from FastAPI at `/docs` after launch. Frontend production build: from `frontend/`, run `npm run build`.

The local API and frontend were started and exercised in the development workspace. The production frontend build and Phase 1 plus advanced API checks passed. SQLAlchemy is installed in pure-Python mode because this Windows environment blocks its compiled extension. For a browser-based setup, `setup.bat` uses that install mode and adds the project-local Node.js runtime to PATH.

## Docker

Run `docker compose up --build` from the repository root. The web app is available at `http://127.0.0.1:8080`; the API is at `http://127.0.0.1:8000`. SQLite and the local auth signing secret persist in the `bill-data` volume.

See [TASKS.md](TASKS.md) for the development checklist and [ROADMAP.md](ROADMAP.md) for later phases.
