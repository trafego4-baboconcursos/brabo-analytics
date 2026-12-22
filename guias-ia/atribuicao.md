## Attribution And Naming Rules

Ads use the convention:

```text
ADxxx - Description...
```

The `ADXXX` prefix is the shared attribution key across:

- Meta Ads
- Google Ads
- Active Campaign UTMs
- Sales data
- Analysis reports

The common regex is:

```regex
^(AD\d+).*
```

When changing attribution or analysis code, preserve this convention unless the user explicitly asks for a migration.

Campaign names use this general convention:

```text
[PLATFORM][type][stage][temperature][bucket][LAUNCH-CODE][start-date]
```

Platform tags:

- `[MA]`: Meta Ads
- `[GA]`: Google Ads

Campaign naming rules:

- The date in the campaign name is the real campaign/ad set start date, not the date the object was created.
- If a campaign starts earlier or later than the nominal launch calendar stage, use the real go-live date.
- Confirm dates with the user before naming campaigns when timing is unclear.
- Ad copy dates usually refer to live class/event dates, not media campaign start/end dates.
- Parse `replay` before `aula`; replay campaigns often contain both terms.
- Lembrete, Replay, and Aulas campaigns may not use `AD\d+`; the ETL should generate a synthetic slug ID when no `ADXXX` exists.

Known CSV naming:

- Meta preferred export: `analises/[LAUNCH-CODE]/Meta Ads/Campanhas-Completas-LAUNCH.csv`.
- Google ads export: `analises/[LAUNCH-CODE]/Google Ads/Performance dos anúncios-LAUNCH.csv`.
- Google campaign export: `analises/[LAUNCH-CODE]/Google Ads/Performance da campanha-LAUNCH.csv`.

## Analysis System

Analysis work usually lives in:

- `docs/analises/`
- `docs/performance/`
- `analises/[LAUNCH-CODE]/`
- `scripts-python/`
- `performance-manager/` (criativos only — local, gitignored)

Important reusable analysis docs:

- `docs/analises/HANDOFF_CRIATIVOS_REUTILIZAVEL.md`
- `docs/analises/README_ANALISE.md`
- `docs/sistema/METODOLOGIA_EXTRACAO_DADOS.md`
- `docs/sistema/ARQUITETURA.md`

When producing or changing analyses:

- Check whether the current flow is DB/API-backed or CSV-backed before changing code.
- Preserve the distinction between lead data, survey answers, media platform metrics, and confirmed sales.
- Treat ROAS and CPA as attribution metrics based on real sales joined through UTMs/email, not only platform-reported conversions.
- Validate launch code handling across PBB, PES, and PI instead of hardcoding one launch when making reusable logic.
- Keep generated or historical reports in the existing launch folder structure.
- For `PES-MAI-26` and later, treat `utm_term` as the primary creative/ad field when present; older launches may rely more on `utm_content`.
- When matching creative performance, search all available UTM fields before declaring attribution missing.
- Typeform "do zero" analysis should deduplicate by email using the latest response before joining with CRM when following the validated historical rule.

## Known Current Launch Notes

Use these as context, then verify against current DB/docs before acting:

- `PBB-AGO-26` was previously misregistered as `PBB-OUT-26`; treat residual `PBB-OUT-26` references as likely stale unless the user says otherwise.
- `PBB-AGO-26` dates were corrected on 2026-08-05: Pré-Qualificação 2026-07-20 to 2026-08-14, Captação 2026-08-03 to 2026-08-17, live classes/event 2026-08-17 to 2026-08-20.
- `PES-SET-26` confirmed calendar: Pré-Qualificação 2026-08-17 00:00 to 2026-09-11 18:00, Captação 2026-08-31 00:00 to 2026-09-14 18:00, live classes 2026-09-14 to 2026-09-17, cart 2026-09-17 to 2026-09-28.
- `PI-AGO-26` pre-qualification real end was confirmed as 2026-08-07, even if older `launch_config` data says otherwise.
