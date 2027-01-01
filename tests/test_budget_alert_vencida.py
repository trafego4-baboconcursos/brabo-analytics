"""Etapa vencida não fica no relatório de orçamento só porque a campanha segue ligada na plataforma.

Em 01/01/27 o relatório ainda trazia PES-NOV-26 e PI-NOV-26: as campanhas passaram da data final e não
gastavam mais, mas continuavam ACTIVE/ENABLED, e a vigência era decidida só pelo status.
"""
import importlib.util
import sys
from datetime import date
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "etl"))
_spec = importlib.util.spec_from_file_location("budget_alert", RAIZ / "etl" / "budget_alert.py")
ba = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ba)

HOJE = date(2027, 1, 1)
ONTEM = "2026-12-31"


def _gasto(valor):
    return {"Replay": {"spend_meta": valor, "spend_google": 0.0, "campanhas_meta": {"c"} if valor else set(),
                       "campanhas_google": set()}}


@pytest.fixture
def cenario(monkeypatch):
    """Campanha ligada na plataforma; os gastos de hoje e de ontem variam por teste."""
    gasto = {"hoje": 0.0, "ontem": 0.0}
    monkeypatch.setattr(ba, "fetch_meta_status", lambda ids: {})
    for nome in ("fetch_insights", "fetch_report", "fetch_pmax_report"):
        monkeypatch.setattr(ba, nome, lambda *a, **k: [])
    monkeypatch.setattr(ba, "fetch_google_status", lambda ids: {})
    monkeypatch.setattr(ba, "_etapa_ativa", lambda *a: True)
    monkeypatch.setattr(ba, "_categorizar_gasto", lambda *a: _gasto(gasto["hoje"]))
    monkeypatch.setattr(ba, "_gasto_db_periodo",
                        lambda c, ini, fim: _gasto(gasto["ontem"] if ini == fim == ONTEM else 900.0))
    return gasto


def _cfg(fim_etapa, fim_carrinho):
    return {"meta_ad_account_ids": ["act_1"], "google_ad_account_ids": [], "carrinho_end_date": fim_carrinho,
            "etapas": [{"nome": "Replay", "total": 1000.0, "start_date": "2026-11-10", "end_date": fim_etapa,
                        "buckets": [], "curva_pct": [], "distribuicao": "uniforme"}]}


def test_lancamento_encerrado_some_sem_anuncio(cenario):
    estado = {"PES-NOV-26": {"Replay": "active"}}
    msg, erros = ba._processar_lancamento("PES-NOV-26", _cfg("2026-11-12", "2026-11-23"), HOJE, estado)
    assert (msg, erros) == (None, [])
    assert estado["PES-NOV-26"]["Replay"] == "paused"


@pytest.mark.parametrize("quando", ["hoje", "ontem"])
def test_gasto_fora_do_prazo_continua_aparecendo(cenario, quando):
    cenario[quando] = 50.0
    msg, _ = ba._processar_lancamento("PES-NOV-26", _cfg("2026-11-12", "2026-11-23"), HOJE, {})
    assert "Gasto acumulado" in msg


def test_etapa_vencida_de_lancamento_em_andamento_sai_com_fechamento_uma_vez(cenario):
    estado = {}
    cfg = _cfg("2026-12-28", "2027-01-25")
    msg, _ = ba._processar_lancamento("PI-JAN-27", cfg, HOJE, estado)
    assert "encerradas" in msg and "Gasto acumulado" not in msg
    assert ba._processar_lancamento("PI-JAN-27", cfg, HOJE, estado)[0] is None


@pytest.mark.parametrize("fim", ["2027-01-01", "2027-01-11", None])
def test_etapa_no_prazo_ou_sem_data_final_aparece_mesmo_sem_gasto(cenario, fim):
    msg, _ = ba._processar_lancamento("PI-JAN-27", _cfg(fim, "2027-01-25"), HOJE, {})
    assert "Gasto acumulado" in msg
