"""Vigia do ETL — a regra de "parado" e a cadência das mensagens.

O vigia mora no site porque o ETL parado não consegue avisar que parou. Desde
07/10/26 isso pesa mais: o histórico de UTM por lançamento só registra o que o
ETL vê, então ETL parado = cadastros sem histórico, em silêncio. Estes testes
não tocam banco nem o Google Chat.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

import frontend.services.vigia_etl as v

AGORA = datetime(2026, 10, 7, 19, 0, tzinfo=timezone.utc)


def _frescas(ref=AGORA, **atraso_h):
    """Todas as fontes com carga há 10 min de `ref`, salvo o atraso pedido."""
    base = {f: ref - timedelta(minutes=10) for f in v.LIMITES_H}
    for fonte, horas in atraso_h.items():
        base[fonte] = None if horas is None else ref - timedelta(hours=horas)
    return base


def test_tudo_em_dia_nao_acusa():
    assert v.avaliar(_frescas(), AGORA - timedelta(minutes=10), AGORA) == []


def test_fonte_alem_do_limite_acusa_etl_parado():
    problemas = v.avaliar(_frescas(active_campaign=4), AGORA - timedelta(hours=4), AGORA)
    assert [p["fonte"] for p in problemas] == ["active_campaign"]
    assert "Active Campaign sem carga desde" in problemas[0]["texto"]


def test_dentro_do_limite_nao_acusa():
    """Meta carrega a cada 30 min; 1h30 de atraso ainda está dentro dos 2h."""
    assert v.avaliar(_frescas(meta_ads=1.5), AGORA, AGORA) == []


def test_fonte_que_nunca_carregou_acusa():
    problemas = v.avaliar(_frescas(google_ads=None), AGORA, AGORA)
    assert problemas[0]["texto"] == "Google Ads sem carga desde nunca"


def test_ac_carrega_mas_historico_nao_grava():
    """O estado real de 07/10/26 às 16:24: site novo, ETL com código antigo."""
    problemas = v.avaliar(_frescas(), AGORA - timedelta(hours=5), AGORA)
    assert [p["tipo"] for p in problemas] == ["historico_parado"]
    assert "histórico de UTM não é gravado" in problemas[0]["texto"]


def test_tabela_do_historico_ausente_nao_acusa_historico():
    assert v.avaliar(_frescas(), None, AGORA) == []


def test_ac_parado_nao_duplica_com_historico_parado():
    """Com o AC parado, o histórico parado é consequência: um aviso só."""
    problemas = v.avaliar(_frescas(active_campaign=5), AGORA - timedelta(hours=5), AGORA)
    assert [p["tipo"] for p in problemas] == ["etl_parado"]


@pytest.fixture
def vigia(monkeypatch):
    """checar_e_avisar com banco e Google Chat trocados por memória."""
    enviadas: list[str] = []
    estado = {"ultimas": _frescas(), "historico": AGORA - timedelta(minutes=10)}
    monkeypatch.setattr(v, "_ler_estado_banco", lambda: (estado["ultimas"], estado["historico"], estado.get("sem_historico")))
    monkeypatch.setattr(v, "_enviar_alerta", lambda msg: enviadas.append(msg) or True)
    monkeypatch.setattr(v, "ESTADO", {"problemas": [], "checado_em": None, "desde": None, "avisado_em": None})
    return estado, enviadas


def test_mensagem_ao_parar_lembrete_e_normalizacao(vigia):
    estado, enviadas = vigia

    v.checar_e_avisar(AGORA)
    assert enviadas == []                                   # tudo em dia: silêncio

    estado["ultimas"] = _frescas(active_campaign=4)
    estado["historico"] = AGORA - timedelta(hours=4)
    v.checar_e_avisar(AGORA)
    assert len(enviadas) == 1 and "ETL parado" in enviadas[0]

    v.checar_e_avisar(AGORA + timedelta(hours=1))
    assert len(enviadas) == 1                               # sem spam a cada 15 min

    v.checar_e_avisar(AGORA + timedelta(hours=v.LEMBRETE_H))
    assert len(enviadas) == 2 and "Lembrete" in enviadas[1]

    depois = AGORA + timedelta(hours=v.LEMBRETE_H, minutes=15)
    estado["ultimas"] = _frescas(depois)
    estado["historico"] = depois - timedelta(minutes=10)
    v.checar_e_avisar(depois)
    assert len(enviadas) == 3 and "normalizado" in enviadas[2]
    assert v.ESTADO["problemas"] == []


def test_estado_alimenta_a_faixa_da_tela(vigia):
    estado, _ = vigia
    estado["ultimas"] = _frescas(google_ads=3)
    v.checar_e_avisar(AGORA)
    assert [p["fonte"] for p in v.ESTADO["problemas"]] == ["google_ads"]


# ── Debriefing desatualizado (snapshot velho de lançamento ativo) ───────────
def test_snapshot_velho_gera_aviso_com_o_motivo():
    velho = AGORA - timedelta(hours=v.SNAPSHOT_LIMITE_H + 1)
    falhas = {"BV-26": {"quando": AGORA - timedelta(minutes=20), "blocos": ["Leads", "Vendas por dia"], "erro": None}}
    problemas = v.avaliar(_frescas(), AGORA - timedelta(minutes=10), AGORA,
                          snapshots={"BV-26": velho, "PI-NOV-26": AGORA - timedelta(minutes=30)}, falhas=falhas)
    assert [p["tipo"] for p in problemas] == ["snapshot_velho"]          # só o velho; o de 30 min está em dia
    assert "BV-26" in problemas[0]["texto"] and "Leads, Vendas por dia" in problemas[0]["texto"]


def test_snapshot_velho_sem_falha_registrada_e_snapshot_inexistente():
    velho = AGORA - timedelta(hours=5)
    p = v.avaliar(_frescas(), AGORA - timedelta(minutes=10), AGORA, snapshots={"BV-26": velho}, falhas={})
    assert "não registrou falha" in p[0]["texto"]
    erro = {"BV-26": {"quando": AGORA, "blocos": [], "erro": "TimeoutError: statement timeout"}}
    p = v.avaliar(_frescas(), AGORA - timedelta(minutes=10), AGORA, snapshots={"BV-26": velho}, falhas=erro)
    assert "TimeoutError" in p[0]["texto"]
    assert v.avaliar(_frescas(), AGORA - timedelta(minutes=10), AGORA, snapshots={"BV-26": None}) == []   # sem snapshot: página ao vivo


def test_mensagem_de_snapshot_nao_diz_que_o_etl_parou():
    msg = v._mensagem_problema([{"tipo": "snapshot_velho", "fonte": "BV-26", "texto": "o debriefing de BV-26 ..."}], lembrete=False)
    assert "Debriefing desatualizado" in msg and "ETL parado" not in msg and "ao_vivo=1" in msg
    msg = v._mensagem_problema([{"tipo": "etl_parado", "fonte": "meta_ads", "texto": "x"}], lembrete=False)
    assert "ETL parado" in msg and "ao_vivo" not in msg


def test_aviso_traz_o_texto_do_erro_do_bloco():
    falhas = {"BV-26": {"quando": AGORA, "blocos": ["caminho_comprador", "leads"], "erro": None,
                        "detalhes": {"caminho_comprador": "KeyError: 'phone_por_email'"}}}
    p = v.avaliar(_frescas(), AGORA - timedelta(minutes=10), AGORA, snapshots={"BV-26": AGORA - timedelta(hours=5)}, falhas=falhas)
    assert "caminho_comprador [KeyError: 'phone_por_email']" in p[0]["texto"] and ", leads (" in p[0]["texto"]


def test_lista_de_falhas_guarda_o_erro_ativo():
    from frontend.services.debriefing_build import _Falhas

    f = _Falhas()
    try:
        raise ValueError("boom")
    except Exception:
        f.append("bloco_x")
    f.append("sem_excecao")          # fora de um except: só o nome
    assert list(f) == ["bloco_x", "sem_excecao"] and f.detalhes == {"bloco_x": "ValueError: boom"}


def test_aviso_imediato_de_falha_do_aquecimento_traz_o_erro_e_nao_repete_em_2h(monkeypatch):
    enviadas = []
    monkeypatch.setattr(v, "_enviar_alerta", lambda msg: enviadas.append(msg) or True)
    monkeypatch.setattr(v, "_ULTIMO_AVISO_FALHA", {})
    det = {"caminho_comprador": "KeyError: 'phone_por_email'"}
    assert v.avisar_falha_aquecimento("BV-26", ["caminho_comprador", "leads"], det, AGORA) is True
    assert "BV-26" in enviadas[0] and "caminho_comprador — KeyError: 'phone_por_email'" in enviadas[0] and "• leads" in enviadas[0]
    assert v.avisar_falha_aquecimento("BV-26", ["leads"], None, AGORA + timedelta(minutes=30)) is False   # não repete
    assert v.avisar_falha_aquecimento("PI-NOV-26", ["x"], None, AGORA + timedelta(minutes=30)) is True    # outro lançamento
    assert v.avisar_falha_aquecimento("BV-26", ["leads"], None, AGORA + timedelta(hours=v.AVISO_FALHA_INTERVALO_H + 0.1)) is True


def test_historico_parado_sem_cadastro_novo_nao_e_problema():
    """Madrugada / captação encerrada: o AC carrega, mas o trigger não tem o que gravar (0 cadastros sem histórico)."""
    assert v.avaliar(_frescas(), AGORA - timedelta(hours=7), AGORA, leads_sem_historico=0) == []


def test_historico_parado_com_cadastro_novo_sem_historico_avisa():
    problemas = v.avaliar(_frescas(), AGORA - timedelta(hours=7), AGORA, leads_sem_historico=12)
    assert [p["tipo"] for p in problemas] == ["historico_parado"]
    assert "12 cadastro(s) novo(s) sem histórico" in problemas[0]["texto"]


def test_historico_parado_nao_medido_mantem_regra_antiga():
    problemas = v.avaliar(_frescas(), AGORA - timedelta(hours=7), AGORA, leads_sem_historico=None)
    assert [p["tipo"] for p in problemas] == ["historico_parado"]


def test_destino_prefere_google_chat_e_corta_mensagem_grande(monkeypatch):
    """Com GCHAT_WEBHOOK_URL, vai para o Chat (e não para o Slack) e nunca passa do teto de 32.000 bytes."""
    import requests

    chamadas = []

    class Resp:
        ok, status_code, text = True, 200, "{}"

    monkeypatch.setattr(requests, "post", lambda url, **kw: chamadas.append((url, kw)) or Resp())
    monkeypatch.setenv("GCHAT_WEBHOOK_URL", "https://chat.googleapis.com/v1/spaces/X/messages?key=k")
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb")
    monkeypatch.setenv("SLACK_BUDGET_CHANNEL", "#c")
    assert v._enviar_alerta("✅ " + "á" * 40_000) is True
    assert len(chamadas) == 1 and chamadas[0][0].startswith("https://chat.googleapis.com/")
    assert len(chamadas[0][1]["json"]["text"].encode("utf-8")) <= 32_000


def test_sem_chat_cai_no_slack(monkeypatch):
    import requests

    chamadas = []

    class Resp:
        ok, text = True, '{"ok": true}'

        def json(self):
            return {"ok": True}

    monkeypatch.setattr(requests, "post", lambda url, **kw: chamadas.append(url) or Resp())
    monkeypatch.delenv("GCHAT_WEBHOOK_URL", raising=False)
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb")
    monkeypatch.setenv("SLACK_BUDGET_CHANNEL", "#c")
    assert v._enviar_alerta("oi") is True
    assert chamadas == ["https://slack.com/api/chat.postMessage"]
