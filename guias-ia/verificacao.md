## Verification

Choose verification based on the change:

- Frontend route/template changes: run or import the FastAPI app where practical and manually check the affected route.
- ETL changes: run the relevant ETL command on a narrow date range or with a small CSV fixture.
- DB query changes: validate against expected table/view names and failure modes when Supabase is unavailable.
- Docs-only changes: no test run required, but check links and file placement.

Common commands:

```powershell
python -m pytest
```

```powershell
python -m uvicorn frontend.app:app --reload
```
