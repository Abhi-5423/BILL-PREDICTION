# Phase 1 development checklist

- [x] Inspect the workspace and define a modular frontend/backend structure.
- [x] Create original BILL PREDICTION SVG brand assets for light/dark, icon, favicon, and mobile app icon.
- [x] Build responsive React, TypeScript, Vite dashboard with navigation, charts, themes, and empty states.
- [x] Integrate optional labeled demo data without persisting sample values.
- [x] Implement SQLite persistence and validated FastAPI routes for dashboard, consumption CRUD, calculation, forecasting, settings, and health.
- [x] Implement flat-rate estimate and three-month moving-average forecast with clear limitations.
- [x] Add Windows, Linux, and macOS setup and launch scripts.
- [x] Document installation, API, roadmap, and operational limitations.
- [x] Add focused billing and forecast unit tests.
- [x] Run focused bill calculation and moving-average unit tests (3 passed).
- [x] Compile backend Python files and validate package/config JSON and logo SVG XML.
- [x] Run API startup, validation, persistence, and CRUD checks.
- [x] Install frontend dependencies and run the production build.
- [x] Render and inspect the desktop dashboard in Chrome.
- [x] Fix the missing stylesheet rules found during visual inspection.
- [ ] Capture and save mobile and desktop screenshot files.

## Remaining roadmap phases

- [x] Add sourced CSV import, linear regression, random forest, chronological holdout metrics, and model forecast APIs.
- [x] Add appliance use, savings simulation, budget, recommendations, and unusual-use analytics.
- [x] Add configurable state/utility slab profiles with explicit verification warnings.
- [x] Add PWA manifest/service worker, offline record queue, OCR scanner, opt-in notifications, and Hindi navigation labels.
- [x] Add PDF/CSV reports, versioned JSON backup/restore, optional local password lock, and model metrics view.
- [x] Add deployment files and academic/model/security documentation.
- [ ] Run full frontend browser checks across all target widths and capture screenshots.
- [ ] Test Docker image build where Docker is installed.

## Environment note

The workspace has a local Python 3.11 virtual environment and a project-local Node.js LTS runtime under the ignored `tools/` directory. SQLAlchemy is installed in pure-Python mode because Windows application control blocks its compiled extension here.

## PNG / LPG module

- [x] Add additive schema migration and separate PNG/LPG persistence with duplicate protection.
- [x] Add validated calculations, correction factors, charges, subsidies, history CRUD/filtering, and CSV import/templates.
- [x] Add isolated three-month baseline and gas-only regression/forest holdout evaluation.
- [x] Add responsive Gas page, orange accents, charts, forecast controls, and desktop/mobile navigation.
- [x] Add gas-specific unit tests and API integration coverage without touching the live electricity database.
- [x] Update README and architecture documentation with forecast and purchase limitations.
