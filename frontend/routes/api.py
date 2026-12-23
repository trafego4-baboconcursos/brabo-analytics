from __future__ import annotations
import os
import time as _time
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.concurrency import run_in_threadpool

from frontend.core import (
    logger,
    WORKSPACE_ROOT, ANALISES_DIR,
    _APP_START_TIME, _HEALTH_CACHE_TTL,
    _THUMB_URL_TTL,
    _get_current_user, _invalidate, reset_launches_cache, _refresh_launches,
    get_launches,
    read_launch_config, save_launch_config, ConfigInvalida, create_launch,
    count_campaigns_for_filter, get_drive_thumbnails,
    get_ad_accounts_for_wizard,
    _compute_launch_defaults,
    get_user_by_id, list_users, update_user,
    create_invite, delete_invite,
    list_section_views, save_section_view, rename_section_view,
    set_section_view_padrao, delete_section_view, SectionViewErro,
)
from frontend.db_readers.section_views import PAPEIS_GLOBAL
import frontend.core as _core
import re as _re
from src.constants import PRODUCT_BY_PREFIX

router = APIRouter()


def _json_erro(mensagem: str, status: int):
    """Erro em JSON com status HTTP de verdade.

    O resto deste arquivo ainda devolve `{"error": ...}` com 200 (ou tuplas,
    que o FastAPI serializa como lista) — os endpoints novos não herdam isso:
    o front precisa distinguir "sem permissão" de "deu ruim no servidor"."""
    from fastapi.responses import JSONResponse
    return JSONResponse({"ok": False, "error": mensagem}, status_code=status)


async def _json_body(request: Request) -> dict:
    import json as _json
    try:
        return _json.loads(await request.body() or b"{}")
    except Exception:
        return {}


# ── Usuários ───────────────────────────────────────────────────────────────────

@router.get("/api/users")
def api_list_users(request: Request):
    user = _get_current_user(request)
    if user["role"] != "admin":
        return {"error": "Sem permissão"}, 403
    return {"users": list_users()}


@router.post("/api/users/{user_id}/toggle")
def api_toggle_user(request: Request, user_id: str):
    current = _get_current_user(request)
    if current["role"] != "admin":
        return {"error": "Sem permissão"}
    target = get_user_by_id(user_id)
    if not target:
        return {"error": "Usuário não encontrado"}
    update_user(user_id, is_active=not target["is_active"])
    return {"ok": True, "is_active": not target["is_active"]}


@router.post("/api/users/{user_id}/link-senha")
def api_link_senha(request: Request, user_id: str):
    """Admin gera o link de nova senha (vale RESET_HORAS, morre quando a senha muda)."""
    from frontend.auth import RESET_HORAS, gerar_token_senha  # noqa: PLC0415
    from frontend.db_readers.users import get_user_para_senha  # noqa: PLC0415
    current = _get_current_user(request)
    if current["role"] != "admin":
        return JSONResponse({"error": "Sem permissão"}, status_code=403)
    alvo = get_user_para_senha(user_id)
    if not alvo or not alvo["is_active"]:
        return JSONResponse({"error": "Usuário não encontrado ou inativo"}, status_code=404)
    token = gerar_token_senha(alvo["id"], alvo["password_hash"] or "")
    url = str(request.base_url).rstrip("/") + "/senha/" + token
    return {"ok": True, "url": url, "email": alvo["email"], "horas": RESET_HORAS}


@router.post("/api/users/{user_id}/role")
async def api_update_role(request: Request, user_id: str):
    current = _get_current_user(request)
    if current["role"] != "admin":
        return {"error": "Sem permissão"}
    import json as _json
    body = await request.body()
    data = _json.loads(body)
    update_user(user_id, role=data.get("role"), products=data.get("products"))
    return {"ok": True}


# ── Convites ───────────────────────────────────────────────────────────────────

@router.post("/api/invites")
async def api_create_invite(request: Request):
    current = _get_current_user(request)
    if current["role"] != "admin":
        return {"error": "Sem permissão"}
    import json as _json
    body = await request.body()
    data = _json.loads(body)
    invite = create_invite(
        role=data.get("role", "leitura"),
        products=data.get("products", ["ALL"]),
        email=data.get("email") or None,
        created_by=current["user_id"] if current["user_id"] != "legacy" else None,
        expires_hours=data.get("expires_hours", 72),
    )
    return {"ok": True, "invite": invite}


@router.delete("/api/invites/{invite_id}")
def api_delete_invite(request: Request, invite_id: str):
    current = _get_current_user(request)
    if current["role"] != "admin":
        return {"error": "Sem permissão"}
    delete_invite(invite_id)
    return {"ok": True}


# ── Launch Config ──────────────────────────────────────────────────────────────

@router.get("/api/launch-config/{launch_code}")
async def api_get_launch_config(launch_code: str):
    # Tudo aqui é SQL/arquivo síncrono: direto na rota async travava o servidor inteiro
    # enquanto o COUNT(*) em leads rodava (6 s em média — revisão de 11/11/26).
    config = await run_in_threadpool(read_launch_config, launch_code)
    defaults = await run_in_threadpool(_compute_launch_defaults, launch_code)

    merged = {**defaults}
    for k, v in config.items():
        if v not in (None, "", [], {}):
            merged[k] = v

    meta_accounts, google_accounts = await run_in_threadpool(get_ad_accounts_for_wizard)

    return {
        "launch_code": launch_code,
        "config": merged,
        "meta_accounts": meta_accounts,
        "google_accounts": google_accounts,
    }


@router.post("/api/ad-accounts/refresh")
async def api_refresh_ad_accounts(request: Request):
    # Só quem edita lançamento (mesma faixa do wizard que usa esta lista).
    if _get_current_user(request).get("role") not in ("admin", "analista", "trafego"):
        from fastapi.responses import JSONResponse
        return JSONResponse({"ok": False, "error": "Sem permissão."}, status_code=403)
    meta_accounts, google_accounts = await run_in_threadpool(get_ad_accounts_for_wizard, True)
    return {"meta_accounts": meta_accounts, "google_accounts": google_accounts}


@router.post("/api/launch-config/{launch_code}")
async def api_save_launch_config(launch_code: str, request: Request):
    import json as _json
    # ROUTE_PERMISSIONS (auth.py) casa path exato e só cobre as páginas, então
    # /api/* passava com qualquer sessão válida: até `leitura` reescrevia a
    # config de qualquer lançamento. Mesmo conjunto de papéis do /api/lancamentos.
    current = _get_current_user(request)
    if current["role"] not in ("admin", "analista", "trafego"):
        return {"ok": False, "error": "Sem permissão para editar a configuração do lançamento."}

    body = await request.body()
    config = _json.loads(body)
    try:
        await run_in_threadpool(save_launch_config, launch_code, config)
    except ConfigInvalida as e:
        logger.warning("Config inválida recusada para %s — %s", launch_code, e)
        return {"ok": False, "error": f"Valor inválido: {e}"}

    _invalidate(launch_code)
    reset_launches_cache()

    # O /debriefing não lê launch_config: lê a linha pré-computada de
    # debriefing_snapshot, reescrita só pelo aquecimento periódico. Sem este
    # disparo, verba salva aqui só aparecia lá na próxima rodada (até 30 min) —
    # foi exatamente o que aconteceu com a verba do PES-SET-26 em 16/09/26.
    try:
        from frontend.services.prewarm import schedule_snapshot_only  # noqa: PLC0415
        launches = await run_in_threadpool(get_launches)
        launch = next((x for x in launches if x.code == launch_code), None)
        if launch:
            schedule_snapshot_only(launch, launches, force=True)
    except Exception:
        logger.exception("Falha ao agendar snapshot do debriefing após salvar %s", launch_code)

    return {"ok": True, "launch_code": launch_code}


@router.post("/api/lancamentos")
async def api_create_launch(request: Request):
    import json as _json
    current = _get_current_user(request)
    if current["role"] not in ("admin", "analista", "trafego"):
        return {"ok": False, "error": "Sem permissão para criar lançamentos."}

    body = await request.body()
    data = _json.loads(body)
    code = (data.get("code") or "").strip().upper()
    data_inicio = (data.get("data_inicio") or "").strip()
    data_fim = (data.get("data_fim") or "").strip()

    if not _re.match(r"^[A-Z]+-[A-ZÇ]{3}-\d{2}$", code):
        return {"ok": False, "error": "Código inválido. Use o formato PREFIXO-MES-AA (ex: PES-NOV-26)."}
    if not data_inicio or not data_fim:
        return {"ok": False, "error": "Informe data de início e fim."}

    prefix = code.split("-")[0]
    product, product_name, _order = PRODUCT_BY_PREFIX.get(prefix, (prefix, prefix, 99))
    nome = (data.get("nome") or "").strip() or f"{product_name} - {code}"

    try:
        create_launch(code, nome, product, data_inicio, data_fim)
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    except Exception:
        logger.exception("Falha ao criar lançamento %s", code)
        return {"ok": False, "error": "Falha ao criar lançamento. Veja os logs."}

    await run_in_threadpool(_refresh_launches)
    return {"ok": True, "code": code}


# ── Drive Thumbnails ───────────────────────────────────────────────────────────

@router.get("/api/drive-thumbnails/{launch_code}")
def api_drive_thumbnails(launch_code: str, subfolder: str = "captação"):
    try:
        thumbnails = get_drive_thumbnails(launch_code, subfolder)
        return {"ok": True, "thumbnails": thumbnails, "count": len(thumbnails)}
    except Exception:
        logger.exception("Erro ao buscar thumbnails Drive para %s", launch_code)
        return {"ok": False, "error": "Falha ao buscar thumbnails.", "thumbnails": {}}


@router.get("/api/creative-image/{launch_code}/{ad_code}")
def api_creative_image(launch_code: str, ad_code: str):
    from fastapi.responses import Response as _Response
    from sqlalchemy import text as _text
    from frontend.db import _get_engine

    engine = _get_engine()
    with engine.connect() as conn:
        row = conn.execute(
            _text("SELECT content_type, image_data FROM creative_thumbnails WHERE lancamento_codigo = :code AND ad_code = :ad_code"),
            {"code": launch_code, "ad_code": ad_code},
        ).fetchone()
    if not row:
        return _Response(status_code=404, content="thumbnail não encontrada")
    content_type, image_data = row
    return _Response(content=bytes(image_data), media_type=content_type, headers={"Cache-Control": "public, max-age=31536000, immutable"})


@router.get("/api/lp-screenshot/{landing_page:path}")
def api_lp_screenshot(landing_page: str):
    """Print da landing page, capturado por scripts/capturar_lps.py.

    Só lê bytes do banco pela chave — não busca URL nenhuma em tempo de
    request, então não dá pra usar a rota pra fazer o servidor acessar
    endereço arbitrário."""
    from fastapi.responses import Response as _Response
    from sqlalchemy import text as _text
    from frontend.db import _get_engine

    path = "/" + landing_page.lstrip("/")
    with _get_engine().connect() as conn:
        row = conn.execute(
            _text("SELECT content_type, image_data FROM lp_screenshots WHERE landing_page = :lp"),
            {"lp": path},
        ).fetchone()
    if not row:
        return _Response(status_code=404, content="print não capturado")
    content_type, image_data = row
    # max-age curto: a LP muda durante o lançamento e a recaptura é manual,
    # então uma hora de cache é o bastante pra aliviar sem congelar a imagem.
    return _Response(content=bytes(image_data), media_type=content_type or "image/jpeg",
                     headers={"Cache-Control": "public, max-age=3600"})


@router.get("/api/meta-creative/{launch_code}/{ad_code}/{kind}")
def api_meta_creative(launch_code: str, ad_code: str, kind: str):
    """Serve os bytes da thumbnail/imagem do Meta persistidos em ad_creatives —
    as URLs do CDN do Facebook expiram, os bytes no banco não (ver migration 006)."""
    from fastapi.responses import Response as _Response
    from sqlalchemy import text as _text
    from frontend.db import _get_engine

    if kind not in ("thumb", "image"):
        return _Response(status_code=404, content="tipo inválido")
    col_data, col_type = (("thumb_data", "thumb_content_type") if kind == "thumb"
                          else ("image_data", "image_content_type"))
    with _get_engine().connect() as conn:
        row = conn.execute(
            _text(f"SELECT {col_type}, {col_data} FROM ad_creatives "
                  "WHERE platform = 'meta' AND lancamento_codigo = :code AND ad_code = :ad_code "
                  f"AND {col_data} IS NOT NULL"),
            {"code": launch_code, "ad_code": ad_code},
        ).fetchone()
    if not row:
        return _Response(status_code=404, content="imagem não encontrada")
    content_type, image_data = row
    return _Response(content=bytes(image_data), media_type=content_type or "image/jpeg",
                     headers={"Cache-Control": "public, max-age=604800"})


@router.get("/api/drive-thumb/{file_id}")
def api_drive_thumb(file_id: str):
    from fastapi.responses import RedirectResponse as _Redirect, Response as _Response
    from googleapiclient.discovery import build
    from google.oauth2 import service_account

    cached = _core._thumb_url_cache.get(file_id)
    if cached and (_time.time() - cached[0]) < _THUMB_URL_TTL:
        return _Redirect(url=cached[1], status_code=302)

    KEY_FILE = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "json",
                                              "uplifted-kit-499213-d8-6c09276f2753.json"))
    try:
        creds = service_account.Credentials.from_service_account_file(
            KEY_FILE, scopes=["https://www.googleapis.com/auth/drive.readonly"]
        )
        service = build("drive", "v3", credentials=creds, cache_discovery=False)
        meta = service.files().get(fileId=file_id, fields="thumbnailLink").execute()
        thumb_url = meta.get("thumbnailLink", "")
        if thumb_url:
            thumb_url = thumb_url.replace("=s220", "=s800")
            _core._thumb_url_cache[file_id] = (_time.time(), thumb_url)
            return _Redirect(url=thumb_url, status_code=302)
        return _Response(status_code=404, content="no thumbnail")
    except Exception:
        logger.exception("Erro ao buscar thumbnail Drive para file_id=%s", file_id)
        return _Response(status_code=502, content="Falha ao buscar thumbnail.")


# ── Mídia do criativo (modal de preview) ───────────────────────────────────────

_CODIGO_AD_OK = _re.compile(r"^[A-Za-z0-9-]{3,20}$")
_FILE_ID_OK = _re.compile(r"^[\w-]{10,100}$")
_drive_image_cache: dict[tuple[str, int], tuple[float, str]] = {}


@router.get("/api/creative-media/{launch_code}/{ad_code}")
def api_creative_media(launch_code: str, ad_code: str, plataforma: str = ""):
    """Manifesto de mídia do anúncio para o modal: imagem, quadros do carrossel ou vídeo (ver services/criativo_midia.py)."""
    from fastapi.responses import JSONResponse as _Json
    from frontend.services.criativo_midia import resolver

    if launch_code == "_":      # a página não tem lançamento ativo: o resolver procura o anúncio nos mais recentes
        launch_code = ""
    if not _CODIGO_AD_OK.match(ad_code) or (launch_code and not _CODIGO_AD_OK.match(launch_code)):
        return _Json({"ok": False, "error": "código inválido"}, status_code=400)
    try:
        res = resolver(launch_code, ad_code, plataforma)
    except Exception:
        logger.exception("Erro ao montar a mídia do criativo %s/%s", launch_code, ad_code)
        return _Json({"ok": False, "error": "falha ao montar a mídia"}, status_code=502)
    if not res:
        return {"ok": False, "error": "sem mídia para este anúncio"}
    return {"ok": True, **res}


@router.get("/api/drive-image/{file_id}")
def api_drive_image(file_id: str, w: int = 1400):
    """Imagem do Drive em tamanho de visualização. Só serve arquivos que o índice de criativos já listou — não é um proxy
    de qualquer arquivo visível para a conta de serviço."""
    from fastapi.responses import RedirectResponse as _Redirect, Response as _Response
    from frontend.services.criativo_midia import ARQUIVOS_PERMITIDOS, url_imagem_drive

    if not _FILE_ID_OK.match(file_id) or file_id not in ARQUIVOS_PERMITIDOS:
        return _Response(status_code=404, content="arquivo não encontrado")
    w = max(200, min(int(w), 2400))
    cached = _drive_image_cache.get((file_id, w))
    if cached and (_time.time() - cached[0]) < _THUMB_URL_TTL:
        return _Redirect(url=cached[1], status_code=302)
    try:
        url = url_imagem_drive(file_id, w)
    except Exception:
        logger.exception("Erro ao buscar imagem do Drive file_id=%s", file_id)
        return _Response(status_code=502, content="falha ao buscar a imagem")
    if not url:
        return _Response(status_code=404, content="sem imagem")
    _drive_image_cache[(file_id, w)] = (_time.time(), url)
    return _Redirect(url=url, status_code=302)


# ── Campaign Count ─────────────────────────────────────────────────────────────

@router.get("/api/campaign-count")
def api_campaign_count(launch_code: str, term: str = ""):
    result = count_campaigns_for_filter(launch_code, term)
    return result


# ── Cache ──────────────────────────────────────────────────────────────────────

@router.post("/api/clear-cache")
def clear_cache(request: Request, launch_code: str | None = None):
    # Limpar o cache derruba o pré-aquecimento inteiro (minutos de recarga e
    # egress) — não é pra qualquer papel logado disparar.
    if _get_current_user(request).get("role") not in ("admin", "analista"):
        from fastapi.responses import JSONResponse
        return JSONResponse({"ok": False, "error": "Sem permissão."}, status_code=403)
    if launch_code:
        readers = _invalidate(launch_code)
        return {"cleared": launch_code, "readers": readers}
    readers = sorted({k.split("::", 1)[1] if "::" in k else k for k in _core._CACHE})
    count = len(_core._CACHE)
    _core._CACHE.clear()
    return {"cleared": "all", "readers": readers, "entries": count}


@router.post("/api/etl/refresh")
async def api_etl_refresh(request: Request):
    """Chamado pelo etl/scheduler.py ao fim de cada rodada bem-sucedida:
    invalida o cache dos lançamentos ativos e re-aquece em background, pra
    os dados novos aparecerem na hora — sem esperar o TTL de 1h e sem a
    primeira pessoa a abrir a página pagar a recarga.

    Autenticação por token (header X-ETL-Token == ETL_REFRESH_TOKEN), não
    por sessão: quem chama é um processo, não uma pessoa. Sem a variável no
    .env, o endpoint fica desligado."""
    import hmac as _hmac
    import json as _json
    from fastapi.responses import JSONResponse

    expected = os.environ.get("ETL_REFRESH_TOKEN", "")
    given = request.headers.get("X-ETL-Token", "")
    if not expected or not _hmac.compare_digest(given, expected):
        return JSONResponse({"ok": False, "error": "não autorizado"}, status_code=403)

    codes = None
    fontes = None
    body = await request.body()
    if body:
        try:
            dados = _json.loads(body) or {}
            codes = dados.get("launch_codes") or None
            fontes = dados.get("sources") or None
        except Exception:
            return JSONResponse({"ok": False, "error": "body inválido"}, status_code=400)

    from frontend.services.prewarm import schedule_warm, fontes_recem_concluidas  # noqa: PLC0415
    if fontes is None:
        # O scheduler não diz quais fontes rodaram; etl_runs diz. Só os
        # leitores dessas fontes são recomputados (ver LEITORES_POR_FONTE).
        fontes = await run_in_threadpool(fontes_recem_concluidas)
    schedule_warm(codes, invalidate=True, origem="etl", fontes=fontes)
    return {"ok": True, "scheduled": codes or "ativos", "sources": fontes or "todas"}


# ── Health ─────────────────────────────────────────────────────────────────────

@router.get("/health")
def health_check(request: Request):
    user = _get_current_user(request)
    if not user or user.get("role") not in ("admin", "analista"):
        from fastapi.responses import JSONResponse
        return JSONResponse({"status": "ok"}, status_code=200)
    now = _time.time()
    if _core._HEALTH_CACHE and (now - _core._HEALTH_CACHE_AT) < _HEALTH_CACHE_TTL:
        cached = dict(_core._HEALTH_CACHE)
        cached["uptime_seconds"] = int(now - _APP_START_TIME)
        return cached

    from sqlalchemy import text as sa_text
    from frontend.db import _get_engine, _get_users_engine

    result: dict = {"status": "ok", "uptime_seconds": int(now - _APP_START_TIME)}

    try:
        with _get_engine().connect() as conn:
            conn.execute(sa_text("SELECT 1"))
        result["db_analytics"] = "ok"
    except Exception:
        logger.exception("Health check: db_analytics indisponível")
        result["db_analytics"] = "error"
        result["status"] = "degraded"

    try:
        with _get_users_engine().connect() as conn:
            conn.execute(sa_text("SELECT 1"))
        result["db_operational"] = "ok"
    except Exception:
        logger.exception("Health check: db_operational indisponível")
        result["db_operational"] = "error"
        result["status"] = "degraded"

    result["launches_cached"] = len(_core._LAUNCHES_CACHE)

    _core._HEALTH_CACHE = result
    _core._HEALTH_CACHE_AT = now
    return result


# ── ETL manual ─────────────────────────────────────────────────────────────────

@router.post("/api/run-etl")
async def api_run_etl(request: Request):
    user = _get_current_user(request)
    if not user or user.get("role") != "admin":
        return {"error": "Sem permissão"}

    import asyncio
    import subprocess
    import sys as _sys
    from datetime import datetime, timedelta
    from sqlalchemy import text as sa_text
    from frontend.db import _get_engine

    try:
        with _get_engine().connect() as conn:
            row = conn.execute(sa_text(
                "SELECT source, started_at FROM etl_runs "
                "WHERE status = 'running' AND started_at > NOW() - INTERVAL '20 minutes' "
                "ORDER BY started_at DESC LIMIT 1"
            )).fetchone()
        if row:
            return {"error": f"Já existe uma rodada de ETL em andamento ({row[0]}, iniciada às {row[1]:%H:%M})."}
    except Exception:
        logger.exception("Falha ao checar etl_runs antes de disparar ETL manual")

    hoje = datetime.now()
    inicio = (hoje - timedelta(days=2)).strftime("%Y-%m-%d")
    fim = hoje.strftime("%Y-%m-%d")
    run_all_path = WORKSPACE_ROOT / "etl" / "run_all.py"

    proc = subprocess.Popen(
        [_sys.executable, str(run_all_path), "--since", inicio, "--until", fim],
        cwd=str(WORKSPACE_ROOT),
    )
    logger.info("ETL manual disparado por %s (janela %s a %s)", user.get("email"), inicio, fim)

    async def _invalidate_cache_when_done():
        # O scheduler.py automático já faz isso via /api/etl/refresh (chamada
        # HTTP externa, autenticada por ETL_REFRESH_TOKEN); aqui é a mesma
        # rodada de run_all.py só que disparada de dentro do próprio processo
        # do dashboard, então basta esperar o subprocesso encerrar e invalidar
        # direto — sem precisar do round-trip HTTP nem do token.
        returncode = await run_in_threadpool(proc.wait)
        if returncode == 0:
            logger.info("ETL manual concluído com sucesso — invalidando cache dos lançamentos ativos.")
            from frontend.services.prewarm import schedule_warm
            schedule_warm(invalidate=True, origem="etl-manual")
        else:
            logger.warning("ETL manual terminou com erro (rc=%s) — cache não invalidado.", returncode)

    asyncio.create_task(_invalidate_cache_when_done())
    return {"ok": True, "message": f"ETL disparado. Janela: {inicio} até {fim}. Pode levar alguns minutos."}


# ── Visualizações de seções (ordem/visibilidade por página) ────────────────────
# O painel "Seções" do design system (base.html) é quem consome. Escopo 'user'
# é pessoal; 'global' é da equipe e só admin/analista escreve — a global marcada
# como padrão é a que todo mundo abre na primeira visita à página.

@router.get("/api/section-views")
def api_list_section_views(request: Request, pagina: str = ""):
    user = _get_current_user(request)
    pagina = (pagina or "").strip()
    if not pagina:
        return _json_erro("Página não informada.", 400)
    dados = list_section_views(pagina, user.get("email") or "")
    dados["pode_global"] = user.get("role") in PAPEIS_GLOBAL
    dados["email"] = user.get("email") or ""
    dados["ok"] = True
    return dados


@router.post("/api/section-views")
async def api_save_section_view(request: Request):
    user = _get_current_user(request)
    data = await _json_body(request)
    try:
        view = save_section_view(
            pagina=(data.get("pagina") or "").strip(),
            escopo=data.get("escopo") or "user",
            nome=data.get("nome") or "",
            estado=data.get("estado") or {},
            user=user,
            is_padrao=bool(data.get("is_padrao")),
        )
    except SectionViewErro as e:
        return _json_erro(str(e), 400)
    except Exception:
        logger.exception("Falha ao salvar visualização de seções")
        return _json_erro("Não foi possível salvar a visualização.", 500)
    return {"ok": True, "view": view}


@router.post("/api/section-views/{view_id}/rename")
async def api_rename_section_view(request: Request, view_id: int):
    user = _get_current_user(request)
    data = await _json_body(request)
    try:
        view = rename_section_view(view_id, data.get("nome") or "", user)
    except SectionViewErro as e:
        return _json_erro(str(e), 400)
    except Exception:
        logger.exception("Falha ao renomear visualização de seções")
        return _json_erro("Não foi possível renomear a visualização.", 500)
    return {"ok": True, "view": view}


@router.post("/api/section-views/{view_id}/padrao")
def api_set_section_view_padrao(request: Request, view_id: int):
    user = _get_current_user(request)
    try:
        view = set_section_view_padrao(view_id, user)
    except SectionViewErro as e:
        return _json_erro(str(e), 400)
    except Exception:
        logger.exception("Falha ao definir visualização padrão")
        return _json_erro("Não foi possível definir a padrão.", 500)
    return {"ok": True, "view": view}


@router.delete("/api/section-views/{view_id}")
def api_delete_section_view(request: Request, view_id: int):
    user = _get_current_user(request)
    try:
        delete_section_view(view_id, user)
    except SectionViewErro as e:
        return _json_erro(str(e), 400)
    except Exception:
        logger.exception("Falha ao excluir visualização de seções")
        return _json_erro("Não foi possível excluir a visualização.", 500)
    return {"ok": True}


# ── Debug ──────────────────────────────────────────────────────────────────────

@router.get("/debug-path")
def debug_path(request: Request):
    user = _get_current_user(request)
    if not user or user.get("role") != "admin":
        return {"error": "Sem permissão"}
    launches = get_launches()
    return {
        "workspace_root": str(WORKSPACE_ROOT),
        "analises_dir": str(ANALISES_DIR),
        "analises_exists": ANALISES_DIR.exists(),
        "launches_found": [l.code for l in launches],
    }


# ── Redirects legados ──────────────────────────────────────────────────────────

@router.get("/campaigns")
def campaigns_redirect(request: Request, launch_code: str | None = None):
    return RedirectResponse(url=f"/meta?launch_code={launch_code or ''}", status_code=301)


@router.get("/ads")
def ads_redirect(request: Request, launch_code: str | None = None):
    return RedirectResponse(url=f"/criativos?launch_code={launch_code or ''}", status_code=301)


@router.get("/audiences")
def audiences_redirect(request: Request, launch_code: str | None = None):
    return RedirectResponse(url=f"/meta-audiences?launch_code={launch_code or ''}", status_code=301)


@router.get("/sales")
def sales_redirect(request: Request, launch_code: str | None = None):
    return RedirectResponse(url=f"/vendas?launch_code={launch_code or ''}", status_code=301)
