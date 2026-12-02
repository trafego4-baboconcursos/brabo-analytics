"""
frontend/core.py — Estado compartilhado, lógica de negócio e orquestrador do Brabo Analytics.
Importado por frontend/app.py e por todos os módulos em frontend/routes/.
"""
from __future__ import annotations
from src.constants import etapa_prequali
import sys
import io
import re
import os
import threading as _threading
import time as _time_module
from pathlib import Path
from fastapi import Request
from fastapi.templating import Jinja2Templates

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR       = Path(__file__).resolve().parent
WORKSPACE_ROOT = Path(__file__).resolve().parents[1]
ANALISES_DIR   = WORKSPACE_ROOT / "analises"
ASSETS_DIR     = WORKSPACE_ROOT / "assets"
SRC_DIR        = WORKSPACE_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from datetime import date
from src.anos import ANO_COOKIE, ano_do_codigo, anos_disponiveis, resolver_ano, roda_no_ano
from frontend.db_readers import (
    discover_launches, get_launch, Launch,
    read_comparativo, AcCampaignSummary,
    read_launch_config, save_launch_config, ConfigInvalida, create_launch, count_campaigns_for_filter, get_drive_thumbnails,
    autodetect_launch_data,
    get_user_by_email, get_user_by_id, list_users, create_user,
    update_user, update_last_login, bootstrap_admin_if_needed,
    create_invite, get_invite, use_invite, list_invites, delete_invite,
    list_section_views, save_section_view, rename_section_view,
    set_section_view_padrao, delete_section_view, SectionViewErro,
    ROLE_LABELS, PRODUCT_LABELS,
    get_etl_status as _db_get_etl_status,
)
from frontend.ad_accounts import (
    KNOWN_GOOGLE_ACCOUNTS, KNOWN_META_ACCOUNTS,
    get_google_accounts, get_meta_accounts,
)
from frontend.calendar_parser import parse_calendar
from frontend.utils import _norm_text
from frontend.formatters import fmt_brl, fmt_num, fmt_pct, fmt_br_date, fmt_brl_exato, fmt_pct_taxa
from frontend.cache import _get_cached, _set_cached, _invalidate, _CACHE  # noqa: E402
from frontend.auth import (  # noqa: E402
    BRABO_USER, BRABO_PASS, COOKIE_SECURE, ROUTE_PERMISSIONS,
    _hash_password, _verify_password,
    _decode_session, _set_session_cookie,
    _get_current_user, _filter_launches_for_user,
    _check_login_rate_limit, _record_login_attempt,
)
from frontend.services.attribution import (  # noqa: F401
    _extract_ad_code, _classify_campaign, _classify_google_campaign_type,
    _utm_score, _inc_sales,
    _sales_attribution, _creative_overview,
)
from frontend.services.fetch import (  # noqa: E402
    _fetch_all_data, _fetch_prev_for_debriefing,
    _meta, _google, _vendas,
)
from frontend.services.debriefing import _compute_debriefing_ctx  # noqa: F401,E402
from frontend.services.instagram import get_instagram_profiles, _load_experts  # noqa: F401,E402
from frontend.db_readers.instagram_detail import read_instagram_detail  # noqa: F401,E402
from frontend.db_readers.perpetuo import read_perpetuo, VERTICALS as PERPETUO_VERTICALS  # noqa: F401,E402
from frontend.db_readers.distribuicao import read_distribuicao  # noqa: F401,E402
from logger import get_logger

logger = get_logger("frontend")

# ── Validação de variáveis de ambiente críticas ────────────────────────────────
_REQUIRED_ENV = ["SUPABASE_DB_URL", "SUPABASE_USERS_URL"]
_MISSING_ENV = [v for v in _REQUIRED_ENV if not os.environ.get(v)]
if _MISSING_ENV:
    logger.error(
        "Variáveis de ambiente obrigatórias ausentes: %s — o app vai falhar ao acessar o banco de dados",
        _MISSING_ENV,
    )
if os.environ.get("SECRET_KEY", "").startswith("brabo-dev"):
    logger.warning("SECRET_KEY usando valor padrão inseguro — configure uma chave forte em produção")

_APP_START_TIME = _time_module.time()

# ── Templates ──────────────────────────────────────────────────────────────────
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Compatibilidade do Jinja2Templates com assinaturas Starlette antigas
_original_template_response = templates.TemplateResponse
def _compat_template_response(*args, **kwargs):
    if len(args) >= 1 and isinstance(args[0], str):
        name = args[0]
        context = args[1] if len(args) > 1 else kwargs.get("context", {})
        request = context.get("request")
        return _original_template_response(request=request, name=name, context=context, **{k: v for k, v in kwargs.items() if k not in ("name", "context", "request")})
    return _original_template_response(*args, **kwargs)
templates.TemplateResponse = _compat_template_response

# ── Formatadores Jinja2 ────────────────────────────────────────────────────────
templates.env.filters["brl"] = fmt_brl
templates.env.filters["num"] = fmt_num
templates.env.filters["pct"] = fmt_pct
templates.env.filters["br_date"] = fmt_br_date
templates.env.filters["brl_exato"] = fmt_brl_exato   # Decimal do comercial, ROUND_HALF_UP
templates.env.filters["pct_taxa"] = fmt_pct_taxa     # 0.0075 -> "0,75%"
from src.landing_pages import faixa as _faixa_cwv  # noqa: E402
templates.env.filters["faixa"] = lambda valor, metrica: _faixa_cwv(metrica, valor)


# ── Estáticos com cache-busting ────────────────────────────────────────────────
STATIC_DIR = BASE_DIR / "static"


def static_url(caminho: str) -> str:
    """URL de um arquivo de ``frontend/static/`` com ``?v=<mtime>``.

    O ``Cache-Control: no-store`` do middleware vale só para ``text/html`` — CSS e
    JS são cacheados pelo navegador, então sem o sufixo a pessoa continuaria vendo
    a versão antiga depois de um deploy. O ``stat`` roda a cada render (são ~14
    arquivos por página, custo irrelevante perto de uma query) de propósito: com
    cache em memória, editar um ``.css`` em dev não apareceria sem reiniciar o
    servidor, já que o ``--reload`` do uvicorn só observa ``.py``.
    """
    try:
        versao = int((STATIC_DIR / caminho).stat().st_mtime)
    except OSError:
        return f"/static/{caminho}"  # arquivo sumiu: serve sem versão, o 404 aparece no console
    return f"/static/{caminho}?v={versao}"


templates.env.globals["static_url"] = static_url

# Cores categóricas de temperatura, compartilhadas entre funil/insights/audiências
# (antes cada template redeclarava o dict — divergiam com o tempo).
templates.env.globals["TEMP_COLORS"] = {
    "Quente": "#f5576c", "Frio": "#667eea",
    "Específico": "#ff9800", "Especifico": "#ff9800",
    "Outros": "#9ca3af",
}

# ── Cache de lançamentos ───────────────────────────────────────────────────────
_LAUNCHES_CACHE: list[Launch] = []
_LAUNCHES_CACHE_AT: float = 0.0
_LAUNCHES_CACHE_TTL: int = 300
_LAUNCHES_DB_OK: bool = True
_LAUNCHES_REFRESHING = _threading.Lock()

def _refresh_launches() -> list[Launch]:
    global _LAUNCHES_CACHE, _LAUNCHES_CACHE_AT, _LAUNCHES_DB_OK
    result = discover_launches(ANALISES_DIR)
    if result:
        _LAUNCHES_CACHE = result
        _LAUNCHES_CACHE_AT = _time_module.time()
        _LAUNCHES_DB_OK = True
    else:
        _LAUNCHES_DB_OK = False
    return result

def get_launches() -> list[Launch]:
    """Stale-while-revalidate: com cache expirado, devolve a lista antiga na hora
    e atualiza num thread de fundo — nenhum request paga o custo do discover."""
    now = _time_module.time()
    if _LAUNCHES_CACHE and (now - _LAUNCHES_CACHE_AT) < _LAUNCHES_CACHE_TTL:
        return _LAUNCHES_CACHE
    if _LAUNCHES_CACHE:
        if _LAUNCHES_REFRESHING.acquire(blocking=False):
            def _bg():
                try:
                    _refresh_launches()
                except Exception:
                    logger.exception("Refresh de lançamentos em background falhou")
                finally:
                    _LAUNCHES_REFRESHING.release()
            _threading.Thread(target=_bg, daemon=True).start()
        return _LAUNCHES_CACHE
    # cache frio (primeiro request pós-boot): não tem o que servir, computa inline
    return _refresh_launches() or _LAUNCHES_CACHE

def reset_launches_cache() -> None:
    global _LAUNCHES_CACHE_AT
    _LAUNCHES_CACHE_AT = 0.0

def resolve_launch(launch_code: str | None, launches: list[Launch]) -> Launch | None:
    if launch_code:
        return get_launch(launches, launch_code)
    for launch in reversed(launches):
        if launch.has_meta and launch.has_google and launch.has_vendas:
            return launch
    for launch in reversed(launches):
        if launch.has_meta or launch.has_google or launch.has_vendas or launch.has_ac or launch.has_typeform:
            return launch
    return launches[-1] if launches else None

def find_previous_launch(launch: Launch, all_launches: list[Launch]) -> Launch | None:
    if not launch or not launch.product or not launch.data_inicio:
        return None
    same_product = [
        l for l in all_launches
        if l.product == launch.product
        and l.data_inicio is not None
        and l.data_inicio < launch.data_inicio
        and l.code != launch.code
    ]
    if not same_product:
        return None
    return max(same_product, key=lambda l: l.data_inicio)


def read_comparativo_historico(launch: Launch, all_launches: list[Launch], n: int = 8) -> list[dict]:
    """Comparativo de Vendas (Comercial x Orgânico) multi-lançamento — pauta
    debriefing (apresentação legada). Sobe a cadeia de lançamentos anteriores
    do mesmo produto até `n` lançamentos (incluindo o atual), busca
    meta/google/vendas de cada um (leitores cacheados 1h) e monta uma linha
    por lançamento, mais antigo primeiro."""
    if not launch:
        return []
    chain = []
    cur = launch
    for _ in range(n):
        chain.append(cur)
        cur = find_previous_launch(cur, all_launches)
        if not cur:
            break
    chain.reverse()

    def _linha(l):
        m = _meta(l) if getattr(l, "has_meta", False) else None
        g = _google(l) if getattr(l, "has_google", False) else None
        v = _vendas(l) if getattr(l, "has_vendas", False) else None
        t = _tiktok_seguro(l)
        invest = (float(getattr(m, "total_gasto", 0) or 0) + float(getattr(g, "total_custo", 0) or 0)
                  + float(getattr(t, "total_gasto", 0) or 0))
        total_vendas = int(getattr(v, "total_vendas", 0) or 0)
        por_canal = getattr(v, "por_canal", {}) or {}
        comercial_cs = int((por_canal.get("Comercial") or {}).get("vendas", 0)) + int((por_canal.get("IA") or {}).get("vendas", 0))
        organicas = int((por_canal.get("Orgânico") or {}).get("vendas", 0))
        return {
            "code": l.code, "invest": invest, "vendas": total_vendas,
            "custo_venda": (invest / total_vendas) if total_vendas > 0 else 0.0,
            "comercial_cs": comercial_cs, "organicas": organicas,
            "pct_comercial_cs": (comercial_cs / total_vendas * 100) if total_vendas > 0 else 0.0,
            "pct_organicas": (organicas / total_vendas * 100) if total_vendas > 0 else 0.0,
        }

    return [_linha(l) for l in chain]


def _tiktok_seguro(launch: Launch):
    """TikTok do lançamento para as tabelas históricas; falha de leitura não derruba a linha."""
    from frontend.services.fetch import _tiktok  # noqa: PLC0415
    try:
        return _tiktok(launch)
    except Exception:
        logger.exception("TikTok: falha ao ler %s para o histórico", getattr(launch, "code", "?"))
        return None


def read_historico_grande(launch: Launch, all_launches: list[Launch], n: int = 8) -> list[dict]:
    """Tabela histórica grande multi-lançamento — pauta debriefing
    (apresentação legada): Vendas/ROAS/Investimento/Receita/Lucro/Leads/CPL/
    tamanho dos grupos de WhatsApp/Pico da Aula 1/Comparecimento da Aula 1/
    Divisão Quente-Captação-Remarketing, por lançamento da mesma cadeia
    (find_previous_launch) usada em read_comparativo_historico."""
    from frontend.db_readers.whatsapp_groups import read_whatsapp_groups
    from frontend.db_readers.youtube_aulas import read_youtube_aulas
    from frontend.services.orcamento import get_etapa
    from frontend.db import _get_engine
    from sqlalchemy import text as _text

    if not launch:
        return []
    chain = []
    cur = launch
    for _ in range(n):
        chain.append(cur)
        cur = find_previous_launch(cur, all_launches)
        if not cur:
            break
    chain.reverse()

    def _linha(l):
        m = _meta(l) if getattr(l, "has_meta", False) else None
        g = _google(l) if getattr(l, "has_google", False) else None
        v = _vendas(l) if getattr(l, "has_vendas", False) else None

        t = _tiktok_seguro(l)
        invest = (float(getattr(m, "total_gasto", 0) or 0) + float(getattr(g, "total_custo", 0) or 0)
                  + float(getattr(t, "total_gasto", 0) or 0))
        total_vendas = int(getattr(v, "total_vendas", 0) or 0)
        receita_bruta = float(getattr(v, "total_receita_bruta", 0) or 0)
        receita_liquida = float(getattr(v, "total_receita_liquida", 0) or 0)
        lucro = receita_liquida - invest

        try:
            with _get_engine().connect() as conn:
                total_leads = int(conn.execute(
                    _text("SELECT COUNT(DISTINCT contact_id) FROM lead_utm_lancamento WHERE lancamento_codigo = :code"), {"code": l.code}
                ).fetchone()[0] or 0)
        except Exception:
            total_leads = 0
        cpl = invest / total_leads if total_leads > 0 else 0.0

        wa = read_whatsapp_groups(l.code) or {}
        grupos_wpp = int((wa.get("normal") or {}).get("total_limpo") or 0)
        grupos_vip = int((wa.get("vip") or {}).get("total_limpo") or 0)

        aulas = read_youtube_aulas(l.code) or []
        aula1 = next((a for a in aulas if a.aula_num == 1), aulas[0] if aulas else None)
        pico_aula1 = int(getattr(aula1, "peak_concurrent", 0) or 0) if aula1 else None
        comp_aula1 = (pico_aula1 / grupos_wpp * 100) if (pico_aula1 and grupos_wpp > 0) else None

        e_pq = get_etapa(m, g, etapa_prequali(l.code), tiktok=t)
        e_capt = get_etapa(m, g, "Captação", tiktok=t)
        e_rmk = get_etapa(m, g, "Remarketing", tiktok=t)
        div_total = e_pq["invest"] + e_capt["invest"] + e_rmk["invest"]
        div_qcr = {
            "quente": (e_pq["invest"] / div_total * 100) if div_total > 0 else 0.0,
            "captacao": (e_capt["invest"] / div_total * 100) if div_total > 0 else 0.0,
            "remarketing": (e_rmk["invest"] / div_total * 100) if div_total > 0 else 0.0,
        }

        return {
            "code": l.code, "vendas": total_vendas,
            "roas": (receita_bruta / invest) if invest > 0 else 0.0,
            "invest": invest, "receita_bruta": receita_bruta, "receita_liquida": receita_liquida,
            "lucro": lucro, "leads": total_leads, "cpl": cpl,
            "grupos_wpp": grupos_wpp, "grupos_vip": grupos_vip,
            "pico_aula1": pico_aula1, "comp_aula1": comp_aula1,
            "div_qcr": div_qcr,
        }

    return [_linha(l) for l in chain]

# ── V1 Reports ────────────────────────────────────────────────────────────────
V1_REPORTS = [
    {"key": "dashboard", "label": "Dashboard / Indice", "v2_path": "/captacao", "v1_file": "INDEX_[{code}].html", "needs": []},
    {"key": "funil", "label": "Funil", "v2_path": "/funil", "v1_file": "ANALISE_FUNIL_[{code}].html", "needs": ["meta", "google", "vendas"]},
    {"key": "meta", "label": "Meta Ads", "v2_path": "/meta", "v1_file": "ANALISE_META_ADS_[{code}].html", "needs": ["meta"]},
    {"key": "google", "label": "Google Ads", "v2_path": "/google", "v1_file": "ANALISE_GOOGLE_ADS_[{code}].html", "needs": ["google"]},
    {"key": "vendas", "label": "Vendas", "v2_path": "/vendas", "v1_file": "ANALISE_VENDAS_[{code}].html", "needs": ["vendas"]},
    {"key": "meta_audiences", "label": "Meta Audiencias", "v2_path": "/meta-audiences", "v1_file": "ANALISE_META_AUDIENCES_[{code}].html", "needs": ["meta"]},
    {"key": "google_audiences", "label": "Google Audiencias", "v2_path": "/google-audiences", "v1_file": "ANALISE_GOOGLE_AUDIENCES_[{code}].html", "needs": ["google"]},
    {"key": "crm_campanhas", "label": "CRM Campanhas", "v2_path": "/crm-campanhas", "v1_file": "ANALISE_CRM_CAMPANHAS_[{code}].html", "needs": []},
]

def _v1_url_if_exists(launch: Launch | None, filename_template: str) -> str | None:
    if not launch:
        return None
    filename = filename_template.format(code=launch.code)
    if (launch.folder / filename).exists():
        return f"/analises/[{launch.code}]/{filename}"
    return None

def _v2_url(path: str, launch: Launch | None) -> str:
    if not launch:
        return path
    sep = "&" if "?" in path else "?"
    return f"{path}{sep}launch_code={launch.code}"

def _v1_reports_for_launch(launch: Launch | None) -> list[dict]:
    data_flags = {
        "meta": bool(launch and launch.has_meta),
        "google": bool(launch and launch.has_google),
        "vendas": bool(launch and launch.has_vendas),
        "ac": bool(launch and launch.has_ac),
        "typeform": bool(launch and launch.has_typeform),
    }
    reports: list[dict] = []
    for report in V1_REPORTS:
        v1_url = _v1_url_if_exists(launch, report["v1_file"])
        missing_needs = [need for need in report["needs"] if not data_flags.get(need)]
        reports.append({
            **report,
            "v1_url": v1_url,
            "v1_exists": bool(v1_url),
            "v2_url": _v2_url(report["v2_path"], launch),
            "v2_ready": not missing_needs,
            "missing_needs": missing_needs,
        })
    return reports

# ── Contexto base ──────────────────────────────────────────────────────────────

def _tem_boas_vindas(codigo: str | None) -> bool:
    """O lançamento tem a página Boas-vindas (carrinho)? Só olha o prefixo, sem banco."""
    try:
        from frontend.services.monitor_boas_vindas import tem_monitor  # noqa: PLC0415
        return tem_monitor(codigo)
    except Exception:  # noqa: BLE001 — menu nunca quebra por causa disso
        return False


def _build_funis_nav_groups(launch, active_code, page, current_user, previous_launch) -> list[dict]:
    """Grupos de navegação do modo Funis — usados tanto na barra horizontal
    (desktop) quanto na lista vertical dentro da gaveta (mobile), pra não
    duplicar a lógica de habilitado/desabilitado e visibilidade por role."""
    def _href(path: str) -> str:
        return f"{path}?launch_code={active_code}" if active_code else path

    user_role = (current_user or {}).get("role") if current_user else None
    # "leitura" enxerga os mesmos grupos de admin/analista (só não edita —
    # a trava é o ROUTE_PERMISSIONS/checagem dos POSTs, não o menu).
    is_admin_or_analista = not current_user or user_role in ("admin", "analista", "leitura")
    is_trafego = bool(current_user) and user_role == "trafego"

    groups = [
        {
            "key": "visao_geral", "label": "Visão Geral", "icon": "ti-layout-dashboard",
            "links": [
                {"page": "index", "label": "Início", "icon": "ti-home",
                 "href": _href("/"), "enabled": True},
                {"page": "pre_qualificacao", "label": "Pré-Qualificação", "icon": "ti-list-check",
                 "href": _href("/pre-qualificacao"), "enabled": True},
                {"page": "captacao", "label": "Captação", "icon": "ti-target-arrow",
                 "href": _href("/captacao"), "enabled": True},
                {"page": "funil", "label": "Funil Completo", "icon": "ti-git-merge",
                 "href": _href("/funil"), "enabled": True},
                {"page": "insights", "label": "Insights", "icon": "ti-bulb",
                 "href": _href("/insights"), "enabled": True},
                {"page": "comparativo", "label": "Comparativo", "icon": "ti-arrows-exchange",
                 "href": f"/comparativo?launch_code={active_code}", "enabled": bool(previous_launch)},
                {"page": "aulas_ao_vivo", "label": "Aulas Ao Vivo", "icon": "ti-brand-youtube",
                 "href": _href("/aulas-ao-vivo"), "enabled": True},
                {"page": "debriefing", "label": "Debriefing", "icon": "ti-clipboard-check",
                 "href": _href("/debriefing"), "enabled": True},
                {"page": "verba", "label": "Verba do Lançamento", "icon": "ti-cash",
                 "href": _href("/verba"), "enabled": True},
                {"page": "resumo", "label": "Resumo", "icon": "ti-layout-dashboard",
                 "href": _href("/resumo"), "enabled": True},
            ],
        },
        {
            "key": "midia_paga", "label": "Mídia Paga", "icon": "ti-speakerphone",
            "links": [
                {"page": "meta", "label": "Meta Ads", "icon": "ti-brand-meta",
                 "href": _href("/meta"), "enabled": bool(launch and launch.has_meta)},
                {"page": "google", "label": "Google Ads", "icon": "ti-brand-google",
                 "href": _href("/google"), "enabled": bool(launch and launch.has_google)},
                {"page": "criativos", "label": "Criativos", "icon": "ti-palette",
                 "href": _href("/criativos"), "enabled": bool(launch and launch.has_meta)},
            ],
        },
    ]

    if is_admin_or_analista:
        groups.append({
            "key": "leads_audiencias", "label": "Leads & Audiências", "icon": "ti-users",
            "links": [
                {"page": "leads", "label": "Leads Confronto", "icon": "ti-users",
                 "href": _href("/leads"), "enabled": bool(launch and launch.has_ac)},
                {"page": "analise-copys", "label": "Análise de Copys", "icon": "ti-message-2",
                 "href": _href("/analise-copys"), "enabled": bool(launch and launch.has_meta)},
                {"page": "crm_campanhas", "label": "Campanhas (E-mails)", "icon": "ti-mail",
                 "href": _href("/crm-campanhas"), "enabled": bool(launch and launch.has_ac)},
                # Compras x automação de boas-vindas no dia de abertura do carrinho
                # (frontend/routes/boas_vindas.py). Só PES/PI/PBB usam essa automação.
                {"page": "boas_vindas", "label": "Boas-vindas (carrinho)", "icon": "ti-mail-heart",
                 "href": _href("/boas-vindas"), "enabled": _tem_boas_vindas(active_code)},
                {"page": "meta-audiences", "label": "Meta Audiências", "icon": "ti-user-check",
                 "href": _href("/meta-audiences"), "enabled": bool(launch and launch.has_meta)},
                {"page": "google-audiences", "label": "Google Audiências", "icon": "ti-trending-up",
                 "href": _href("/google-audiences"), "enabled": bool(launch and launch.has_google)},
                {"page": "publicos", "label": "Públicos", "icon": "ti-target-arrow",
                 "href": _href("/publicos"), "enabled": bool(launch and (launch.has_meta or launch.has_google))},
                {"page": "landing-pages", "label": "Landing Pages", "icon": "ti-world-www",
                 "href": _href("/landing-pages"), "enabled": bool(launch)},
                {"page": "pesquisas", "label": "Pesquisas", "icon": "ti-clipboard-list",
                 "href": _href("/pesquisas"), "enabled": bool(launch and launch.has_typeform)},
                {"page": "whatsapp", "label": "Grupos de WhatsApp", "icon": "ti-brand-whatsapp",
                 "href": _href("/whatsapp"), "enabled": True},
            ],
        })
    elif is_trafego:
        groups.append({
            "key": "audiencias", "label": "Audiências", "icon": "ti-users",
            "links": [
                {"page": "meta-audiences", "label": "Meta Audiências", "icon": "ti-user-check",
                 "href": _href("/meta-audiences"), "enabled": bool(launch and launch.has_meta)},
                {"page": "google-audiences", "label": "Google Audiências", "icon": "ti-trending-up",
                 "href": _href("/google-audiences"), "enabled": bool(launch and launch.has_google)},
                {"page": "publicos", "label": "Públicos", "icon": "ti-target-arrow",
                 "href": _href("/publicos"), "enabled": bool(launch and (launch.has_meta or launch.has_google))},
                {"page": "landing-pages", "label": "Landing Pages", "icon": "ti-world-www",
                 "href": _href("/landing-pages"), "enabled": bool(launch)},
            ],
        })

    if is_admin_or_analista:
        groups.append({
            "key": "vendas", "label": "Vendas", "icon": "ti-coin",
            "links": [
                {"page": "vendas", "label": "Vendas", "icon": "ti-coin",
                 "href": _href("/vendas"), "enabled": bool(launch and launch.has_vendas)},
                {"page": "hotmart", "label": "Hotmart", "icon": "ti-file-text",
                 "href": _href("/hotmart"), "enabled": bool(launch and launch.has_hotmart)},
                {"page": "tmb", "label": "TMB", "icon": "ti-file-text",
                 "href": _href("/tmb"), "enabled": bool(launch and launch.has_tmb)},
                # Afiliado é campo só da Hotmart — o TMB não tem coluna nenhuma
                # disso, por isso o enabled segue has_hotmart.
                {"page": "afiliados", "label": "Afiliados", "icon": "ti-users-group",
                 "href": _href("/afiliados"), "enabled": bool(launch and launch.has_hotmart)},
            ],
        })

    for group in groups:
        group["active"] = any(item["page"] == page for item in group["links"])
    # Black: o menu usa o vocabulário da Black. Pré-Qualificação vira Aquecimento,
    # a Captação se divide nas duas trilhas (Base Forte e Black Vitalícia — "BV").
    # Só vale para a Black; lançamento normal fica como sempre foi.
    from src.constants import e_black  # noqa: PLC0415

    if active_code and e_black(active_code):
        links = groups[0]["links"]
        novo: list[dict] = []
        for link in links:
            if link["page"] == "pre_qualificacao":
                novo.append({**link, "label": etapa_prequali(active_code)})
            elif link["page"] == "captacao":
                novo.append({"page": "captacao_base_forte", "label": "Captação Base Forte",
                             "icon": "ti-users-group",
                             "href": f"/captacao?launch_code={active_code}&trilha=base-forte",
                             "enabled": True})
                novo.append({**link, "label": "Captação BV",
                             "href": f"/captacao?launch_code={active_code}&trilha=vitalicia"})
            else:
                novo.append(link)
        groups[0]["links"] = novo
    return groups


# Nome curto da vertical para o selo ao lado de "Perpétuo" no menu (a lista usa o nome completo)
_PERPETUO_NOME_CURTO = {"pmq-tjsp": "PMQ - TJ-SP", "pmq-inss": "PMQ - INSS", "pmq-pbb": "PMQ - BB"}


def _build_perpetuo_nav_items(current_path: str, active_code: str | None) -> list[dict]:
    """Submenu fixo do modo Perpétuo — as 4 verticais (Mestre em Questões
    TJ-SP/INSS/BB + Planner), pedido explicitamente pelo usuário (diferente
    do modo Redes Sociais, que só linka de volta pro índice)."""
    # "Resumo" (/perpetuo) vem acima das verticais: painel executivo das 4 somadas + mês a mês (25/11/26).
    items = [{"slug": "resumo", "label": "Resumo", "curto": "Resumo",
              "href": "/perpetuo" + (f"?launch_code={active_code}" if active_code else ""),
              "active": current_path.rstrip("/") == "/perpetuo"}]
    for slug, info in PERPETUO_VERTICALS.items():
        href = f"/perpetuo/{slug}"
        if active_code:
            href += f"?launch_code={active_code}"
        items.append({"slug": slug, "label": info["nome"], "curto": _PERPETUO_NOME_CURTO.get(slug, info["nome"]),
                      "href": href, "active": current_path == f"/perpetuo/{slug}"})
    return items


def _identidade_expert(account: dict) -> dict:
    """Dados do selo de expert no menu: foto (servida por /avatar), primeiro nome e o resto, iniciais."""
    partes = str(account.get("name") or account["username"]).split()
    primeiro, resto = partes[0], " ".join(partes[1:])
    return {"foto": f"/avatar/{account['username']}", "primeiro": primeiro, "resto": resto,
            "iniciais": (primeiro[:1] + (resto[:1] if resto else "")).upper()}


def _build_distribuicao_nav_items(current_path: str, active_code: str | None) -> list[dict]:
    """Submenu do modo Distribuição de Conteúdo — um item por expert já
    cadastrado em config/instagram_accounts.yaml (mesma fonte da aba
    Redes Sociais/Instagram, lado pago em vez do orgânico)."""
    items = []
    for account in _load_experts():
        username = account["username"]
        href = f"/distribuicao/{username}"
        if active_code:
            href += f"?launch_code={active_code}"
        items.append({"username": username, "label": account["name"], "href": href,
                      "active": current_path == f"/distribuicao/{username}", **_identidade_expert(account)})
    # Perfis só da distribuição paga (sem Instagram). Quem tem `backup_de` (Ivan Neto) já soma no cartão do
    # perfil principal e não ganha item próprio.
    from frontend.db_readers.distribuicao import _load_distribuicao_extra  # noqa: PLC0415
    for account in _load_distribuicao_extra():
        if account.get("backup_de"):
            continue
        username = account["username"]
        href = f"/distribuicao/{username}"
        if active_code:
            href += f"?launch_code={active_code}"
        items.append({"username": username, "label": account["name"], "href": href,
                      "active": current_path == f"/distribuicao/{username}", **_identidade_expert(account)})
    return items


def _build_redes_sociais_nav_items(current_path: str, active_code: str | None) -> list[dict]:
    """Submenu do modo Redes Sociais — mesma lista de experts da Distribuição
    (lado orgânico, em vez do pago), um item por perfil cadastrado."""
    items = []
    for account in _load_experts():
        username = account["username"]
        href = f"/instagram/{username}"
        if active_code:
            href += f"?launch_code={active_code}"
        items.append({"username": username, "label": account["name"], "href": href,
                      "active": current_path == f"/instagram/{username}", **_identidade_expert(account)})
    return items


_NIVEL_FALHA_TTL = 60.0
_nivel_falhou: dict[str, float] = {}


def _nivel_comercial_ctx(user: dict) -> str | None:
    """Nível na área Comercial para o menu (Ruling 3). O menu não é a trava — cada rota
    checa de novo. Banco fora do ar não derruba a página: some só o item, e a falha fica
    em cache curto para não repetir a tentativa a cada página."""
    import time as _t  # noqa: PLC0415
    from frontend.auth import _CMRC_AREA  # noqa: PLC0415
    from frontend.services.comercial import acesso as _ac  # noqa: PLC0415
    if (user or {}).get("role") not in _CMRC_AREA:
        return None
    email = ((user or {}).get("email") or "").strip().lower()
    falhou = _nivel_falhou.get(email)
    if falhou and _t.monotonic() - falhou < _NIVEL_FALHA_TTL:
        return None
    try:
        a = _ac.acesso_comercial(user)
    except Exception:
        logger.warning("nível comercial indisponível para o menu (banco operacional?)", exc_info=True)
        _nivel_falhou[email] = _t.monotonic()
        return None
    return a.nivel if a else None


def _base_ctx(
    request: Request,
    page: str,
    title: str,
    launch: Launch | None,
    launches: list[Launch],
    **extra,
) -> dict:
    current_user = _get_current_user(request)
    visible_launches = _filter_launches_for_user(launches, current_user)

    month_order = {"JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6, "JUL": 7, "AGO": 8, "SET": 9, "OUT": 10, "NOV": 11, "DEZ": 12}
    # Ano global (seletor do Calendário): ?ano= → cookie → ano corrente. O seletor de lançamentos
    # lista só os do ano escolhido (pelo ano do código: PI-JAN-27 só aparece com 2027 selecionado, mesmo
    # começando em 14/12/26), mais o lançamento aberto, de qualquer ano. O Calendário e a página
    # Lançamentos continuam mostrando o que atravessa o ano (`roda_no_ano`).
    _anos = anos_disponiveis(visible_launches)
    ano_sel = resolver_ano(_anos, request.query_params.get("ano"), request.cookies.get(ANO_COOKIE))
    _no_ano = {l.code for l in visible_launches if ano_do_codigo(l.code) == ano_sel}
    _no_ano |= {l.code for l in roda_no_ano(visible_launches, ano_sel) if ano_do_codigo(l.code) is None}  # sem ano no código
    launch_groups: list[dict] = []
    grouped_launches = sorted(
        visible_launches,
        key=lambda item: (item.product_order, ano_do_codigo(item.code) or 0, month_order.get(item.short, 99), item.code),
    )
    for item in grouped_launches:
        if item.code not in _no_ano and not (launch and item.code == launch.code):
            continue
        if not launch_groups or launch_groups[-1]["product"] != item.product:
            launch_groups.append({
                "product": item.product,
                "product_name": item.product_name,
                "launches": [],
            })
        launch_groups[-1]["launches"].append(item)

    v1_launch_url = None
    if launch:
        v1_launch_url = _v1_url_if_exists(launch, "INDEX_[{code}].html")

    if page == "instagram":
        nav_mode = "redes_sociais"
    elif page in ("perpetuo", "perpetuo_resumo"):
        # perpetuo_resumo = /perpetuo. Nome próprio porque o `page` vira o data-page do <body>, e é a chave da
        # ordem/estado das seções salvos no navegador (secoes.js): Resumo e produtos não podem dividir a mesma.
        nav_mode = "perpetuo"
    elif page == "distribuicao":
        nav_mode = "distribuicao"
    elif page == "lancamentos":
        nav_mode = "lancamentos"
    elif page == "calendario":
        nav_mode = "calendario"
    elif page == "atendimento" or page.startswith("comercial"):
        nav_mode = "comercial"
    elif page == "links":
        nav_mode = "links"
    else:
        nav_mode = "funis"

    previous_launch = find_previous_launch(launch, launches) if launch else None
    nav_groups = (
        _build_funis_nav_groups(launch, launch.code if launch else None, page, current_user, previous_launch)
        if nav_mode == "funis" else []
    )
    active_code = launch.code if launch else None
    # Sempre computados (não só quando já está no modo) — o picker de cada
    # modo, na trilha, precisa da lista pra abrir o dropdown de qualquer
    # página do sistema, igual o seletor de lançamento.
    perpetuo_nav_items = _build_perpetuo_nav_items(request.url.path, active_code)
    distribuicao_nav_items = _build_distribuicao_nav_items(request.url.path, active_code)
    redes_sociais_nav_items = _build_redes_sociais_nav_items(request.url.path, active_code)
    perpetuo_current = next((i for i in perpetuo_nav_items if i["active"]), None)
    distribuicao_current = next((i for i in distribuicao_nav_items if i["active"]), None)
    redes_sociais_current = next((i for i in redes_sociais_nav_items if i["active"]), None)
    _experts = _load_experts()
    distribuicao_first_username = _experts[0]["username"] if _experts else None

    return {
        "request":         request,
        "page":            page,
        "nav_mode":        nav_mode,
        "nav_groups":      nav_groups,
        "perpetuo_nav_items":      perpetuo_nav_items,
        "distribuicao_nav_items":  distribuicao_nav_items,
        "redes_sociais_nav_items": redes_sociais_nav_items,
        "perpetuo_current":        perpetuo_current,
        "distribuicao_current":    distribuicao_current,
        "redes_sociais_current":   redes_sociais_current,
        "distribuicao_first_username": distribuicao_first_username,
        "title":           title,
        "launch":          launch,
        "launches":        visible_launches,
        "launch_groups":   launch_groups,
        "ano_sel":         ano_sel,
        "ano_atual":       date.today().year,
        "anos_disponiveis": _anos,
        "v1_launch_url":   v1_launch_url,
        "active_code":     active_code,
        "accent":          launch.accent if launch else "#2f5ee3",
        "previous_launch": previous_launch,
        "current_user":    current_user,
        "nivel_comercial": _nivel_comercial_ctx(current_user),
        "db_ok":           _LAUNCHES_DB_OK,
        "etl_status":      get_etl_status(),
        "etl_stale_hours": ETL_STALE_HOURS,
        # Problemas que o vigia do ETL achou na última rodada (memória, sem
        # consulta por página) — ver frontend/services/vigia_etl.py.
        "vigia_etl":       _problemas_vigia_etl(),
        **extra,
    }

# ── Contas de anúncio por projeto (config/project_accounts.yaml) ──────────────
_PROJECT_ACCOUNTS_PATH = WORKSPACE_ROOT / "config" / "project_accounts.yaml"
_PROJECT_ACCOUNTS_CACHE: dict | None = None

def _project_accounts() -> dict:
    global _PROJECT_ACCOUNTS_CACHE
    if _PROJECT_ACCOUNTS_CACHE is None:
        import yaml
        try:
            _PROJECT_ACCOUNTS_CACHE = yaml.safe_load(_PROJECT_ACCOUNTS_PATH.read_text(encoding="utf-8")) or {}
        except FileNotFoundError:
            logger.error("config/project_accounts.yaml não encontrado — contas de anúncio ficarão vazias")
            _PROJECT_ACCOUNTS_CACHE = {}
    return _PROJECT_ACCOUNTS_CACHE

# ── Contas de anúncio (wizard) ──────────────────────────────────────────────────

def get_ad_accounts_for_wizard(force: bool = False) -> tuple[list[dict], list[dict]]:
    """Contas de anúncio Meta/Google disponíveis pro token configurado no .env.
    Cai pra lista estática (KNOWN_*) se a API externa falhar ou não tiver
    credencial configurada, pra não deixar o wizard sem nenhuma opção."""
    meta = get_meta_accounts(force=force) or KNOWN_META_ACCOUNTS
    google = get_google_accounts(force=force) or KNOWN_GOOGLE_ACCOUNTS
    return meta, google


# ── Defaults de lançamento ─────────────────────────────────────────────────────

def _compute_launch_defaults(launch_code: str) -> dict:
    cal = parse_calendar(WORKSPACE_ROOT)
    bounds = cal.get(launch_code.upper(), {})
    stages = bounds.get("stages", {})

    def _stage_dates(key):
        if key in stages:
            return str(stages[key]["start"]), str(stages[key]["end"])
        return None, None

    if "captacao" in stages:
        captacao_start, captacao_end = _stage_dates("captacao")
    elif bounds.get("start"):
        captacao_start = str(bounds["start"])
        captacao_end   = str(bounds["end"]) if bounds.get("end") else None
    else:
        captacao_start = captacao_end = None

    carrinho_start, carrinho_end = _stage_dates("carrinho")
    pre_quali_start, pre_quali_end = _stage_dates("pre_quali")
    evento_start, evento_end = _stage_dates("evento") if "evento" in stages else _stage_dates("aulas")

    launches = get_launches()
    launch = get_launch(launches, launch_code)
    project = launch.project if launch else None

    accounts = _project_accounts().get(project, {})
    meta_ids    = accounts.get("meta_ad_account_ids", [])
    google_ids  = accounts.get("google_ad_account_ids", [])
    hotmart_ids = accounts.get("hotmart_produto_ids", [])
    tmb_ids     = accounts.get("tmb_produto_ids", [])

    db_data = autodetect_launch_data(launch_code)

    return {
        "captacao_start_date":        captacao_start,
        "captacao_end_date":          captacao_end,
        "carrinho_start_date":        carrinho_start,
        "carrinho_end_date":          carrinho_end,
        "pre_quali_start_date":       pre_quali_start,
        "pre_quali_end_date":         pre_quali_end,
        "evento_start_date":          evento_start,
        "evento_end_date":            evento_end,
        "meta_ad_account_ids":        meta_ids,
        "google_ad_account_ids":      google_ids,
        "filtro_lancamento":          launch_code,
        "filtro_captacao":            "captação",
        "filtro_pre_quali":           db_data.get("filtro_pre_quali", "pré-qualificação"),
        "filtro_quente":              "quente",
        "filtro_quente_scope":        "campanhas",
        "filtro_frio":                "frio",
        "filtro_frio_scope":          "campanhas",
        "hotmart_produto_ids":        hotmart_ids,
        "tmb_produto_ids":            tmb_ids,
        "outras_temperaturas":        [],
        "meta_leads":                 db_data.get("meta_leads"),
        "meta_investimento_captacao": db_data.get("meta_investimento_captacao"),
        "drive_folder_url":           None,
    }

# ── Health check cache ─────────────────────────────────────────────────────────
_HEALTH_CACHE: dict = {}
_HEALTH_CACHE_AT: float = 0.0
_HEALTH_CACHE_TTL: int = 30

# ── ETL Status cache ───────────────────────────────────────────────────────────
_ETL_STATUS_CACHE: dict = {}
_ETL_STATUS_CACHE_AT: float = 0.0
_ETL_STATUS_CACHE_TTL: int = 300          # 5 minutos
ETL_STALE_HOURS: float = float(os.environ.get("ETL_STALE_HOURS", "25"))


def _problemas_vigia_etl() -> list[dict]:
    try:
        from frontend.services.vigia_etl import ESTADO  # noqa: PLC0415
        return list(ESTADO.get("problemas") or [])
    except Exception:
        return []

def get_etl_status() -> dict:
    global _ETL_STATUS_CACHE, _ETL_STATUS_CACHE_AT
    now = _time_module.time()
    if _ETL_STATUS_CACHE and (now - _ETL_STATUS_CACHE_AT) < _ETL_STATUS_CACHE_TTL:
        return _ETL_STATUS_CACHE
    try:
        _ETL_STATUS_CACHE = _db_get_etl_status()
        _ETL_STATUS_CACHE_AT = now
    except Exception:
        logger.debug("Falha ao buscar ETL status")
    return _ETL_STATUS_CACHE

# ── Drive thumb cache ──────────────────────────────────────────────────────────
_thumb_url_cache: dict[str, tuple[float, str]] = {}
_THUMB_URL_TTL = 600
