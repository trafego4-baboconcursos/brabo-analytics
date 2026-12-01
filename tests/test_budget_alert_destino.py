"""Destino do alerta de orçamento: Google Chat com Slack de reserva.

A comunicação interna da Brabo virou pro Google Chat em 01/12/2026. O que estes
testes seguram:

- enquanto GCHAT_WEBHOOK_URL estiver vazio, nada muda — continua indo pro Slack;
- com ele preenchido, o Slack não é mais chamado;
- relatório grande é partido antes de ir, senão o Chat recusa tudo acima de
  32.000 bytes e o relatório do dia se perde inteiro.
"""
import importlib.util
import os
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "etl"))
_spec = importlib.util.spec_from_file_location("budget_alert", RAIZ / "etl" / "budget_alert.py")
ba = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ba)

WEBHOOK = "https://chat.googleapis.com/v1/spaces/AAAA/messages?key=k&token=t"


@pytest.fixture(autouse=True)
def _ambiente_limpo(monkeypatch):
    for nome in ("GCHAT_WEBHOOK_URL", "SLACK_BOT_TOKEN", "SLACK_BUDGET_CHANNEL"):
        monkeypatch.delenv(nome, raising=False)


def test_sem_webhook_do_chat_continua_no_slack(monkeypatch):
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb-teste")
    monkeypatch.setenv("SLACK_BUDGET_CHANNEL", "C123")
    chamadas = []
    monkeypatch.setattr(ba, "_enviar_google_chat", lambda *a: chamadas.append("chat") or True)

    class _Resp:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            chamadas.append("slack")
            return {"ok": True}

    monkeypatch.setitem(sys.modules, "requests", type("M", (), {"post": staticmethod(lambda *a, **k: _Resp())}))
    assert ba.enviar_alerta("*Relatório*") is True
    assert chamadas == ["slack"]


def test_com_webhook_do_chat_o_slack_nao_e_chamado(monkeypatch):
    monkeypatch.setenv("GCHAT_WEBHOOK_URL", WEBHOOK)
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb-teste")
    monkeypatch.setenv("SLACK_BUDGET_CHANNEL", "C123")
    enviados = []
    monkeypatch.setattr(ba, "_enviar_google_chat", lambda url, msg: enviados.append((url, msg)) or True)
    assert ba.enviar_alerta("*Relatório*") is True
    assert enviados == [(WEBHOOK, "*Relatório*")]


def test_relatorio_grande_e_partido_em_mensagens_que_cabem():
    # uma linha de ~1 KB por etapa, o bastante pra estourar os 30.000 bytes
    mensagem = "\n".join(f"  *Etapa {i}* " + "x" * 1000 for i in range(60))
    partes = ba._partir_para_o_chat(mensagem)
    assert len(partes) > 1
    for parte in partes:
        assert len(parte.encode("utf-8")) <= ba._GCHAT_LIMITE_BYTES
    # nenhuma linha some e nenhuma é partida no meio
    assert "\n".join(partes).split("\n") == mensagem.split("\n")


def test_relatorio_pequeno_vai_em_uma_mensagem_so():
    assert ba._partir_para_o_chat("*Relatório*\numa linha") == ["*Relatório*\numa linha"]
