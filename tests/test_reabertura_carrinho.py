"""Reabertura de carrinho (launch_config.carrinho_periodos) e vendas da conta Brabo Editora no lançamento."""
from datetime import datetime
from types import SimpleNamespace

from etl.monitor_frescor_hotmart import avaliar, limite_horas
from frontend.db_readers._vendas_comum import editora_padroes
from frontend.db_readers.launches import carrinho_aberto_em, periodos_carrinho
from frontend.services.calendario import build_calendario_ctx

CFG = {
    "carrinho_start_date": "2026-10-14", "abertura_oficial_carrinho": "2026-10-15", "carrinho_end_date": "2026-12-06",
    "captacao_start_date": "2026-10-05", "captacao_end_date": "2026-10-14",
    "carrinho_periodos": [{"abertura": "2026-11-27", "fechamento": "2026-12-06", "fecha_anterior": "2026-10-30",
                           "rotulo": "Reabertura"}],
}


def test_sem_reabertura_e_um_periodo_so():
    p = periodos_carrinho({"carrinho_start_date": "2026-10-14", "carrinho_end_date": "2026-10-30"})
    assert len(p) == 1 and p[0]["fechamento"] == "2026-10-30" and p[0]["abertura"] == "2026-10-14"


def test_reabertura_vira_segundo_periodo_e_o_primeiro_fecha_em_fecha_anterior():
    p = periodos_carrinho(CFG)
    assert [(x["abertura"], x["fechamento"]) for x in p] == [("2026-10-15", "2026-10-30"), ("2026-11-27", "2026-12-06")]
    assert p[1]["rotulo"] == "Reabertura"


def test_sem_fecha_anterior_o_primeiro_periodo_fecha_na_vespera_da_reabertura():
    cfg = dict(CFG, carrinho_periodos=[{"abertura": "2026-11-27", "fechamento": "2026-12-06"}])
    assert periodos_carrinho(cfg)[0]["fechamento"] == "2026-11-26"


def test_intervalo_entre_fechamento_e_reabertura_esta_fechado():
    assert carrinho_aberto_em(CFG, "2026-10-20")
    assert not carrinho_aberto_em(CFG, "2026-11-10")
    assert carrinho_aberto_em(CFG, "2026-11-28")
    assert not carrinho_aberto_em(CFG, "2026-12-07")


def test_periodo_sem_data_de_fechamento_e_ignorado():
    cfg = dict(CFG, carrinho_periodos=[{"abertura": "2026-11-27"}])
    assert len(periodos_carrinho(cfg)) == 1


def test_calendario_mostra_o_carrinho_e_a_reabertura_separados():
    launch = SimpleNamespace(code="BV-26", product="", has_meta=True, has_vendas=True)
    row = build_calendario_ctx([launch], lambda c: CFG)["rows"][0]
    car = [s for s in row["stages"] if s["css"] == "car"]
    assert [(s["label"], str(s["end"])) for s in car] == [("Carrinho aberto", "2026-10-30"), ("Reabertura", "2026-12-06")]
    assert row["by_css"]["car"]["label"] == "Carrinho aberto"


def test_padroes_da_editora_envolvem_com_porcento_e_ignoram_vazio():
    assert editora_padroes({"hotmart_editora_nomes": ["black vital", " ", "%mentoria%"]}) == ["%black vital%", "%mentoria%"]
    assert editora_padroes({}) == [] and editora_padroes(None) == []


def test_frescor_limite_menor_com_carrinho_aberto():
    agora = datetime(2026, 11, 30, 12, 0)
    assert limite_horas(True) < limite_horas(False)
    assert avaliar(datetime(2026, 11, 30, 8, 0), agora, True)["atrasada"]       # 4 h parado com carrinho aberto
    assert not avaliar(datetime(2026, 11, 30, 8, 0), agora, False)["atrasada"]  # mesmo atraso, carrinho fechado
    assert avaliar(None, agora, False)["atrasada"]                               # nenhuma venda


def test_fator_tmb_por_mes_novembro_26_usa_o_do_financeiro():
    from src.constants import TMB_FATOR_LIQUIDO, tmb_fator_liquido
    assert tmb_fator_liquido(2026, 11) == 0.992010
    assert tmb_fator_liquido(2026, 10) == TMB_FATOR_LIQUIDO and tmb_fator_liquido(2025, 11) == TMB_FATOR_LIQUIDO
