## External APIs

The project uses these API families when credentials are present:

- Meta Marketing API
- Google Ads API
- Active Campaign API
- Google Drive API for media/thumbnails in parts of the system
- Hotmart/TMB data through the operational database or imported exports

Key environment variables are documented in `.env.example`.

Important variable names:

- `SUPABASE_DB_URL`
- `SUPABASE_USERS_URL`
- `META_ACCESS_TOKEN`
- `META_AD_ACCOUNT_ID`
- `GOOGLE_ADS_*`
- `AC_API_URL`
- `AC_API_KEY`
- `TYPEFORM_TOKEN`
- `TYPEFORM_FORM_ID`
- `BRABO_USER`
- `BRABO_PASS`
- `SECRET_KEY`
- `ERROR_WEBHOOK_URL`

Rules:

- Never paste real tokens, URLs with credentials, or passwords into documentation or chat.
- Prefer reading `.env.example` for variable names.
- Read `.env` only when needed to run or debug locally, and never disclose values.
- If an API call or dependency install fails because of restricted network access, request permission before retrying with elevated access.

Google Drive media rules:

- The Drive folder for creatives is configured per launch in `launch_config.drive_folder_url`.
- The Drive folder must be shared with the configured service account.
- File names should contain the `ADXXX` code so thumbnails/previews map to creative rows.

## Environment Variables (`.env`)
See `.env.example` for the full list. Key vars:
- `SUPABASE_DB_URL` / `SUPABASE_USERS_URL` — direct PostgreSQL connection strings
- `META_ACCESS_TOKEN` / `META_AD_ACCOUNT_ID` — Meta Marketing API (comma-separated account IDs)
- `GOOGLE_ADS_*` — Google Ads API credentials
- `AC_API_URL` / `AC_API_KEY` — Active Campaign
- `TYPEFORM_TOKEN` / `TYPEFORM_FORM_ID` — Typeform
- `BRABO_USER` / `BRABO_PASS` — legacy admin credentials (fallback when DB unavailable)
- `SECRET_KEY` — HMAC session signing key (change in production)
- `ERROR_WEBHOOK_URL` — optional Discord/Slack webhook for ETL failure alerts
- `FRONTEND_URL` / `ETL_REFRESH_TOKEN` — after each successful ETL run, `scheduler.py` POSTs to `/api/etl/refresh` on the dashboard so it re-warms the in-memory cache of active launches in place (`frontend/services/prewarm.py`); without the token the call is skipped and the cache expires on its own (1h)
