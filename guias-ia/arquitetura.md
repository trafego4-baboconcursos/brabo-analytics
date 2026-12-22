## Architecture

High-level data flow:

```text
APIs / CSV exports
  -> etl/
  -> Supabase
  -> frontend/db_readers/
  -> frontend/app.py
  -> FastAPI + Jinja2 dashboard
```

There are two Supabase databases:

- **Analytics DB** via `SUPABASE_DB_URL`
  - Tables include `meta_ads_daily`, `google_ads_daily`, `leads`, `typeform_respostas`, `dim_lancamentos`, and audience/demographic tables.
- **Operational DB** via `SUPABASE_USERS_URL`
  - Tables include `hotmart_clean_oficial`, `tmb_clean_oficial`, `users`, `launch_config`, and `invites`.

Important DB views are defined in `etl/schema.sql`:

- `view_atribuicao`: lead-to-sale attribution with ROAS/CPA per ad code.
- `view_meta_performance_criativos`: Meta creative performance.
- `view_google_performance_criativos`: Google creative performance.
- `view_investimento_total_por_ad`: combined Meta + Google spend per `ADXXX` code.

## Launch System

Launches are identified by codes in this pattern:

```text
[PREFIX]-[MON]-[YY]
```

Examples:

- `PBB-ABR-26`
- `PES-JAN-26`
- `PI-AGO-26`

Each launch may have:

- A folder under `analises/[LAUNCH-CODE]/`.
- A YAML config in `config/launches/<launch-code-lowercase>.yaml`.
- A row in the operational DB table `launch_config`.
- Rows in analytics tables such as `dim_lancamentos`, `meta_ads_daily`, `google_ads_daily`, `leads`, and `typeform_respostas`.

Expected local CSV folder structure:

```text
analises/
  [PBB-ABR-26]/
    Meta Ads/
    Google Ads/
    Active Campaign/
    Hotmart/
    TMB/
    Typeform/
```

Legacy static HTML reports under `analises/` are served as-is through the `/analises` static mount.

## Architecture

### Data Flow
```
APIs / CSV exports
      ↓
etl/ (ETL scripts)
      ↓
Supabase (two DBs)
      ↓
frontend/db_readers/*.py (one module per domain)
      ↓
frontend/app.py (FastAPI + Jinja2 → HTML pages)
```

### Two Supabase Databases
- **Analytics DB** (`SUPABASE_DB_URL`): `meta_ads_daily`, `google_ads_daily`, `leads`, `typeform_respostas`, `dim_lancamentos`, audiences/demographics tables
- **Operational DB** (`SUPABASE_USERS_URL`): `hotmart_clean_oficial`, `tmb_clean_oficial`, `users`, `launch_config`, `invites`

### Launch System
Launches are identified by code `[PREFIX]-[MON]-[YY]` (e.g. `PBB-ABR-26`). Each launch has:
- A folder under `analises/[PBB-ABR-26]/` containing CSV exports per source (subfolder names: `Meta Ads/`, `Google Ads/`, `Active Campaign/`, `Hotmart/`, `TMB/`, `Typeform/`)
- An optional YAML config in `config/launches/pbb-abr-26.yaml`
- A row in the `launch_config` table in the operational DB (configured via the Settings wizard)

The frontend auto-discovers launches by querying `dim_lancamentos` in the analytics DB, cross-referencing which tables (`meta_ads_daily`, `google_ads_daily`, `leads`, hotmart/tmb, `typeform_respostas`) have rows for each launch code (`frontend/db_readers/launches.py::discover_launches`).

### Frontend (`frontend/`)
- `app.py` — FastAPI app: routes, auth middleware, session signing, data aggregation logic
- `db_readers/` — all DB queries, one module per domain (sales, hotmart, tmb, leads, ads_meta,
  ads_google, typeform, launches, comparativo, …); returns typed dataclasses to routes.
  `database_reader.py` was removed on 2026-09-15 — import from `frontend.db_readers`
- `calendar_parser.py` — parses launch calendar HTML
- O frontend lê tudo do banco. A única exceção é um fallback em
  `db_readers/typeform.py`, que recupera o estado do respondente do CSV local em 6
  lançamentos de jan–mai/26 (ver `docs/projetos/BACKFILL_ESTADO_TYPEFORM.md`)
- `templates/` — Jinja2 HTML templates (one per page)

Session auth uses HMAC-signed cookies. Roles: `admin > analista > trafego > leitura`. Product-scoped access (each user sees only their assigned products).

### ETL (`etl/`)
- `run_all.py` — orchestrator, accepts API mode or CSV mode (CSV = plano B, see above)
- `etl_meta_ads.py`, `etl_google_ads.py`, `etl_active_campaign.py` — individual ETL scripts, each supports `--since/--until` (API mode) or `--from-csv` (CSV mode)
- `etl_typeform.py` — no longer wired into `run_all.py`/`scheduler.py` (Typeform account was cancelled); `typeform_respostas` reads now come from a one-time Supabase backup (`typeform_respostas_backup`, `typeform_respostas_backup_2`, `typeform_forms`, `typeform_forms_2`) via `frontend/db_readers/typeform.py`. The script still exists for a manual one-off run if the token is ever valid again.
- `scheduler.py` — runs `run_all.py` every hour with a rolling 3-day window
- `schema.sql` — full DB schema + Supabase views (run once)
- `etl_legendas.py` — transcrições dos criativos → `ad_transcricoes` / `ad_transcricao_linhas` /
  `ad_copy_atributos`. Só `fonte_tipo='corte_final'` tem `hook_confiavel=True`: a maioria dos
  arquivos é filmagem crua, não o corte publicado — toda análise temporal precisa filtrar por
  essa coluna (ver `docs/sistema/ARQUITETURA.md`)
- `db.py` — SQLAlchemy engine factory (reads `SUPABASE_DB_URL` from `.env`)

### Shared Modules (`src/`)
- `src/db_engine.py` — shared SQLAlchemy engine factory (pool tuning, statement timeout, read-only guard); used by both `etl/db.py` and `frontend/db.py`
- `src/db/` — legacy SQLite layer (`outputs/analysis.db`), predates the two-Supabase-DB architecture
- `src/ingest/` — CSV utilities
- `src/reports/`, `src/transforms/` — report generators and data transforms
- `src/constants.py` — shared constants (`PRODUCT_BY_PREFIX`, launch accent/name/short lookups)

### Key DB Views (defined in `etl/schema.sql`)
- `view_atribuicao` — lead → sale attribution with ROAS/CPA per ad code
- `view_meta_performance_criativos` / `view_google_performance_criativos` — hook rate, hold rate, completion rate per ad
- `view_investimento_total_por_ad` — combined Meta + Google spend per `ADXXX` code

### Ad Code Convention
All ads are named `ADxxx - Description...` (e.g. `AD110 - Banco do Brasil 2 - ...`). The prefix `ADXXX` is the shared attribution key across Meta, Google, Active Campaign UTMs, and sales data. Regex used everywhere: `^(AD\d+).*`.

### `analises/` Folder Structure
```
analises/
  index.html               ← landing page listing all launches
  [PBB-ABR-26]/
    Meta Ads/              ← CSV export from Meta Ads Manager
    Google Ads/            ← CSV export from Google Ads
    Active Campaign/       ← CSV export from AC
    Hotmart/               ← CSV export from Hotmart
    TMB/                   ← CSV export from TMB
    Typeform/              ← CSV export from Typeform
    INDEX_[PBB-ABR-26].html   ← v1 static report (legacy)
    ANALISE_*.html            ← v1 static reports (legacy)
  [PES-MAI-26]/
    ...
```

These CSVs are the exports from the launch's era. The v2 dashboard reads from the database,
not from here — the single exception is the Typeform state fallback noted above. v1 static
HTML reports are legacy and served as-is via the `/analises` static mount.
