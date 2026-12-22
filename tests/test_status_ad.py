from datetime import datetime
import sys

from scripts.ads import status_ad as status


def test_ad_exato():
    assert status.codigo("AD009 - AD008") == "AD009"
    assert status.codigo("AD0090 - título") != "AD009"
    assert status.codigo("XAD009") == ""
    assert status.etapa_ok("[pré-qualificação][frio]", "pre-quali")
    assert not status.etapa_ok("[captação]", "pre-quali")


def test_encerrado_apesar_de_ativo():
    ativo = dict(status="ACTIVE", effective_status="ACTIVE")
    linha = ("AD009", "Meta", ativo, ativo, ativo, 13, None, "2026-12-22T09:00:00-0300", status.BR)
    assert status.situacao(linha, datetime(2026, 12, 22, 10, tzinfo=status.BR)) == "encerrado"


def test_consulta_parcial(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["ad", "PI-JAN-27", "AD008", "AD009", "--canal", "meta"])
    monkeypatch.setattr(status, "CONTAS_META", ["a", "a", "b"])
    chamadas = []

    def ler(conta, lanc, etapa, ads):
        chamadas.append(conta)
        assert ads == ["AD008", "AD009"]
        if conta == "a":
            raise ValueError("privado")
        return []

    monkeypatch.setattr(status, "meta", ler)
    assert status.main() == 2
    texto = capsys.readouterr().out
    assert sorted(chamadas) == ["a", "b"]
    assert "privado" not in texto and "não localizado" not in texto
    assert texto.count("inconclusivo") == 2


def test_meta_zero_a_esquerda(monkeypatch):
    class Api:
        def campanhas(self, *args, **kw):
            return [{"id": "1", "name": "[pré-qualificação][PI-JAN-27]"}]

        def listar(self, caminho, fields, filtering, limit):
            assert not any(f["field"] == "name" for f in filtering)
            return [dict(name=n, campaign={"id": "1"}, adset={}) for n in ("AD08", "AD8", "AD0080")]

    monkeypatch.setattr(status, "Meta", Api)
    linhas = status.meta("conta", "PI-JAN-27", "pre-quali", ["AD008"])
    assert [l[0] for l in linhas] == ["AD008", "AD008"]
