"""
frontend/services/fetch.py — Leitores com cache e orquestrador assíncrono de dados.
"""
from __future__ import annotations

import asyncio
from typing import Any

from fastapi.concurrency import run_in_threadpool

from src.constants import etapa_prequali
from frontend.cache import _get_cached, _get_or_compute, _set_cached
from frontend.db_readers import (
    read_meta, read_google, read_vendas, read_leads,
    read_hotmart_details, read_tmb_details, read_vendas_consolidado,
    read_typeform, read_typeform_count, read_comparativo, read_daily_breakdown,
    read_ac_campaigns, read_youtube_aulas, get_drive_thumbnails, get_platform_thumbnails,
    read_launch_config,
)
from frontend.db_readers.whatsapp_messages import _read_uncached as _read_wa_cost
from frontend.services.attribution import _sales_attribution
from logger import get_logger

logger = get_logger("frontend")

# ── Config helpers ─────────────────────────────────────────────────────────────

def _launch_cfg(launch_code: str) -> dict:
    return _get_or_compute(launch_code, "launch_config", lambda: read_launch_config(launch_code))


def _get_global_start(cfg: dict) -> str:
    return cfg.get("pre_quali_start_date") or cfg.get("captacao_start_date") or cfg.get("evento_start_date") or cfg.get("carrinho_start_date")


def _get_global_end(cfg: dict) -> str:
    return cfg.get("carrinho_end_date") or cfg.get("evento_end_date") or cfg.get("captacao_end_date") or cfg.get("pre_quali_end_date")

def carrinho_aberto(launch_code: str) -> bool:
    """Hoje está dentro de carrinho_start_date..carrinho_end_date do lançamento."""
    from datetime import date  # noqa: PLC0415
    from frontend.utils import _safe_date  # noqa: PLC0415

    cfg = _launch_cfg(launch_code) or {}
    ini, fim = _safe_date(cfg.get("carrinho_start_date")), _safe_date(cfg.get("carrinho_end_date"))
    if cfg.get("carrinho_periodos"):
        # Com reabertura, `carrinho_end_date` é o fim da ÚLTIMA janela: o intervalo entre fechamento e reabertura
        # está com o carrinho fechado (as vendas dele contam para o lançamento, mas não há carrinho vendendo).
        from frontend.db_readers.launches import periodos_carrinho  # noqa: PLC0415

        periodos = periodos_carrinho(cfg)
        hoje = date.today().isoformat()
        if ini and periodos and ini.isoformat() <= hoje <= periodos[0]["fechamento"]:
            return True
        return any(p["abertura"] <= hoje <= p["fechamento"] for p in periodos[1:])
    return bool(ini and fim and ini <= date.today() <= fim)


# A venda entra no banco operacional por fora do ETL, então nada avisa o
# dashboard quando ela chega: com o TTL padrão de 1h, /hotmart, /vendas e o
# Início mostravam o carrinho de uma hora atrás no dia da abertura (15/10/26,
# BV-26: 147 na tela contra 304 no banco). Com o carrinho aberto os leitores de
# venda expiram em 5 min; fora dele, 1h como sempre.
TTL_VENDAS_CARRINHO_ABERTO = 300


def ttl_vendas(launch_code: str) -> int | None:
    try:
        return TTL_VENDAS_CARRINHO_ABERTO if carrinho_aberto(launch_code) else None
    except Exception:
        logger.exception("ttl_vendas: não deu pra ler a config de %s", launch_code)
        return None


# ── Leitores com cache ─────────────────────────────────────────────────────────

def _window(launch: Any) -> tuple:
    cfg = _launch_cfg(launch.code)
    return _get_global_start(cfg), _get_global_end(cfg)


def _meta(launch: Any):
    start, end = _window(launch)
    return _get_or_compute(launch.code, f"meta::{start}::{end}",
                           lambda: read_meta(launch.folder, start_date=start, end_date=end))


def _google(launch: Any):
    start, end = _window(launch)
    return _get_or_compute(launch.code, f"google::{start}::{end}",
                           lambda: read_google(launch.folder, start_date=start, end_date=end))


def _tiktok(launch: Any):
    """TikTok Ads do lançamento (tiktok_ads_daily), na mesma janela de Meta/Google.
    None quando o lançamento não tem TikTok."""
    from frontend.db_readers.ads_tiktok import read_tiktok  # noqa: PLC0415

    start, end = _window(launch)
    return _get_or_compute(launch.code, f"tiktok::{start}::{end}",
                           lambda: read_tiktok(launch.code, start_date=start, end_date=end))


def _vendas(launch: Any):
    start, end = _window(launch)
    return read_vendas(launch.folder, start_date=start, end_date=end)


def _leads(launch: Any, vendas_data: Any):
    start, end = _window(launch)
    return _get_or_compute(launch.code, f"leads::{start}::{end}",
                           lambda: read_leads(launch.folder, vendas_data, start_date=start, end_date=end))


def _typeform(launch: Any):
    start, end = _window(launch)
    return _get_or_compute(launch.code, "typeform_data",
                           lambda: read_typeform(launch.folder, start_date=start, end_date=end))


def _hotmart_details(launch: Any):
    start, end = _window(launch)
    return _get_or_compute(launch.code, f"hotmart_details::{start}::{end}",
                           lambda: read_hotmart_details(launch.folder, start_date=start, end_date=end),
                           ttl=ttl_vendas(launch.code))


def _tmb_details(launch: Any):
    start, end = _window(launch)
    return _get_or_compute(launch.code, f"tmb_details::{start}::{end}",
                           lambda: read_tmb_details(launch.folder, start_date=start, end_date=end),
                           ttl=ttl_vendas(launch.code))


def _vendas_consolidado(launch: Any):
    start, end = _window(launch)
    return _get_or_compute(launch.code, f"vendas_consolidado::{start}::{end}",
                           lambda: read_vendas_consolidado(launch.folder, start_date=start, end_date=end),
                           ttl=ttl_vendas(launch.code))


def _typeform_count(launch: Any) -> int:
    return _get_or_compute(launch.code, "typeform_count",
                           lambda: read_typeform_count(launch.folder))


def _perfil_por_anuncio(launch: Any):
    from frontend.db_readers.typeform import read_perfil_por_anuncio
    return _get_or_compute(launch.code, "perfil_por_anuncio",
                           lambda: read_perfil_por_anuncio(launch.code))


def _pesquisa_engajamento(launch: Any, previous: Any = None):
    """`previous` opcional: quando informado, mescla prev_respostas do
    lançamento anterior — pauta comparativo no card "Funil da Pesquisa"
    do debriefing. Compartilhado com "pesquisa_engajamento" (perfil
    demográfico) e /typeform, que não usam prev_respostas — chave extra
    no dict não afeta esses templates."""
    from frontend.db_readers.typeform import read_pesquisa_engajamento
    atual = _get_or_compute(launch.code, "pesquisa_engajamento",
                            lambda: read_pesquisa_engajamento(launch.code))
    if not atual or not previous:
        return atual
    prev = _get_or_compute(previous.code, "pesquisa_engajamento",
                           lambda: read_pesquisa_engajamento(previous.code))
    if not prev:
        return atual
    out = dict(atual)
    out["has_prev"] = True
    out["prev_code"] = previous.code
    out["prev_respostas"] = prev.get("respostas")
    out["prev_form_starts"] = prev.get("form_starts")
    out["prev_form_submissions"] = prev.get("form_submissions")
    out["prev_form_completion_rate"] = prev.get("form_completion_rate")
    out["prev_form_avg_time"] = prev.get("form_avg_time")
    return out


def _sorteio(launch: Any, previous: Any = None):
    """`previous` opcional: mescla prev_taxa_participacao e a contagem por
    aula do lançamento anterior — pauta comparativo (badge) no card
    "Sorteio" do debriefing, tanto no total quanto item a item por aula."""
    from frontend.db_readers.sorteio import read_sorteio
    atual = _get_or_compute(launch.code, "sorteio", lambda: read_sorteio(launch.code))
    if not atual or not previous:
        return atual
    prev = _get_or_compute(previous.code, "sorteio", lambda: read_sorteio(previous.code))
    if not prev:
        return atual
    out = dict(atual)
    out["has_prev"] = True
    out["prev_code"] = previous.code
    out["prev_taxa_participacao"] = prev.get("taxa_participacao")
    prev_por_aula = {a["aula"]: a["participantes"] for a in prev.get("por_aula") or []}
    out["por_aula"] = [
        {**a, "prev_participantes": prev_por_aula.get(a["aula"])}
        for a in out["por_aula"]
    ]
    return out


def _leads_x_whatsapp(launch: Any, previous: Any = None):
    """`previous` opcional: quando informado, mescla prev_total_leads e
    prev_total_whatsapp/prev_taxa_entrada/prev_saida_total (normal/vip) do
    lançamento anterior — pauta comparativo no card do debriefing. Sem
    `previous`, comportamento idêntico a antes (usado também em /captacao,
    que não tem comparativo nesse card)."""
    from frontend.db_readers.whatsapp_groups import read_leads_x_whatsapp
    atual = _get_or_compute(launch.code, "leads_x_whatsapp",
                            lambda: read_leads_x_whatsapp(launch.code))
    if not atual or not previous:
        return atual
    prev = _get_or_compute(previous.code, "leads_x_whatsapp",
                           lambda: read_leads_x_whatsapp(previous.code))
    if not prev:
        return atual
    out = dict(atual)
    out["has_prev"] = True
    out["prev_code"] = previous.code
    out["prev_total_leads"] = prev.get("total_leads")
    for bloco in ("normal", "vip"):
        if out.get(bloco) and prev.get(bloco):
            b = dict(out[bloco])
            b["prev_total_whatsapp"] = prev[bloco].get("total_whatsapp")
            b["prev_taxa_entrada"] = prev[bloco].get("taxa_entrada")
            b["prev_saida_total"] = prev[bloco].get("saida_total")
            out[bloco] = b
    return out


def _vendas_grupos_whatsapp(launch: Any, previous: Any = None):
    """`previous` opcional: quando informado, mescla prev_dentro_vip/
    prev_dentro_normal/prev_fora/prev_com_telefone do lançamento anterior —
    pauta comparativo no card do debriefing."""
    from frontend.db_readers.whatsapp_groups import read_vendas_grupos_whatsapp
    atual = _get_or_compute(launch.code, "vendas_grupos_whatsapp",
                            lambda: read_vendas_grupos_whatsapp(launch.code))
    if not atual or not previous:
        return atual
    prev = _get_or_compute(previous.code, "vendas_grupos_whatsapp",
                           lambda: read_vendas_grupos_whatsapp(previous.code))
    if not prev:
        return atual
    out = dict(atual)
    out["has_prev"] = True
    out["prev_code"] = previous.code
    out["prev_dentro_vip"] = prev.get("dentro_vip")
    out["prev_dentro_normal"] = prev.get("dentro_normal")
    out["prev_fora"] = prev.get("fora")
    out["prev_com_telefone"] = prev.get("com_telefone")
    return out


def _total_leads_active(launch: Any) -> int | None:
    """Leads do lançamento no Active (estado `lead_utm_lancamento`), SEM depender dos grupos de WhatsApp.
    O card da Captação lia isto de `_leads_x_whatsapp`, que devolve None quando ainda não há contagem de
    grupos — e o lançamento novo (PES-NOV-26, 27/10/26) ficava com "–" mesmo com 15 mil leads no banco."""
    from sqlalchemy import text as _t  # noqa: PLC0415
    from frontend.db import _get_engine  # noqa: PLC0415

    # SEM cache de propósito (29/10/26): é uma contagem barata numa tabela pequena e indexada, e o
    # cache com stale-while-revalidate devolvia o valor da visita anterior — quem abria o card
    # uma vez por dia via sempre o número de ontem (24.500 na tela, 30.055 no banco). Nenhum
    # aquecimento recomputava esta chave, então o re-aquecimento pós-ETL não a alcançava.
    with _get_engine().connect() as conn:
        return int(conn.execute(
            _t("SELECT COUNT(DISTINCT contact_id) FROM lead_utm_lancamento WHERE lancamento_codigo = :code"),
            {"code": launch.code},
        ).fetchone()[0] or 0)


def _utm_cobertura(launch: Any):
    """Cobertura de UTM (ADxxx no utm_term). Sem cache, pelo mesmo motivo de `_total_leads_active`."""
    from frontend.db_readers.leads import read_utm_cobertura
    return read_utm_cobertura(launch.code)


def _whatsapp_groups_resumo(launch: Any):
    """Pico de pessoas ativas nos grupos (não o número de agora, que só cai
    com saída natural — mesmo raciocínio do card Leads x Grupos), Normal ×
    VIP — pauta Resumo Executivo do Debriefing (15/09/26).

    "Total de Grupos" foi removido da exibição (pedido do usuário,
    15/09/26): a tabela bruta do Supabase ficava incompleta em alguns
    lançamentos (ex.: PI-ABR-26, onde uma campanha inteira do SendFlow
    nunca chegou no banco — real era 309/7 Normal/VIP, a tabela só tinha
    133/42) e não dava pra confiar nesse número sem correção manual por
    lançamento."""
    from frontend.db_readers.whatsapp_groups import read_whatsapp_groups
    from frontend.db_readers.whatsapp_sheets import pico_por_bloco

    wa = _get_or_compute(launch.code, "whatsapp_groups_resumo",
                         lambda: read_whatsapp_groups(launch.code))
    if not wa:
        return wa
    picos = pico_por_bloco(launch.code)
    out = dict(wa)
    for bloco in ("normal", "vip"):
        pico = (picos.get(bloco) or {}).get("leads_no_dia") or {}
        if out.get(bloco) and pico.get("valor"):
            b = dict(out[bloco])
            b["total_limpo"] = pico["valor"]
            out[bloco] = b
    return out


def _dia1_sales(launch: Any):
    """Vendas cumulativas hora a hora no dia 1 do carrinho — usado pra
    "Total de Vendas na 1ª Hora" no Resumo Executivo do Debriefing
    (15/09/26; carrinho abre ~8h, "1ª hora" = checkpoint das 9h)."""
    from frontend.db_readers.sales import read_dia1_sales
    return _get_or_compute(launch.code, "dia1_sales",
                           lambda: read_dia1_sales(launch), ttl=ttl_vendas(launch.code))


def _forma_pagamento_entrada(launch: Any):
    from frontend.db_readers.sales import read_forma_pagamento_entrada
    start, end = _window(launch)
    return _get_or_compute(launch.code, f"forma_pagamento_entrada::{start}::{end}",
                           lambda: read_forma_pagamento_entrada(launch.code, start, end),
                           ttl=ttl_vendas(launch.code))


def _compradores_por_dia_grupo(launch: Any):
    from frontend.db_readers.whatsapp_groups import read_compradores_por_dia_grupo
    return _get_or_compute(launch.code, "compradores_por_dia_grupo",
                           lambda: read_compradores_por_dia_grupo(launch.code))


def _disparo_resumo(launch: Any):
    from frontend.db_readers.whatsapp_messages import read_disparo_resumo
    return _get_or_compute(launch.code, "disparo_resumo",
                           lambda: read_disparo_resumo(launch))


def _leads_antigos_compradores(launch: Any, vendas_data: Any):
    from frontend.db_readers.leads import read_leads_antigos_compradores
    return _get_or_compute(launch.code, "leads_antigos_compradores",
                           lambda: read_leads_antigos_compradores(launch.code, vendas_data))


def _ebook_compradores(launch: Any, vendas_data: Any):
    from frontend.db_readers.leads import read_ebook_compradores
    return _get_or_compute(launch.code, "ebook_compradores",
                           lambda: read_ebook_compradores(launch.code, vendas_data))


def _hotmart_recompra(launch: Any, vendas_data: Any):
    from frontend.db_readers.sales import read_hotmart_recompra
    return _get_or_compute(launch.code, "hotmart_recompra",
                           lambda: read_hotmart_recompra(launch.code, vendas_data))


def _qualidade_regiao(launch: Any, vendas_data: Any):
    from frontend.db_readers.sales import read_qualidade_regiao
    return _get_or_compute(launch.code, "qualidade_regiao",
                           lambda: read_qualidade_regiao(launch.code, vendas_data))


def _caminho_comprador(launch: Any, vendas_data: Any):
    from frontend.db_readers.caminho_comprador import read_caminho_comprador
    return _get_or_compute(launch.code, "caminho_comprador",
                           lambda: read_caminho_comprador(launch.code, vendas_data))


def _cadastrados_lancamentos_anteriores(launch: Any, vendas_data: Any):
    from frontend.db_readers.leads import read_cadastrados_lancamentos_anteriores
    return _get_or_compute(launch.code, "cadastrados_lancamentos_anteriores",
                           lambda: read_cadastrados_lancamentos_anteriores(launch.code, vendas_data))


def _landing_pages_por_etapa(launch: Any):
    from frontend.db_readers.ga4 import read_landing_pages_por_etapa
    return _get_or_compute(launch.code, "landing_pages_por_etapa",
                           lambda: read_landing_pages_por_etapa(launch.code))


def _conversao_pagina_captura(launch: Any):
    from frontend.db_readers.ga4 import read_conversao_pagina_captura
    return _get_or_compute(launch.code, "conversao_pagina_captura",
                           lambda: read_conversao_pagina_captura(launch.code))


def _wa_cost(launch: Any):
    """Custo de WhatsApp (config/whatsapp_accounts.yaml, filtrado por produto)
    na MESMA janela usada pro investimento de Meta/Google (_window), pra somar
    junto no Investimento Total."""
    from frontend.utils import _safe_date

    start, end = _window(launch)
    s, e = _safe_date(start), _safe_date(end)
    if not s or not e:
        return None
    return _get_or_compute(launch.code, f"wa_cost::{start}::{end}",
                           lambda: _read_wa_cost(launch.code, s, e))


def _fetch_prev_for_debriefing(launch: Any) -> dict:
    """Sync: busca meta/google/vendas/custo WhatsApp/detalhes Hotmart/
    breakdown diário de Captação do lançamento anterior para comparações no
    debriefing."""
    meta    = _meta(launch)    if getattr(launch, "has_meta",   False) else None
    google  = _google(launch)  if getattr(launch, "has_google", False) else None
    vendas  = _vendas(launch)  if getattr(launch, "has_vendas", False) else None
    wa_cost = _wa_cost(launch)
    hotmart = _hotmart_details(launch) if getattr(launch, "has_hotmart", False) else None
    daily_captacao: list = []
    try:
        _cfg = _launch_cfg(launch.code)
        capt_filter = _cfg.get("filtro_captacao") or "captação"
        capt_start = _cfg.get("captacao_start_date") or _get_global_start(_cfg)
        capt_end   = _cfg.get("captacao_end_date")   or _get_global_end(_cfg)
        rows_capt, _ = read_daily_breakdown(
            launch.code, start_date=capt_start, end_date=capt_end,
            filtro_captacao=capt_filter, filtro_pre_quali=None,
        )
        daily_captacao = rows_capt or []
    except Exception:
        logger.exception("_fetch_prev_for_debriefing: falha ao buscar daily_breakdown de %s", launch.code)
    try:
        tiktok = _tiktok(launch)
    except Exception:
        logger.exception("_fetch_prev_for_debriefing: falha ao ler TikTok de %s", launch.code)
        tiktok = None
    return {"meta": meta, "google": google, "tiktok": tiktok, "vendas": vendas, "wa_cost": wa_cost, "hotmart": hotmart,
            "daily_captacao": daily_captacao}

async def _warm_debriefing(launch: Any, previous: Any, vendas: Any) -> None:
    """Aquece as leituras que só a página /debriefing usa (Typeform perfil e
    engajamento, leads antigos, qualidade por região, caminho do comprador,
    dados do lançamento anterior). Ficavam fora do pre-warm de boot, então a
    primeira pessoa a abrir o debriefing depois de um deploy pagava tudo
    isso na própria requisição (25-90s medidos)."""
    async def _safe(name, fn, *args):
        try:
            await run_in_threadpool(fn, *args)
        except Exception:
            logger.exception("Pre-warming debriefing (%s) falhou para %s", name, launch.code)

    tasks = [
        _safe("perfil_por_anuncio", _perfil_por_anuncio, launch),
        _safe("pesquisa_engajamento", _pesquisa_engajamento, launch),
    ]
    if vendas:
        tasks += [
            _safe("leads_antigos", _leads_antigos_compradores, launch, vendas),
            _safe("qualidade_regiao", _qualidade_regiao, launch, vendas),
            _safe("caminho_comprador", _caminho_comprador, launch, vendas),
            _safe("cadastrados_lancamentos_anteriores", _cadastrados_lancamentos_anteriores, launch, vendas),
        ]
    if previous:
        async def _prev():
            try:
                prev_d = await run_in_threadpool(_fetch_prev_for_debriefing, previous)
                if getattr(previous, "has_ac", False) and prev_d.get("vendas"):
                    await run_in_threadpool(_sales_attribution, previous, prev_d["vendas"])
            except Exception:
                logger.exception("Pre-warming debriefing (anterior %s) falhou", previous.code)
        tasks.append(_prev())
    await asyncio.gather(*tasks)

# ── Cache do /comparativo ──────────────────────────────────────────────────────

def comparativo_cache_key(launch: Any, previous: Any, previous2: Any = None) -> str:
    """Chave do cache do comparativo. Inclui `previous2` porque o dia 1 compara
    a coluna "anterior" com o ciclo dela mesma: o mesmo par (anterior, atual)
    com previous2 diferente dá números diferentes.

    Existe como função porque a rota e o aquecimento já montaram essa chave por
    conta própria e divergiram: o aquecimento gravava sem o `previous2` e a
    rota procurava com ele, então nada batia e TODA primeira abertura do
    /comparativo recalculava do zero (~2min) mesmo com o aquecimento tendo
    acabado de fazer o mesmo trabalho (achado 17/09/26).
    """
    return f"{previous.code}_{launch.code}_{previous2.code if previous2 else 'none'}"


def comparativo_cached(launch: Any, previous: Any, previous2: Any = None, ignorar_cache: bool = False) -> Any:
    """Lê o comparativo do cache ou calcula e grava. Ponto único de leitura e
    escrita dessa entrada — quem precisar do comparativo chama isto."""
    key = comparativo_cache_key(launch, previous, previous2)
    if not ignorar_cache:
        cached = _get_cached(key, "comparativo")
        if cached is not None:
            return cached
    data = read_comparativo(launch, previous, previous2)
    _set_cached(key, "comparativo", data)
    return data


# ── Orquestrador assíncrono ────────────────────────────────────────────────────

async def _fetch_all_data(
    launch: Any,
    needs_tf: bool = False,
    needs_daily: bool = False,
    needs_thumbnails: bool = False,
    needs_comparativo: bool = False,
    previous: Any = None,
    previous2: Any = None,
    needs_vendas_con: bool = False,
    needs_hotmart: bool = False,
    needs_tmb: bool = False,
    needs_ac_camps: bool = False,
    needs_sales_attr: bool = False,
    needs_youtube: bool = False,
    needs_meta_vendas: bool = False,
    needs_google_vendas: bool = False,
) -> dict:
    _errors: list[str] = []

    async def f_meta():
        if not (launch and launch.has_meta): return None
        try: return await run_in_threadpool(_meta, launch)
        except Exception:
            logger.exception("Falha ao ler Meta Ads")
            _errors.append("Meta Ads")
            return None

    async def f_google():
        if not (launch and launch.has_google): return None
        try: return await run_in_threadpool(_google, launch)
        except Exception:
            logger.exception("Falha ao ler Google Ads")
            _errors.append("Google Ads")
            return None

    async def f_vendas():
        if not (launch and launch.has_vendas): return None
        try: return await run_in_threadpool(_vendas, launch)
        except Exception:
            logger.exception("Falha ao ler vendas")
            _errors.append("Vendas")
            return None

    async def f_tfc():
        if not (launch and launch.has_typeform): return 0
        try: return await run_in_threadpool(_typeform_count, launch)
        except Exception:
            logger.exception("Falha ao contar Typeform")
            return 0

    async def f_tf():
        return await run_in_threadpool(_typeform, launch) if launch and needs_tf and launch.has_typeform else None

    async def f_daily():
        # Único f_* que não tinha try/except: uma queda de conexão do pooler
        # aqui (psycopg2 OperationalError) virava 500 na página inteira em vez
        # de só o breakdown diário vazio + aviso (500 real em /debriefing 03/09).
        if not (launch and needs_daily): return ([], [])
        try:
            return await _f_daily_inner()
        except Exception:
            logger.exception("Falha ao ler breakdown diário")
            _errors.append("Breakdown diário")
            return ([], [])

    async def _f_daily_inner():
        _cfg = await run_in_threadpool(_launch_cfg, launch.code)
        capt_filter = _cfg.get("filtro_captacao") or "captação"
        # Sem filtro cadastrado, o padrão tem de ser o nome da etapa NESTE
        # lançamento: campanha da Black se chama `[aquecimento]`, então o
        # literal "pré-qualificação" nunca casava e a página inteira vinha
        # vazia no BV-26 (o guard do template depende deste breakdown).
        preq_filter = _cfg.get("filtro_pre_quali") or etapa_prequali(launch.code).lower()
        capt_start = _cfg.get("captacao_start_date") or _get_global_start(_cfg)
        capt_end   = _cfg.get("captacao_end_date")   or _get_global_end(_cfg)
        preq_start = _cfg.get("pre_quali_start_date") or _get_global_start(_cfg)
        preq_end   = _cfg.get("pre_quali_end_date")   or _get_global_end(_cfg)
        rows_capt, _ = await run_in_threadpool(
            read_daily_breakdown, launch.code,
            start_date=capt_start, end_date=capt_end,
            filtro_captacao=capt_filter, filtro_pre_quali=None,
        )
        _, rows_preq = await run_in_threadpool(
            read_daily_breakdown, launch.code,
            start_date=preq_start, end_date=preq_end,
            filtro_captacao=None, filtro_pre_quali=preq_filter,
        )
        return rows_capt, rows_preq

    async def f_thumb():
        if not (launch and needs_thumbnails): return {}
        drive: dict = {}
        platform: dict = {}
        try:
            drive = await run_in_threadpool(get_drive_thumbnails, launch.code)
        except Exception:
            logger.exception("Falha ao buscar thumbnails do Drive")
        try:
            platform = await run_in_threadpool(get_platform_thumbnails, launch.code)
        except Exception:
            logger.exception("Falha ao buscar thumbnails da API")
        # API tem prioridade (mais estável); Drive preenche o que faltar (ex: Google Ads)
        return {**drive, **platform}

    async def f_comp():
        if not (launch and needs_comparativo and previous): return None
        try:
            return await run_in_threadpool(comparativo_cached, launch, previous, previous2)
        except Exception:
            logger.exception("Falha ao ler dados comparativos")
            _errors.append("Comparativo")
            return None

    async def f_vc():
        if not (launch and needs_vendas_con and launch.has_vendas): return None
        try: return await run_in_threadpool(_vendas_consolidado, launch)
        except Exception:
            logger.exception("Falha ao ler vendas consolidado")
            return None

    async def f_hm():
        if not (launch and needs_hotmart and launch.has_hotmart): return None
        try: return await run_in_threadpool(_hotmart_details, launch)
        except Exception:
            logger.exception("Falha ao ler Hotmart details")
            _errors.append("Hotmart")
            return None

    async def f_tmb():
        if not (launch and needs_tmb and launch.has_tmb): return None
        try: return await run_in_threadpool(_tmb_details, launch)
        except Exception:
            logger.exception("Falha ao ler TMB details")
            _errors.append("TMB")
            return None

    async def f_youtube():
        if not (launch and needs_youtube): return []
        try: return await run_in_threadpool(read_youtube_aulas, launch.code)
        except Exception:
            logger.exception("Falha ao ler YouTube aulas")
            return []

    async def f_wa_cost():
        if not launch: return None
        try: return await run_in_threadpool(_wa_cost, launch)
        except Exception:
            logger.exception("Falha ao ler custo de WhatsApp")
            return None

    async def f_tiktok():
        if not launch: return None
        try: return await run_in_threadpool(_tiktok, launch)
        except Exception:
            logger.exception("Falha ao ler TikTok Ads")
            _errors.append("TikTok Ads")
            return None

    meta, google, vendas, tfc, tf, daily_tuple, thumb, comp, vc, hm, tmb, yt_aulas, wa_cost, tiktok = await asyncio.gather(
        f_meta(), f_google(), f_vendas(), f_tfc(), f_tf(), f_daily(), f_thumb(), f_comp(), f_vc(), f_hm(), f_tmb(), f_youtube(), f_wa_cost(),
        f_tiktok(),
    )

    daily_captacao, daily_preq = daily_tuple if isinstance(daily_tuple, tuple) else (daily_tuple, [])

    async def f_leads():
        if not (launch and launch.has_ac): return None
        try: return await run_in_threadpool(_leads, launch, vendas)
        except Exception:
            logger.exception("Falha ao ler Leads")
            _errors.append("Leads")
            return None

    async def f_ac():
        # Precisa de `vendas` pra cruzar quem abriu/clicou com quem comprou.
        if not (launch and needs_ac_camps): return None
        try: return await run_in_threadpool(read_ac_campaigns, launch, vendas)
        except Exception:
            logger.exception("Falha ao ler campanhas de e-mail")
            _errors.append("Campanhas de e-mail")
            return None

    async def f_sales_attr():
        if not (needs_sales_attr and launch and launch.has_ac and vendas):
            return None
        try: return await run_in_threadpool(_sales_attribution, launch, vendas)
        except Exception:
            logger.exception("Falha ao calcular atribuição de vendas")
            _errors.append("Atribuição")
            return None

    # read_meta/read_google não recebem `vendas` como parâmetro — o cruzamento com
    # vendas já é feito internamente por elas via read_vendas(code) (cacheado). Os
    # flags needs_meta_vendas/needs_google_vendas ficam então apenas documentando a
    # intenção de quem chama; o resultado é sempre o mesmo objeto `meta`/`google`.
    async def f_meta_vendas():
        return meta

    async def f_google_vendas():
        return google

    leads, sales_attr, ac_camps, meta_enriched, google_enriched = await asyncio.gather(
        f_leads(), f_sales_attr(), f_ac(), f_meta_vendas(), f_google_vendas()
    )

    return {
        "meta": meta_enriched, "google": google_enriched, "tiktok": tiktok, "vendas": vendas,
        "typeform_count": tfc, "tf": tf,
        "daily_breakdown": daily_captacao,
        "daily_breakdown_preq": daily_preq,
        "drive_thumbnails": thumb, "comp_data": comp,
        "vendas_con": vc, "hotmart": hm, "tmb": tmb, "ac_summary": ac_camps,
        "leads": leads, "sales_attr": sales_attr,
        "youtube_aulas": yt_aulas,
        "wa_cost": wa_cost,
        "_errors": _errors,
    }
