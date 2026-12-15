"""
frontend/db_readers/whatsapp_messages.py — Volume de mensagens WhatsApp Business
(banco analytics, tabela whatsapp_messages_daily), sincronizado com as datas do
lançamento.

Mostra volume de mensagens enviadas/entregues e o custo por dia, por número,
dentro da janela do lançamento (dim_lancamentos.data_inicio/data_fim).

O custo é **só a parte do Meta** (`pricing_analytics`, em USD — as WABAs são
faturadas direto pelo Meta, `currency: USD`). Não inclui a mensalidade da
UnniChat nem o SendFlow, que são faturas separadas em real e não entram no
dashboard. O texto antigo aqui dizia que não havia custo em R$ "porque as contas
são faturadas via Unichat como parceiro" — errado, corrigido em 21/09/26.

Além da janela de datas, filtra pelas contas do produto do lançamento (campo
`product` em config/whatsapp_accounts.yaml, mapeado a partir da lista "Números
Unnichat" em 2026-08-27) — sem esse filtro, contas de outros produtos que
mandaram mensagem no mesmo período apareciam junto, mesmo sem relação com o
lançamento. Contas com `bot_ia: true` (ex: Olívia) atendem os 3 produtos e
entram em qualquer lançamento; contas com `product: null` (institucionais,
ainda não confirmadas) ficam de fora.

`total_cost_brl` já vem com o IOF de compra internacional no cartão (3,5%,
confirmado com o usuário em 2026-09-01 — a cobrança cai direto na fatura do
cartão da Aprova Sim, não é remessa via Unichat) embutido — é o valor "real"
que soma no Investimento Total. `total_cost_brl_sem_iof` fica disponível à
parte só pra depuração/transparência.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from sqlalchemy import text

from logger import get_logger
from frontend.db import _get_engine
from frontend.models import Launch
from src.constants import prefixo_produto

logger = get_logger("db")

_ACCOUNTS_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "whatsapp_accounts.yaml"


def _allowed_waba_ids(prefix: str) -> set[str] | None:
    """WABA ids do produto do lançamento (+ bot_ia, que cobre os 3).
    Retorna None se o config não existir (nesse caso não filtra por conta).

    A Black (prefixo BV) é multiproduto: roda nos números dos três experts ao
    mesmo tempo, e nenhuma conta tem `product: BV`. Filtrar por produto ali
    devolvia conjunto vazio e zerava a página — 277 mil mensagens da janela do
    BV-26 ficavam invisíveis (achado em 07/10/26). Para ela valem todas as
    contas com produto identificado; `product: null` continua fora, porque são
    números institucionais ainda não confirmados com a equipe."""
    try:
        cfg = yaml.safe_load(_ACCOUNTS_CONFIG_PATH.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        return None
    multiproduto = prefix.strip().upper() == "BV"
    out = set()
    for acc in cfg.get("accounts", []):
        waba_id = acc.get("waba_id")
        if not waba_id:
            continue
        if acc.get("bot_ia") or acc.get("product") == prefix:
            out.add(waba_id)
        elif multiproduto and acc.get("product"):
            out.add(waba_id)
    return out


_CATEGORY_LABELS = {
    "SERVICE": "Serviço (janela grátis)",
    "UTILITY": "Utilidade",
    "MARKETING": "Marketing",
    "AUTHENTICATION": "Autenticação",
    "AUTHENTICATION_INTERNATIONAL": "Autenticação internacional",
    "REFERRAL_CONVERSION": "Conversão via anúncio",
    "UNKNOWN": "Não categorizado",
}


def _read_categorias(conn, start: date, end: date, allowed: set[str] | None) -> list[dict]:
    """Volume/custo agrupado por categoria de cobrança (SERVICE/UTILITY/
    MARKETING/...), somando todas as contas permitidas no período."""
    rows = conn.execute(
        text(
            "SELECT waba_id, category, SUM(volume) AS volume, "
            "SUM(cost_brl_iof) AS cost_brl, SUM(cost_usd) AS cost_usd "
            "FROM whatsapp_pricing_category_daily WHERE date BETWEEN :s AND :e "
            "GROUP BY waba_id, category"
        ),
        {"s": start, "e": end},
    ).fetchall()

    agg: dict[str, dict] = {}
    for r in rows:
        if allowed is not None and r.waba_id not in allowed:
            continue
        cat = agg.setdefault(r.category, {"category": r.category, "label": _CATEGORY_LABELS.get(r.category, r.category),
                                           "volume": 0, "cost_brl": 0.0, "cost_usd": 0.0})
        cat["volume"] += int(r.volume or 0)
        cat["cost_brl"] += float(r.cost_brl or 0)
        cat["cost_usd"] += float(r.cost_usd or 0)

    cats = sorted(agg.values(), key=lambda c: -c["cost_brl"])
    total_cost = sum(c["cost_brl"] for c in cats) or 1.0
    for c in cats:
        c["pct_cost"] = c["cost_brl"] / total_cost * 100
    return cats


def _read_uncached(launch_code: str, start: date, end: date) -> dict | None:
    if not start or not end:
        return None
    prefix = prefixo_produto(launch_code) if launch_code else ""  # PBC usa os números do BB
    allowed = _allowed_waba_ids(prefix)
    try:
        with _get_engine().connect() as conn:
            rows = conn.execute(
                text(
                    "SELECT date, waba_id, account_name, phone_number, sent, delivered, "
                    "cost_usd, cost_brl, cost_brl_iof "
                    "FROM whatsapp_messages_daily WHERE date BETWEEN :s AND :e "
                    "ORDER BY date"
                ),
                {"s": start, "e": end},
            ).fetchall()
            by_category = _read_categorias(conn, start, end, allowed)
    except Exception:
        logger.exception("read_whatsapp_messages: falha para %s", launch_code)
        return None

    if allowed is not None:
        rows = [r for r in rows if r.waba_id in allowed]

    if not rows:
        return {"accounts": [], "total_sent": 0, "total_delivered": 0, "by_category": by_category,
                "start": str(start), "end": str(end)}

    by_account: dict[str, dict] = {}
    for r in rows:
        key = r.waba_id
        acc = by_account.setdefault(key, {
            "waba_id": r.waba_id,
            "name": r.account_name or r.waba_id,
            "phone": r.phone_number,
            "series": [],
            "total_sent": 0,
            "total_delivered": 0,
            "total_cost_usd": 0.0,
            "total_cost_brl": 0.0,
            "total_cost_brl_sem_iof": 0.0,
        })
        cost_iof = float(r.cost_brl_iof) if r.cost_brl_iof is not None else None
        acc["series"].append({
            "date": str(r.date), "sent": r.sent or 0, "delivered": r.delivered or 0,
            "cost_brl": cost_iof,
        })
        acc["total_sent"] += r.sent or 0
        acc["total_delivered"] += r.delivered or 0
        acc["total_cost_usd"] += float(r.cost_usd or 0)
        acc["total_cost_brl"] += cost_iof or 0.0
        acc["total_cost_brl_sem_iof"] += float(r.cost_brl or 0)

    accounts = sorted(by_account.values(), key=lambda a: -a["total_sent"])
    total_sent = sum(a["total_sent"] for a in accounts)
    total_delivered = sum(a["total_delivered"] for a in accounts)
    total_cost_usd = sum(a["total_cost_usd"] for a in accounts)
    total_cost_brl = sum(a["total_cost_brl"] for a in accounts)
    total_cost_brl_sem_iof = sum(a["total_cost_brl_sem_iof"] for a in accounts)

    return {
        "accounts": accounts,
        "total_sent": total_sent,
        "total_delivered": total_delivered,
        "total_cost_usd": total_cost_usd,
        "total_cost_brl": total_cost_brl,
        "total_cost_brl_sem_iof": total_cost_brl_sem_iof,
        "by_category": by_category,
        "start": str(start),
        "end": str(end),
    }


def read_whatsapp_messages(launch: Launch | None) -> dict | None:
    if not launch or not launch.data_inicio:
        return None
    end = launch.data_fim or date.today()
    end = min(end, date.today())
    return _read_uncached(launch.code, launch.data_inicio, end)


# Ordem de precedência quando duas etapas correm no mesmo dia: a mais adiantada
# leva o dia. Decisão do usuário em 29/10/26 (PI-NOV-26): na sobreposição
# Pré-Qualificação × Captação (02–13/11) o custo conta como Captação — o banco só
# tem custo por dia × número × categoria, não por template/disparo.
_ETAPAS_WA = (
    ("Carrinho", "carrinho_start_date", "carrinho_end_date"),
    ("Aulas", "evento_start_date", "evento_end_date"),
    ("Captação", "captacao_start_date", "captacao_end_date"),
    ("Pré-Qualificação", "pre_quali_start_date", "pre_quali_end_date"),
)


def custo_por_etapa(wa: dict | None, cfg: dict | None) -> dict[str, float]:
    """Custo do WhatsApp (com IOF) de cada etapa, pelas datas do launch_config.
    Dia fora de toda etapa vai para "Outros"."""
    out = {nome: 0.0 for nome, _, _ in _ETAPAS_WA} | {"Outros": 0.0}
    if not wa:
        return out
    cfg = cfg or {}
    janelas = []
    for nome, k_ini, k_fim in _ETAPAS_WA:
        try:
            ini, fim = date.fromisoformat(str(cfg.get(k_ini))[:10]), date.fromisoformat(str(cfg.get(k_fim))[:10])
        except ValueError:
            continue
        janelas.append((nome, ini, fim))
    for acc in wa.get("accounts", []):
        for p in acc.get("series", []):
            dia = date.fromisoformat(p["date"])
            etapa = next((n for n, ini, fim in janelas if ini <= dia <= fim), "Outros")
            out[etapa] += p.get("cost_brl") or 0.0
    return out


def read_disparo_resumo(launch: Launch | None) -> dict | None:
    """Resumo do disparo via API do WhatsApp Business pra pauta do
    debriefing: volume de janela aberta (SERVICE, grátis) × Marketing ×
    Utilidade, custo total e taxa de entrega. A API não expõe leitura
    (visualização) em relatório agregado, só envio/entrega — taxa de
    entrega é o melhor proxy disponível de engajamento."""
    wm = read_whatsapp_messages(launch)
    if not wm or not wm.get("total_sent"):
        return None
    by_cat = {c["category"]: c for c in (wm.get("by_category") or [])}
    total_sent = int(wm.get("total_sent") or 0)
    total_delivered = int(wm.get("total_delivered") or 0)
    return {
        "janela_aberta": int((by_cat.get("SERVICE") or {}).get("volume") or 0),
        "marketing": int((by_cat.get("MARKETING") or {}).get("volume") or 0),
        "utilitario": int((by_cat.get("UTILITY") or {}).get("volume") or 0),
        "total_sent": total_sent,
        "total_delivered": total_delivered,
        "custo_total": float(wm.get("total_cost_brl") or 0),
        "taxa_entrega": (total_delivered / total_sent * 100) if total_sent > 0 else 0.0,
    }
