## Frontend

Main frontend files:

- `frontend/app.py`: FastAPI app, routes, auth middleware, session signing, and orchestration.
- `frontend/db_readers/`: DB and CSV reads, returning typed data to routes.
- `frontend/calendar_parser.py`: launch calendar HTML parsing.
- `frontend/templates/`: Jinja2 templates.
- `frontend/routes/`: route modules by domain when present.

Auth:

- Uses HMAC-signed cookies.
- Role order: `admin > analista > trafego > leitura`.
- Product-scoped access means users should only see assigned products.

When editing frontend behavior:

- Preserve product access filtering.
- Avoid leaking launch data across product scopes.
- Keep dashboard pages data-dense and operational, not marketing-style.
- Check relevant templates and route data together; many bugs come from route/template contract drift.
- Use platform CSS variables: `--meta-color` for Meta and `--google-color` for Google; avoid hardcoded alternate blues/reds.
- Global table CSS can override `<thead>` backgrounds. If platform table headers need colors, apply background to each `<th>` or use the existing scoped table classes.
- The sidebar header should not be animated with transforms; sticky header plus transform can break z-index behavior against the fixed sidebar.
- For Drive thumbnails, store/cache `file_id`, not the temporary `thumbnailLink` URL. Serve via `/api/drive-thumb/{file_id}` with a fresh Drive lookup and 302 redirect.
- Thumbnails are intentionally Drive-backed. Do not replace with Meta API thumbnails unless the user explicitly reopens that architecture.

## Auth And Users

Auth uses:

- FastAPI + Jinja2.
- `passlib/bcrypt`.
- HMAC-SHA256 signed session cookies.
- Invite links at `/invite/{token}`.

Access rules:

- Roles: `admin`, `analista`, `trafego`, `leitura`.
- Product scope is based on launch code prefixes: `PBB`, `PES`, `PI`, `PERPETUO`, `ALL`.
- Do not expose admin bootstrap credentials or password values in docs or chat.

Database routing:

- Analytics queries use the analytics DB engine from `SUPABASE_DB_URL`.
- Users, invites, launch config, Hotmart, and TMB use the operational DB engine from `SUPABASE_USERS_URL`.
- Cross-database joins do not work directly; fetch launch/product context separately before querying operational sales tables.
- `hotmart_clean_oficial` and `tmb_clean_oficial` are operational/external sales tables. Treat them as read-only unless the user explicitly authorizes writes/imports.

## Debriefing snapshot
`/debriefing` reads a pre-computed context from the `debriefing_snapshot` table (analytics DB, one JSONB row per launch) and renders in ~0.2s. The row is written by the warm-up (`frontend/services/prewarm.py` → `frontend/services/debriefing_build.py::refresh_debriefing_snapshot`) at boot, after every ETL run, and on its own every `PRE_WARM_INTERVAL_MIN` minutes (default 30); a build with failed blocks never overwrites an existing snapshot. Without a snapshot the route computes live (heavy sections lazy-loaded via `/debriefing/secao/<nome>`); `?ao_vivo=1` forces the live path. The header shows "dados de DD/MM HH:MM" when a snapshot is used.
