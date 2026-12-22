## Primary Commands

Run the dashboard:

```powershell
python -m uvicorn frontend.app:app --reload
```

Local URL:

```text
http://127.0.0.1:8000
```

Run full ETL via APIs:

```powershell
python etl/run_all.py --since 2026-04-01 --until 2026-04-30
```

Run one ETL source:

```powershell
python etl/run_all.py --since 2026-04-01 --until 2026-04-30 --only meta_ads
```

Accepted `--only` sources:

- `meta_ads`
- `google_ads`
- `active_campaign`

(`typeform` was removed from the automated pipeline in 2026-08 — Typeform account cancelled; `etl/etl_typeform.py` still runs standalone if ever needed again.)

Run scheduler:

```powershell
python etl/scheduler.py
```

Run ETL from manual CSV exports:

```powershell
python etl/run_all.py --csv-mode --campaign-folder "analises/[PBB-ABR-26]" --period 2026-04
```

One-time setup references:

- Apply `etl/schema.sql` in Supabase SQL Editor.
- Discover Active Campaign UTM field IDs with:

```powershell
python etl/etl_active_campaign.py --discover-fields
```

- Generate Google Ads OAuth refresh token with:

```powershell
python etl/etl_google_ads.py --get-token
```

## Key Commands

### Run the dashboard
```bash
python -m uvicorn frontend.app:app --reload
# Access: http://127.0.0.1:8000
```

### ETL — via API (automated)
```bash
# Full run (all sources)
python etl/run_all.py --since 2026-04-01 --until 2026-04-30

# Single source (meta_ads | google_ads | tiktok_ads | active_campaign)
python etl/run_all.py --since 2026-04-01 --until 2026-04-30 --only meta_ads

# Continuous scheduler (runs every hour)
python etl/scheduler.py
```

### ETL — TikTok Ads
Marketing API v1.3 (app Brabo-Analytics) → `tiktok_ads_daily`, uma linha por anúncio-dia. Fonte
`tiktok_ads` no ciclo rápido do scheduler. Token de longa duração em `TIKTOK_ACCESS_TOKEN`, contas em
`TIKTOK_ADVERTISER_IDS` (conta nova = refazer a autorização). Leitura no painel:
`frontend/db_readers/ads_tiktok.py` (`d["tiktok"]` no `_fetch_all_data`). Ver `docs/sistema/ARQUITETURA.md`.
```bash
python etl/etl_tiktok_ads.py --since 2026-11-01 --until 2026-11-13
python etl/etl_tiktok_ads.py --since 2025-05-01 --dry-run   # busca e resume, não grava
```

### ETL — via CSV (plano B, não o fluxo normal)
Todo lançamento novo entra pela API. Este modo existe para quando a API de uma
plataforma está fora no meio de um lançamento e o dado precisa subir pelo export
manual — foi assim que o projeto começou, e continua disponível por isso.
Lançamentos a partir de PBB-JUN-26 não têm CSV nas pastas de `analises/`.
```bash
python etl/run_all.py --csv-mode --campaign-folder "analises/[PBB-ABR-26]" --period 2026-04
```

### ETL — legendas dos criativos
Ingere `analises/[LANCAMENTO]/Legendas/*.txt` (transcrição com minutagem por `ADxxx`).
Fora do scheduler de propósito. Base da página "Análise de Copys" — ver
`docs/projetos/PLANO_ANALISE_COPYS.md`.
```bash
python etl/etl_legendas.py --launch PES-SET-26
python etl/etl_legendas.py --launch PES-SET-26 --dry-run   # parseia e relata, não grava
python etl/etl_legendas.py --all
```

### ETL — copy escrito dos anúncios (Meta)
Puxa da Marketing API o texto **escrito** no anúncio (`message`/`title`/`description`/`cta`
+ cards do carrossel) → `ad_copy_textos`. Complementa as legendas, que são o que é **falado**.
Indispensável para carrossel/imagem, que não têm fala nenhuma.
```bash
python etl/etl_copy_meta.py --launch PES-SET-26
python etl/etl_copy_meta.py --launch PES-SET-26 --dry-run
python etl/etl_copy_google.py --launch PES-SET-26   # headlines/descriptions do Google
```

### ETL — transcrição automática dos vídeos
Baixa o mp4 do criativo pela Marketing API e transcreve com `faster-whisper` (CPU, sem
ffmpeg). Exige `pip install -r requirements-transcricao.txt` — a dependência fica fora do
`requirements.txt` porque pesa ~200 MB e o ETL nunca roda no servidor. Grava `fonte_tipo='corte_final'` + `hook_confiavel=True`, porque o vídeo do
criativo **é** o anúncio publicado — minutagem real, diferente dos `.txt` de filmagem crua.
```bash
python etl/etl_transcrever_meta.py --launch PES-SET-26 --so-faltantes
python etl/etl_transcrever_meta.py --launch PES-SET-26 --pasta "C:/dump"  # dump manual
```
A API **não libera `source`** de vídeo em criativo dinâmico (`asset_feed_spec`) — devolve 200
sem o campo. Para esses, use `--pasta`: casa por `ADxxx` no nome do arquivo e, no que sobrar,
por duração. Não rode com `| grep`: mascara o exit code.

### ETL — aulas ao vivo no YouTube
Fonte `youtube` do `run_all.py` (ciclo lento do scheduler): do início do evento ao fim do
carrinho, acha as lives do canal do expert (PI→Mateus, PES→Ivan, PBB→Felipe) e grava totais +
curva de simultâneos minuto a minuto. O chat só existe com a live no ar: `etl/youtube_live_chat.py`
roda a cada minuto dentro do scheduler e conta as mensagens. Reações só pelo CSV do Studio.
```bash
python etl/etl_youtube_analytics.py --ativos                        # o que o scheduler roda
python etl/etl_youtube_analytics.py --launch-code PES-SET-26 --start-date 2026-09-14 --end-date 2026-10-22
```

### Comercial — comissões dos vendedores
Área Comercial do painel (`/comercial`). Spec: `docs/projetos/PLANO_AREA_COMERCIAL_COMISSOES.md`;
arquitetura em `docs/sistema/ARQUITETURA.md` (seções "Comercial"). Escrita só em tabelas
`comercial_*`, por comandos exatos registrados na guarda de `frontend/db_readers/comercial.py`.
```bash
python scripts/comercial_carga_inicial.py --migrar                    # cria tabelas novas/migrações, sem dados
python scripts/comercial_carga_inicial.py --dry-run --pasta analises/comercial/extraido
python scripts/comercial_conciliar.py --mes 2026-10 --cadastros banco --planilha "<Vendas - Por Vendedor 2026.xlsx>" --saida <pasta>
```

### One-time setup
```bash
# Apply DB schema (run in Supabase > SQL Editor)
# file: etl/schema.sql

# Discover Active Campaign UTM field IDs
python etl/etl_active_campaign.py --discover-fields

# Generate Google Ads OAuth refresh token
python etl/etl_google_ads.py --get-token
```
