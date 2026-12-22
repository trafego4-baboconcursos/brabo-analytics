## ETL

Main ETL files:

- `etl/run_all.py`: ETL orchestrator for API mode or CSV mode.
- `etl/etl_meta_ads.py`: Meta Ads ETL.
- `etl/etl_google_ads.py`: Google Ads ETL.
- `etl/etl_active_campaign.py`: Active Campaign ETL.
- `etl/etl_typeform.py`: Typeform ETL.
- `etl/scheduler.py`: hourly scheduler with rolling window.
- `etl/schema.sql`: database schema and views.
- `etl/db.py`: SQLAlchemy engine factory for ETL.

Shared DB utilities:

- `src/db_engine.py`: shared SQLAlchemy engine factory, pool tuning, statement timeout, and read-only guard.

Current source-of-truth direction:

```text
Platform/API -> ETL -> Supabase -> App
```

CSV mode exists as a fallback and for historical imports.

ETL rules:

- Prefer Google Ads API imports for new work; CSV imports miss some P-Max and YouTube `video_id` details.
- For Google Ads API launch imports, use `--launch-code`; it deletes existing rows for that launch before insert and avoids duplicate imports.
- Google Ads P-Max uses `asset_group`, not `ad_group_ad`; keep the separate P-Max query path.
- Do not delete Google campaigns just because their names contain `[MA]`; users may have incorrectly named real Google campaigns with `[MA]`.
- Avoid aggregated Google CSV rows like `[GA][total-campanhas]`; use campaign/ad-level exports.
- `etl/scheduler.py` runs a rolling 3-day window and writes `etl/scheduler.log`; if the machine restarts, verify whether it is still running.
- Running frontend modules outside uvicorn may require `PYTHONPATH=<repo>\\src`.
- Typeform account is cancelled (since 2026-08); `_get_typeform_forms()`/`read_typeform()` in `frontend/db_readers/typeform.py` read from Supabase backup tables (`typeform_forms`, `typeform_forms_2`, `typeform_respostas_backup`, `typeform_respostas_backup_2`) instead of the API. Launches from `PBB-AGO-26` onward use a separate internal survey system (`formularios`/`perguntas`/`submissoes`/`respostas` tables) instead of Typeform; both sources are merged transparently by the same reader functions. The user-facing page is `/pesquisas` (`/typeform` redirects there for legacy links).
