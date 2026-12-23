from __future__ import annotations
import asyncio
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.concurrency import run_in_threadpool

from frontend.db_readers.launches import get_platform_thumbnails
from frontend.db_readers.lp_pagina import read_landing_pages, remover_oficial, salvar_oficial
from frontend.db_readers.publicos import read_publicos
from src.ad_codes import uses_legacy_ad_codes
from frontend.core import (
    templates, logger, get_launches, resolve_launch, _base_ctx,
    _fetch_all_data, _creative_overview, get_instagram_profiles,
    read_instagram_detail, read_perpetuo, PERPETUO_VERTICALS, read_distribuicao, _get_current_user,
)

router = APIRouter()


@router.get("/meta", response_class=HTMLResponse)
async def meta_page(request: Request, launch_code: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    d = await _fetch_all_data(launch, needs_thumbnails=True, needs_sales_attr=True)
    meta, google, vendas, sales_attr, drive_thumbnails = (
        d["meta"], d["google"], d["vendas"], d["sales_attr"], d["drive_thumbnails"]
    )
    creative_overview = None
    try:
        creative_overview = await run_in_threadpool(
            _creative_overview, meta, google, vendas, sales_attr,
            launch_code=launch.code if launch else ""
        )
    except Exception:
        logger.exception("Meta: falha ao montar creative overview")
    ctx = _base_ctx(request, "meta", "Meta Ads", launch, launches, meta=meta,
                    sales_attr=sales_attr,
                    creative_overview=creative_overview,
                    drive_thumbnails=drive_thumbnails,
                    data_errors=d.get("_errors", []))
    return templates.TemplateResponse("meta.html", ctx)


@router.get("/google", response_class=HTMLResponse)
async def google_page(request: Request, launch_code: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    d = await _fetch_all_data(launch, needs_thumbnails=True, needs_sales_attr=True)
    meta, google, vendas, sales_attr, drive_thumbnails = (
        d["meta"], d["google"], d["vendas"], d["sales_attr"], d["drive_thumbnails"]
    )
    creative_overview = None
    try:
        creative_overview = await run_in_threadpool(
            _creative_overview, meta, google, vendas, sales_attr,
            launch_code=launch.code if launch else ""
        )
    except Exception:
        logger.exception("Google: falha ao montar creative overview")
    ctx = _base_ctx(request, "google", "Google Ads", launch, launches, google=google,
                    sales_attr=sales_attr,
                    creative_overview=creative_overview,
                    drive_thumbnails=drive_thumbnails,
                    data_errors=d.get("_errors", []))
    return templates.TemplateResponse("google.html", ctx)


@router.get("/criativos", response_class=HTMLResponse)
async def criativos_page(request: Request, launch_code: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    d = await _fetch_all_data(launch, needs_thumbnails=True, needs_sales_attr=True)
    meta, google, vendas, sales_attr, typeform_count, drive_thumbnails = (
        d["meta"], d["google"], d["vendas"], d["sales_attr"], d["typeform_count"], d["drive_thumbnails"]
    )
    creative_overview = None
    try:
        creative_overview = await run_in_threadpool(
            _creative_overview, meta, google, vendas, sales_attr,
            launch_code=launch.code if launch else ""
        )
    except Exception:
        logger.exception("Criativos: falha ao montar creative overview")
    ctx = _base_ctx(request, "criativos", "Criativos", launch, launches,
        meta=meta, google=google, vendas=vendas, sales_attr=sales_attr,
        creative_overview=creative_overview, typeform_count=typeform_count,
        drive_thumbnails=drive_thumbnails,
        data_errors=d.get("_errors", []))
    return templates.TemplateResponse("criativos.html", ctx)


@router.get("/criativos/score")
async def criativos_score(request: Request, launch_code: str | None = None):
    """Nota 0-100 por ADxxx em cada plataforma (custo por lead A), em JSON; a /criativos busca depois de abrir a página."""
    from frontend.services import score_criativos as sc
    try:
        launches = await run_in_threadpool(get_launches)
        launch = resolve_launch(launch_code, launches)
        if not launch:
            return JSONResponse({"pontuavel": False})
        if uses_legacy_ad_codes(launch.code):   # Black usa AD-XX##, que o SQL (^AD[0-9]+) não casa
            return JSONResponse({"pontuavel": False, "motivo": "codigo_legado"})
        contagem = await run_in_threadpool(sc.contagem_leads_a, launch.code, sc.ttl_do_lancamento(launch))
        if contagem is None:
            return JSONResponse({"pontuavel": False})
        d = await _fetch_all_data(launch)
        falhas_gasto = {"Meta Ads", "Google Ads"} & set(d.get("_errors") or [])
        if falhas_gasto:   # o gasto vem de Meta/Google: sem eles, dado vazio viraria «sem dado de score»
            logger.warning("Criativos: leitura de plataforma falhou no score (%s): %s", launch.code, sorted(falhas_gasto))
            return JSONResponse({"erro": "falha ao calcular"}, status_code=500)
        ov = await run_in_threadpool(
            _creative_overview, d["meta"], d["google"], d["vendas"], None, launch_code=launch.code
        )
        ov = ov or {}
        gasto_meta = {r["ad_code"]: r["gasto"] for r in ov.get("meta_rows", [])}
        gasto_google = {r["ad_code"]: r["gasto"] for r in ov.get("google_rows", [])}
        # Código que só existe na UTM, com o gasto da campanha do Google: também está na tabela do Google do ranking.
        gasto_google.update({r["ad_code"]: r["gasto"] for r in ov.get("rows", []) if r.get("sem_ad_na_plataforma")})
        return JSONResponse({"pontuavel": True, **sc.notas_do_ranking(gasto_meta, gasto_google, contagem)})
    except Exception:
        logger.exception("Criativos: falha ao calcular o score por criativo")
        return JSONResponse({"erro": "falha ao calcular"}, status_code=500)


@router.get("/criativos/score-conjuntos")
async def criativos_score_conjuntos(request: Request, launch_code: str | None = None):
    """Nota 0-100 por conjunto/grupo, par anúncio×conjunto, público e segmento, em JSON; as páginas buscam depois de abrir."""
    from frontend.services import score_conjuntos as scj
    from frontend.services.score_criativos import ttl_do_lancamento
    try:
        launches = await run_in_threadpool(get_launches)
        launch = resolve_launch(launch_code, launches)
        if not launch:
            return JSONResponse({"pontuavel": False})
        if uses_legacy_ad_codes(launch.code):   # Black usa AD-XX##, que o SQL (^AD[0-9]+) não casa
            return JSONResponse({"pontuavel": False, "motivo": "codigo_legado"})
        score = await run_in_threadpool(scj.score_conjuntos, launch.code, ttl_do_lancamento(launch))
        if score is None:
            return JSONResponse({"pontuavel": False})
        return JSONResponse({"pontuavel": True, **score})
    except Exception:
        logger.exception("Criativos: falha ao calcular o score por conjunto")
        return JSONResponse({"erro": "falha ao calcular"}, status_code=500)


@router.get("/instagram", response_class=HTMLResponse)
async def instagram_page(request: Request, launch_code: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    ig = await run_in_threadpool(get_instagram_profiles)
    ctx = _base_ctx(request, "instagram", "Perfil Instagram", launch, launches,
                    instagram_profiles=ig["profiles"], instagram_api_configured=ig["api_configured"])
    return templates.TemplateResponse("instagram.html", ctx)


_AVATAR_CACHE: dict[str, tuple[float, bytes | None, str]] = {}   # username -> (quando, bytes|None, content-type)
_AVATAR_TTL = 12 * 3600
_AVATAR_TTL_FALHA = 600
_AVATAR_HOSTS = (".fbcdn.net", ".cdninstagram.com", ".facebook.com", ".instagram.com")


def _baixar_avatar(username: str) -> tuple[bytes | None, str]:
    """Foto de perfil do expert, baixada UMA vez e guardada: o link do CDN do Instagram expira em dias e a
    chamada à API é lenta, então o menu não pode depender dela a cada página."""
    import time as _t
    from urllib.parse import urlparse

    import requests

    from frontend.services.instagram import get_instagram_profiles

    agora = _t.time()
    hit = _AVATAR_CACHE.get(username)
    if hit and agora - hit[0] < (_AVATAR_TTL if hit[1] else _AVATAR_TTL_FALHA):
        return hit[1], hit[2]
    dados, tipo = None, "image/jpeg"
    try:
        perfil = next((p for p in get_instagram_profiles()["profiles"] if p["username"] == username), None)
        url = (perfil or {}).get("profile_picture_url")
        host = urlparse(url or "").hostname or ""
        if url and url.startswith("https://") and host.endswith(_AVATAR_HOSTS):
            r = requests.get(url, timeout=15)
            if r.ok and len(r.content) < 3_000_000 and r.headers.get("content-type", "").startswith("image/"):
                dados, tipo = r.content, r.headers["content-type"]
    except Exception:
        logger.warning("avatar: falha ao baixar a foto de %s", username, exc_info=True)
    _AVATAR_CACHE[username] = (agora, dados, tipo)
    return dados, tipo


@router.get("/avatar/{username}")
async def avatar_expert(username: str):
    """Foto de perfil de um expert cadastrado (config/instagram_accounts.yaml) para o seletor do menu."""
    from fastapi.responses import Response

    from frontend.core import _load_experts

    if username not in {a["username"] for a in _load_experts()}:
        return Response(status_code=404)
    dados, tipo = await run_in_threadpool(_baixar_avatar, username)
    if not dados:
        return Response(status_code=404, headers={"Cache-Control": "private, max-age=300"})
    return Response(dados, media_type=tipo, headers={"Cache-Control": "private, max-age=43200"})


@router.get("/instagram/{username}", response_class=HTMLResponse)
async def instagram_detail_page(request: Request, username: str, launch_code: str | None = None,
                                 days: int = 30, compare: int = 0, inicio: str | None = None, fim: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    detail = await run_in_threadpool(read_instagram_detail, username, days, bool(compare), inicio, fim)
    ctx = _base_ctx(request, "instagram", f"@{username}", launch, launches, ig=detail)
    return templates.TemplateResponse("instagram_detail.html", ctx)


@router.get("/perpetuo", response_class=HTMLResponse)
async def perpetuo_resumo_page(request: Request, launch_code: str | None = None,
                               days: int = 30, compare: int = 0, inicio: str | None = None, fim: str | None = None):
    """Resumo do perpétuo: painel executivo das 4 verticais somadas + relatório mês a mês (que saiu das páginas
    dos produtos em 25/11/26 — a pergunta "quanto o perpétuo deu em agosto?" é do perpétuo inteiro)."""
    from frontend.db_readers.perpetuo import read_perpetuo_mensal, read_perpetuo_resumo  # noqa: PLC0415
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    resumo, mensal = await asyncio.gather(
        run_in_threadpool(read_perpetuo_resumo, days, bool(compare), inicio, fim),
        run_in_threadpool(read_perpetuo_mensal, 6),
        return_exceptions=True)
    if isinstance(resumo, BaseException):
        logger.error("Perpétuo: falha ao montar o resumo: %r", resumo)
        resumo = None
    if isinstance(mensal, BaseException):
        logger.error("Perpétuo: falha ao montar a visão mês a mês: %r", mensal)
        mensal = None
    ctx = _base_ctx(request, "perpetuo_resumo", "Perpétuo — Resumo", launch, launches,
                    resumo=resumo, perpetuo_mensal=mensal)
    return templates.TemplateResponse("perpetuo_resumo.html", ctx)


@router.get("/perpetuo/{vertical}", response_class=HTMLResponse)
async def perpetuo_page(request: Request, vertical: str, launch_code: str | None = None,
                         days: int = 30, compare: int = 0, inicio: str | None = None, fim: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    detail = await run_in_threadpool(read_perpetuo, vertical, days, bool(compare), inicio, fim)
    nome = PERPETUO_VERTICALS.get(vertical, {}).get("nome", vertical)
    # Miniaturas dos criativos (ad_creatives do pseudo-lançamento PERPETUO-*). Falha só deixa a coluna vazia.
    thumbs: dict = {}
    codigo = PERPETUO_VERTICALS.get(vertical, {}).get("codigo")
    if codigo:
        try:
            thumbs = await run_in_threadpool(get_platform_thumbnails, codigo)
        except Exception:
            logger.exception("Perpétuo: falha ao buscar miniaturas de %s", vertical)
    ctx = _base_ctx(request, "perpetuo", nome, launch, launches,
                    perpetuo=detail, drive_thumbnails=thumbs)
    return templates.TemplateResponse("perpetuo.html", ctx)


@router.get("/distribuicao/{username}", response_class=HTMLResponse)
async def distribuicao_page(request: Request, username: str, launch_code: str | None = None,
                             days: int = 30, compare: int = 0, inicio: str | None = None, fim: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    detail = await run_in_threadpool(read_distribuicao, username, days, bool(compare), inicio, fim)
    # Miniaturas dos criativos: o pseudo-lançamento DISTRIBUICAO-<EXPERT> tem linhas em ad_creatives
    # (ETL do Meta). Falha aqui não pode derrubar a página, só deixa a coluna vazia.
    thumbs: dict = {}
    if detail and detail.get("codigo"):
        try:
            for cod in detail.get("codigos") or [detail["codigo"]]:
                thumbs = {**await run_in_threadpool(get_platform_thumbnails, cod), **thumbs}
        except Exception:
            logger.exception("Distribuição: falha ao buscar miniaturas de %s", username)
    ctx = _base_ctx(request, "distribuicao", f"@{username}", launch, launches, distrib=detail,
                    drive_thumbnails=thumbs)
    return templates.TemplateResponse("distribuicao.html", ctx)


@router.get("/meta-audiences", response_class=HTMLResponse)
async def meta_audiences(request: Request, launch_code: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    d = await _fetch_all_data(launch, needs_meta_vendas=True)
    meta = d["meta"]
    ctx = _base_ctx(request, "meta-audiences", "Meta Audiências", launch, launches, meta=meta,
                    data_errors=d.get("_errors", []))
    return templates.TemplateResponse("meta_audiences.html", ctx)


@router.get("/google-audiences", response_class=HTMLResponse)
async def google_audiences(request: Request, launch_code: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    d = await _fetch_all_data(launch, needs_google_vendas=True)
    google = d["google"]
    ctx = _base_ctx(request, "google-audiences", "Google Audiências", launch, launches, google=google,
                    data_errors=d.get("_errors", []))
    return templates.TemplateResponse("google_audiences.html", ctx)

@router.get("/publicos", response_class=HTMLResponse)
async def publicos_page(request: Request, launch_code: str | None = None):
    """Públicos em uso do lançamento (Meta + Google): tamanho, status, quem inclui/exclui e alertas (SEG-4).
    Lê só o banco (`etl/etl_publicos.py` coleta das plataformas); sem coleta a página explica como gerar."""
    from frontend.services.vendas_por_grupo import read_vendas_por_grupo  # noqa: PLC0415

    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    vendas_grupo = None
    if launch:
        try:   # CPA por conjunto/grupo: sem ele a página segue com gasto e CPL
            vendas_grupo = await run_in_threadpool(read_vendas_por_grupo, launch)
        except Exception:
            logger.exception("Públicos: falha ao ligar as vendas aos conjuntos/grupos de %s", launch.code)
    view = await run_in_threadpool(read_publicos, launch.code, vendas_grupo) if launch else None
    ctx = _base_ctx(request, "publicos", "Públicos", launch, launches, publicos=view)
    return templates.TemplateResponse("publicos.html", ctx)


@router.get("/analise-copys", response_class=HTMLResponse)
async def analise_copys_page(request: Request, launch_code: str | None = None):
    """Gancho falado x retencao x CPL x venda x ROAS, por familia de gancho.

    Precisa de needs_sales_attr: sem venda a pagina mostraria so CPL, e no
    PES-SET-26 o ranking por CPL e quase o inverso do ranking por CPA."""
    from frontend.services.copys import read_copys_page  # noqa: PLC0415

    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    d = await _fetch_all_data(launch, needs_sales_attr=True)
    copys = None
    try:
        copys = await run_in_threadpool(read_copys_page, launch, d.get("sales_attr"))
    except Exception:
        logger.exception("Analise de Copys: falha ao montar o confronto")
    ctx = _base_ctx(request, "analise-copys", "Analise de Copys", launch, launches,
                    copys=copys, data_errors=d.get("_errors", []))
    return templates.TemplateResponse("analise_copys.html", ctx)


# ── Landing Pages ──────────────────────────────────────────────────────────────
# Tudo de cada LP do lançamento: lista oficial, auditoria (form/tag/obrigado/GTM/pixel/velocidade/CrUX,
# gravada por `python -m scripts.ads.auditar_lps <LANC>`), Meta, Google e GA4.
_PODE_EDITAR_LPS = ("admin", "analista", "trafego")


@router.get("/landing-pages", response_class=HTMLResponse)
async def landing_pages_page(request: Request, launch_code: str | None = None):
    launches = await run_in_threadpool(get_launches)
    launch = resolve_launch(launch_code, launches)
    dados = await run_in_threadpool(read_landing_pages, launch.code) if launch else None
    user = _get_current_user(request)
    ctx = _base_ctx(request, "landing-pages", "Landing Pages", launch, launches, lp=dados,
                    pode_editar=bool(launch and _pode_editar_lps(user, launch.code)))
    return templates.TemplateResponse("landing_pages.html", ctx)


def _pode_editar_lps(user: dict | None, launch_code: str) -> bool:
    """Papel com edição e o produto do lançamento no escopo do usuário (mesma regra do menu de lançamentos)."""
    if not user or user.get("role") not in _PODE_EDITAR_LPS:
        return False
    produtos = user.get("products", ["ALL"])
    from src.constants import prefixo_produto  # PBC = mesmo produto do PBB
    return "ALL" in produtos or prefixo_produto(launch_code) in produtos


async def _corpo_json(request: Request) -> dict:
    import json as _json
    try:
        return _json.loads(await request.body() or b"{}")
    except ValueError:
        return {}


@router.post("/api/landing-pages/{launch_code}/oficiais")
async def api_salvar_lp_oficial(launch_code: str, request: Request):
    from fastapi.responses import JSONResponse
    user = _get_current_user(request)
    if not _pode_editar_lps(user, launch_code):
        return JSONResponse({"ok": False, "error": "Sem permissão para editar a lista de LPs."}, status_code=403)
    b = await _corpo_json(request)
    try:
        url = await run_in_threadpool(salvar_oficial, launch_code.upper(), b.get("url", ""), b.get("tag"),
                                      b.get("funcao"), b.get("observacao"), user.get("email") or user.get("name") or "?")
    except ValueError as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)
    logger.info("LP oficial salva em %s por %s: %s", launch_code, user.get("email"), url)
    return {"ok": True, "url": url}


@router.post("/api/landing-pages/{launch_code}/oficiais/remover")
async def api_remover_lp_oficial(launch_code: str, request: Request):
    from fastapi.responses import JSONResponse
    user = _get_current_user(request)
    if not _pode_editar_lps(user, launch_code):
        return JSONResponse({"ok": False, "error": "Sem permissão para editar a lista de LPs."}, status_code=403)
    b = await _corpo_json(request)
    removida = await run_in_threadpool(remover_oficial, launch_code.upper(), b.get("url", ""))
    logger.info("LP oficial removida de %s por %s: %s (%s)", launch_code, user.get("email"), b.get("url"), removida)
    return {"ok": removida}
