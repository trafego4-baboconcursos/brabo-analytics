"""Vigia de frescor da carga da Hotmart: tabelas `hotmart_clean_oficial` (Aprovasim) e `hotmart_editora_clean_oficial`.

As duas são alimentadas por fora deste repo (webhook do Mateus), então nada avisava quando a carga parava — a
principal ficou parada em 22/08 sem ninguém saber e, em 12–13/11/26, por horas. Aqui:

- `max(data_da_transacao)` de cada tabela e quantas vendas entraram nas últimas 24 h;
- com **carrinho aberto** (algum lançamento em `launch_config`), alerta se a última venda tem mais de
  `LIMITE_HORAS_CARRINHO` (3 h; 6 h para a Editora); fora dele, `LIMITE_HORAS_FORA` (25 h);
- a Editora é vigiada só quando algum lançamento ativo usa a conta (`hotmart_editora_nomes`), porque o perpétuo
  dela vende pouco e passa horas sem venda de forma normal.

Roda de 30 em 30 min dentro do scheduler (`rodar_frescor_hotmart`), alerta no máximo 1x a cada 3 h por tabela.
Uso manual (só lê e imprime): `python etl/monitor_frescor_hotmart.py`.
"""
from __future__ import annotations

import json as _json
import os
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import text  # noqa: E402

from etl.budget_alert import get_users_engine  # noqa: E402
from frontend.db_readers._vendas_comum import PRODUTOR_EDITORA  # noqa: E402

LIMITE_HORAS_CARRINHO = 3.0
LIMITE_HORAS_FORA = 25.0
LIMITE_HORAS_EDITORA_CARRINHO = 6.0   # a Editora vende pouco de madrugada: 3 h pararia sem defeito nenhum
TABELAS = {
    "Aprovasim": "hotmart_clean_oficial",
    "Brabo Editora": "hotmart_editora_clean_oficial",
}


def limite_horas(carrinho_aberto: bool, conta: str = "Aprovasim") -> float:
    if carrinho_aberto and conta == "Brabo Editora":
        return LIMITE_HORAS_EDITORA_CARRINHO
    return LIMITE_HORAS_CARRINHO if carrinho_aberto else LIMITE_HORAS_FORA


def avaliar(ultima_venda: datetime | None, agora: datetime, carrinho_aberto: bool, conta: str = "Aprovasim") -> dict:
    """Devolve {atrasada, horas} para a última venda de uma tabela. Sem nenhuma venda = atrasada."""
    if ultima_venda is None:
        return {"atrasada": True, "horas": None}
    horas = (agora - ultima_venda).total_seconds() / 3600
    return {"atrasada": horas > limite_horas(carrinho_aberto, conta), "horas": round(horas, 1)}


def _carrinho_aberto_e_editora(conn, hoje: date) -> tuple[bool, bool]:
    """(algum lançamento com carrinho aberto hoje, algum desses usa a conta Editora)."""
    rows = conn.execute(text(
        "SELECT carrinho_start_date, carrinho_end_date, abertura_oficial_carrinho, carrinho_periodos, "
        "hotmart_editora_nomes FROM launch_config WHERE carrinho_end_date >= :hoje"), {"hoje": hoje}).fetchall()
    aberto = usa_editora = False
    for ini, fim, abertura, periodos, nomes in rows:
        if isinstance(periodos, str):
            periodos = _json.loads(periodos) if periodos else []
        if isinstance(nomes, str):
            nomes = _json.loads(nomes) if nomes else []
        janelas = []
        if ini and fim:
            primeiro_fim = fim
            if periodos:
                fa = (periodos[0] or {}).get("fecha_anterior")
                primeiro_fim = date.fromisoformat(str(fa)[:10]) if fa else (
                    date.fromisoformat(str(periodos[0]["abertura"])[:10]) - timedelta(days=1))
            janelas.append((ini, primeiro_fim))
        for p in periodos or []:
            try:
                janelas.append((date.fromisoformat(str(p["abertura"])[:10]), date.fromisoformat(str(p["fechamento"])[:10])))
            except (KeyError, TypeError, ValueError):
                continue
        if any(a <= hoje <= b for a, b in janelas):
            aberto = True
            usa_editora = usa_editora or bool(nomes)
    return aberto, usa_editora


def checar(agora: datetime | None = None) -> list[dict]:
    """Uma linha por tabela vigiada: {conta, tabela, ultima_venda, vendas_24h, horas, atrasada, carrinho_aberto}."""
    # as datas da Hotmart são lidas em America/Sao_Paulo (sem fuso); o container roda em UTC
    agora = agora or datetime.now(ZoneInfo("America/Sao_Paulo")).replace(tzinfo=None)
    out: list[dict] = []
    with get_users_engine().connect() as conn:
        aberto, usa_editora = _carrinho_aberto_e_editora(conn, agora.date())
        for conta, tabela in TABELAS.items():
            if conta == "Brabo Editora" and not usa_editora:
                continue
            extra = f" AND produtor_a = '{PRODUTOR_EDITORA}'" if conta == "Brabo Editora" else ""
            from frontend.db_readers.sales import _hm_ts_sql  # noqa: PLC0415

            ts = "(" + _hm_ts_sql("data_da_transacao") + ")"
            sql = (f"SELECT max({ts}), count(*) FILTER (WHERE {ts} >= :desde) FROM {tabela} "
                   f"WHERE status_da_transacao = ANY(:ok){extra}")
            from frontend.db_readers._vendas_comum import _HOTMART_STATUS_APROVADO  # noqa: PLC0415

            ultima, n24 = conn.execute(text(sql), {"ok": list(_HOTMART_STATUS_APROVADO),
                                                    "desde": agora - timedelta(hours=24)}).fetchone()
            out.append({"conta": conta, "tabela": tabela, "ultima_venda": ultima, "vendas_24h": n24,
                        "carrinho_aberto": aberto, **avaliar(ultima, agora, aberto, conta)})
    return out


def main() -> None:
    for r in checar():
        marca = "ATRASADA" if r["atrasada"] else "ok"
        print(f"{r['conta']:14} última venda {r['ultima_venda']} ({r['horas']} h) · 24 h: {r['vendas_24h']} · "
              f"carrinho {'aberto' if r['carrinho_aberto'] else 'fechado'} · {marca}")


if __name__ == "__main__":
    main()
