"""Conferência da conta Hotmart "Brabo Editora": vendas que não pertencem a nenhum lançamento nem ao perpétuo.

Somente leitura. A conta Editora (`hotmart_editora_clean_oficial`) vende o perpétuo (IDs fixos em
`HOTMART_EDITORA_IDS_PERPETUO_POR_VERTICAL`) e, em reaberturas como a da BV-26, produtos de lançamento achados pelo
NOME (`launch_config.hotmart_editora_nomes`). Uma venda que não casa com nenhum dos dois cai em "Outros" no total da
empresa e fica de fora de todo lançamento — este relatório lista esses produtos para decidir a que lançamento pertencem.

    python scripts/conferir_editora.py --desde 2026-11-01 [--ate 2026-11-30]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import text  # noqa: E402

from frontend.db import _get_users_engine  # noqa: E402
from frontend.db_readers.perpetuo import _VALOR_LIQUIDO_SQL  # noqa: E402
from frontend.db_readers._vendas_comum import (  # noqa: E402
    _HOTMART_STATUS_APROVADO,
    HOTMART_EDITORA_IDS_PERPETUO_POR_VERTICAL,
    PRODUTOR_EDITORA,
    _hm_data_sql,
    editora_padroes,
)


def _padroes_de_lancamentos(conn) -> dict[str, list[str]]:
    out = {}
    for codigo, nomes in conn.execute(text("SELECT lancamento_codigo, hotmart_editora_nomes FROM launch_config")):
        if isinstance(nomes, str):
            nomes = json.loads(nomes) if nomes else []
        pads = editora_padroes({"hotmart_editora_nomes": nomes})
        if pads:
            out[codigo] = pads
    return out


def conferir(desde: date, ate: date) -> list[dict]:
    perpetuo = sorted({i for ids in HOTMART_EDITORA_IDS_PERPETUO_POR_VERTICAL.values() for i in ids})
    with _get_users_engine().connect() as conn:
        pads = _padroes_de_lancamentos(conn)
        todos = sorted({p for ps in pads.values() for p in ps})
        sql = (
            "SELECT codigo_do_produto, produto, count(*) AS vendas, sum(" + _VALOR_LIQUIDO_SQL + ") AS liquido, "
            "min(" + _hm_data_sql("data_da_transacao") + ") AS primeira, max(" + _hm_data_sql("data_da_transacao") + ") AS ultima "
            "FROM hotmart_editora_clean_oficial WHERE produtor_a = :produtor AND status_da_transacao = ANY(:ok) "
            "AND " + _hm_data_sql("data_da_transacao") + " BETWEEN :desde AND :ate "
            "AND NOT (codigo_do_produto = ANY(:perp)) AND NOT (produto ILIKE ANY(:pads)) "
            "GROUP BY 1, 2 ORDER BY 3 DESC"
        )
        rows = conn.execute(text(sql), {"produtor": PRODUTOR_EDITORA, "ok": list(_HOTMART_STATUS_APROVADO),
                                        "desde": desde, "ate": ate, "perp": perpetuo,
                                        "pads": todos or ["\x00nenhum"]}).mappings().all()
    return [dict(r) for r in rows]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--desde", required=True)
    ap.add_argument("--ate", default=date.today().isoformat())
    a = ap.parse_args()
    linhas = conferir(date.fromisoformat(a.desde), date.fromisoformat(a.ate))
    if not linhas:
        print("Nenhuma venda da Editora fora de lançamento e do perpétuo no período.")
        return
    print(f"Vendas da Editora sem lançamento nem perpétuo, {a.desde} a {a.ate}:")
    for r in linhas:
        liq = float(r["liquido"] or 0)
        print(f"  {r['codigo_do_produto']:>9}  {r['vendas']:>4} vendas  R$ {liq:>12,.2f}  {r['primeira']} a {r['ultima']}  {r['produto']}")


if __name__ == "__main__":
    main()
