"""
frontend/app.py — Brabo Analytics
Ponto de entrada do FastAPI: cria o app, registra middleware e inclui routers.
Toda a lógica de negócio está em frontend/core.py e frontend/routes/*.
"""
from __future__ import annotations
import urllib.parse
from pathlib import Path

# ── Paths (necessários antes de qualquer import local) ─────────────────────────
BASE_DIR       = Path(__file__).resolve().parent
WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
ANALISES_DIR   = WORKSPACE_ROOT / "analises"
ASSETS_DIR     = WORKSPACE_ROOT / "assets"
SRC_DIR        = WORKSPACE_ROOT / "src"
# O sys.path de src/ é montado em frontend/__init__.py, que roda antes daqui.

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware
import html as _html
import traceback as _traceback

from frontend.core import (
    logger,
    ROUTE_PERMISSIONS, BRABO_PASS, BRABO_USER,
    _decode_session,
    _hash_password, bootstrap_admin_if_needed,
)
from frontend.auth import resposta_403
import os

from frontend.routes import auth, media, analytics, leads, vendas, comercial, unnichat, settings_router, api, links, boas_vindas

# ── App ────────────────────────────────────────────────────────────────────────
_SHOW_DOCS = os.environ.get("SHOW_API_DOCS", "false").lower() == "true"
app = FastAPI(
    title="Brabo Analytics",
    docs_url="/docs" if _SHOW_DOCS else None,
    redoc_url="/redoc" if _SHOW_DOCS else None,
    openapi_url="/openapi.json" if _SHOW_DOCS else None,
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

if ANALISES_DIR.exists():
    app.mount("/analises", StaticFiles(directory=str(ANALISES_DIR)), name="analises")
app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")
# CSS/JS do design system, extraídos de base.html em 21/09/2026. As URLs saem do
# helper static_url() (frontend/core.py), que anexa ?v=<mtime> pro navegador não
# servir versão velha depois de um deploy. O middleware de auth abaixo já liberava
# /static desde antes de a pasta existir.
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# ── Security headers ───────────────────────────────────────────────────────────
_HSTS_MAX_AGE = int(os.environ.get("HSTS_MAX_AGE", "0"))  # 0 = desativado (ativar após confirmar HTTPS)

@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    if _HSTS_MAX_AGE > 0:
        response.headers["Strict-Transport-Security"] = f"max-age={_HSTS_MAX_AGE}; includeSubDomains"
    content_type = response.headers.get("content-type", "")
    if "text/html" in content_type:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    return response

# ── Middleware de autenticação ─────────────────────────────────────────────────
_ALL = ["admin", "analista", "trafego", "leitura"]

@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    path = request.url.path

    if (
        path in ("/login", "/logout")
        or path == "/api/etl/refresh"  # autenticado por token no próprio handler (chamado pelo ETL, não por pessoa)
        or path.startswith("/api/unnichat/webhook/")  # chamado pela automação do Unnichat; autenticado por X-Webhook-Secret
        or path.startswith("/invite/")
        or path.startswith("/senha/")  # link de nova senha: autenticado pelo token assinado
        or path.startswith("/assets")
        or path.startswith("/static")
    ):
        return await call_next(request)

    user = _decode_session(request.cookies.get("session_token"))

    if user is None:
        next_url = request.url.path
        if request.query_params:
            next_url += f"?{request.query_params}"
        return RedirectResponse(
            url=f"/login?next={urllib.parse.quote_plus(next_url)}",
            status_code=303,
        )

    # O time comercial não vê o marketing: a home (e o "voltar ao início" do 403) leva
    # para a área Comercial. Atendimento é só do gestor (10/11/26).
    if user["role"] == "comercial" and path == "/":
        return RedirectResponse(url="/comercial", status_code=303)

    allowed_roles = ROUTE_PERMISSIONS.get(path, _ALL)
    if user["role"] not in allowed_roles:
        return resposta_403()

    request.state.user = user
    return await call_next(request)

# ── Startup events ─────────────────────────────────────────────────────────────

@app.on_event("startup")
async def _bootstrap_admin():
    try:
        admin_email = os.environ.get("ADMIN_EMAIL", f"{BRABO_USER}@brabo.local")
        bootstrap_admin_if_needed(
            email=admin_email,
            name="Admin",
            password_hash=_hash_password(BRABO_PASS),
        )
    except Exception:
        logger.debug("bootstrap_admin_if_needed ignorado (tabela ainda não existe)")


@app.on_event("startup")
async def pre_warm_cache():
    if os.environ.get("PRE_WARM_CACHE", "true").lower() != "true":
        logger.info("Pre-warming de cache desativado")
        return

    from frontend.services.prewarm import (  # noqa: PLC0415
        schedule_periodic_comercial, schedule_periodic_warm, schedule_warm)

    # A mesma rotina roda de novo depois de cada rodada do ETL, via
    # POST /api/etl/refresh (ver frontend/services/prewarm.py), e também
    # sozinha a cada PRE_WARM_INTERVAL_MIN (padrão 60), pra não depender
    # do token do ETL estar configurado. Era 30 — dobrado em 18/09/26 como
    # parte da redução de egress do Supabase (ver etl/scheduler.py pro
    # outro lado dessa mudança, que separou as fontes por cadência).
    schedule_warm(origem="boot")
    schedule_periodic_warm(int(os.environ.get("PRE_WARM_INTERVAL_MIN", "60") or 0))
    # comissão do comercial: ciclo próprio, mais curto (venda atrasada da TMB aparece sozinha)
    schedule_periodic_comercial(int(os.environ.get("COMERCIAL_RECALC_MIN", "30") or 0))


@app.on_event("startup")
async def vigia_do_etl():
    # Handler próprio, fora do pre_warm_cache: aquele retorna cedo quando
    # PRE_WARM_CACHE está desligado, e o vigia precisa rodar de qualquer jeito.
    # Ver frontend/services/vigia_etl.py — o site avisa porque o ETL parado
    # não consegue avisar que parou.
    from frontend.services.vigia_etl import agendar_vigia  # noqa: PLC0415

    agendar_vigia()

@app.on_event("startup")
async def coletor_unnichat():
    # Coletor do Atendimento Comercial (página /atendimento). Só liga com os
    # UNNICHAT_TOKEN_* e o UNNICHAT_WEBHOOK_SECRET no Environment; ver
    # frontend/services/unnichat/coletor.py.
    from frontend.services.unnichat.coletor import iniciar  # noqa: PLC0415

    iniciar()


@app.on_event("startup")
async def monitor_boas_vindas():
    # Página /boas-vindas: lê o Active e as vendas de 5 em 5 min, mas só no dia de
    # abertura do carrinho (nos outros dias só confere a data). Ver
    # frontend/services/monitor_boas_vindas.py; MONITOR_BOAS_VINDAS=false desliga.
    from frontend.services.monitor_boas_vindas import agendar  # noqa: PLC0415

    agendar()

# ── Handler global de erros ────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def _global_error_handler(request: Request, exc: Exception):  # noqa: ARG001
    tb = _html.escape(_traceback.format_exc())
    logger.exception("Erro não tratado em %s", request.url.path)
    show_detail = os.environ.get("DEBUG_ERRORS", "false").lower() == "true"
    detail = f"<details><summary>Detalhes (somente em DEBUG)</summary><pre>{tb}</pre></details>" if show_detail else ""
    body = (
        "<html><head><meta charset='utf-8'>"
        "<style>body{font-family:Inter,sans-serif;display:flex;align-items:center;"
        "justify-content:center;height:100vh;background:#eef0f8;margin:0}"
        ".box{text-align:center;max-width:520px;padding:32px}"
        "h1{font-size:56px;color:#2f5ee3;margin:0}p{color:#6b7280}"
        "a{color:#2f5ee3;text-decoration:none}a:hover{text-decoration:underline}"
        "details{text-align:left;margin-top:16px}pre{font-size:11px;overflow:auto;"
        "background:#f6f8fa;padding:12px;border:1px solid #d0d7de;border-radius:6px}"
        "</style></head>"
        "<body><div class='box'>"
        "<h1>500</h1>"
        "<p>Ocorreu um erro ao carregar esta página.<br>"
        "Os dados podem estar temporariamente indisponíveis.</p>"
        f"<p><a href='{_html.escape(request.url.path)}'>↺ Tentar novamente</a> &nbsp;·&nbsp; "
        "<a href='/'>← Voltar ao início</a></p>"
        f"{detail}</div></body></html>"
    )
    return HTMLResponse(body, status_code=500)

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(analytics.router)
app.include_router(media.router)
app.include_router(leads.router)
app.include_router(vendas.router)
app.include_router(comercial.router)
app.include_router(unnichat.router)
app.include_router(links.router)
app.include_router(boas_vindas.router)
app.include_router(settings_router.router)
app.include_router(api.router)
