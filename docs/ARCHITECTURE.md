# Architecture and phase features

The local React/Vite client calls a FastAPI service. SQLAlchemy stores monthly readings, imported training data, model evaluations, appliance entries, budgets, tariff profiles, settings, and the local account in SQLite. New tables are created at startup. The Phase 1 `settings` table remains compatible with the initial database.

## Phase 2: model lab

The import API accepts CSV rows with `billing_month` and `units_consumed` (or `month`/`date` and `consumption_kwh`/`kwh`). Source name and optional source URL are retained. Training uses chronological lag and month features, a forward holdout, linear regression, and a small bootstrapped random forest. MAE, RMSE, and R² are saved for comparison. At least 12 monthly points are required. Forecasts are experimental; imported records are not automatically assumed to be official or representative.

## Phase 3: energy tools

Appliance use is estimated as watts × hours/day × days/month ÷ 1,000. The simulator applies user-entered reduction percentages to saved appliances. A budget limit drives a spending reminder. Recommendations use transparent threshold rules.

## Phase 4: monitoring and tariffs

The usage alert compares the latest value against up to six previous readings using a one-sided 2.5 standard deviation threshold. Tariff profiles are entered and maintained by the user as progressive slabs. The app labels them user-configured and asks users to verify the current official schedule with their utility.

## Phase 5: offline, OCR, notifications, and Hindi

The manifest and service worker cache the app shell. Recently loaded readings are cached in local storage; new consumption records are queued in local storage and replayed when connectivity returns. OCR uses Tesseract.js in the browser and requires manual review. Browser notifications are opt-in. The primary navigation and page titles have English/Hindi labels; some feature copy and OCR remain English in this release.

## Phase 6: reports, security, and backup

Reports export CSV from the API and PDF in the browser. Versioned JSON backup includes readings, imported dataset rows, settings, and budget; restore merges by month. Optional local password protection uses PBKDF2-SHA256 and an HMAC-signed 12-hour bearer token. The account is single-user and local. Model evaluations can be viewed with the analytics endpoint. Dockerfiles and a compose file provide a localhost deployment path.

## Local API additions

`/api/datasets`, `/api/ml/*`, `/api/appliances`, `/api/energy/simulate`, `/api/budget`, `/api/analytics`, `/api/tariffs`, `/api/reports/usage.csv`, `/api/backup`, and `/api/auth/*` complement the Phase 1 API. FastAPI documents routes at `/docs`.

## PNG and LPG gas module

`gas_records` stores PNG statements and LPG purchases under separate `gas_type` values and a unique type/month key. PNG rows keep previous/current readings, correction factor, corrected SCM, entered rate, individual charges/taxes, and calculated amount. LPG rows keep cylinder size/count, price, delivery, subsidy, other charges, and purchase expense; the schema does not imply same-month consumption. A startup migration registry creates the new tables additively and records `0001_add_png_lpg_gas_tables`; electricity tables and existing rows are not modified.

Gas forecasts only read the selected gas type and its latest uninterrupted monthly run. PNG forecasting uses corrected SCM history; LPG forecasts use cylinder purchases and explicitly label them as purchases rather than measured consumption. Three consecutive records enable a three-month moving average. With 12 or more consecutive monthly records, the API compares the moving-average baseline, a separate linear regression, and random forest against the same chronological holdout and reports MAE, RMSE, and R². There are no bundled or fabricated gas tariffs or history values. CSV templates are specific to PNG or LPG, and imports validate and skip duplicate gas type/month keys.
