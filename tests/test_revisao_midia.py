"""Regressões locais das três plataformas. Sem credenciais ou rede."""
from unittest.mock import Mock

import pytest

from scripts.ads import estrutura, manutencao, publicacao as pub
from scripts.ads.google import Google
from tests.test_protecao_ads import piloto, individual


@pytest.mark.parametrize("status", ["IN_PROCESS", "PENDING_REVIEW"])
def test_piloto_com_revisao(capsys, status):
    p, api, docs = piloto(capsys)
    docs["33"]["effective_status"] = status
    ids = ["11", "22", "33"]
    with pytest.raises(ValueError):
        pub.executar(api, dict(p, aguardar_todos=True), ids)
    pub.executar(api, p, ids)
    chave = capsys.readouterr().out.split()[-1]
    api._enviar.assert_not_called()
    pub.executar(api, p, ids, chave)
    assert [c.args[0] for c in api._enviar.call_args_list] == ids[::-1]


def test_exclusao_preservada():
    conjunto = dict(name="00", id="1", status="PAUSED",
                    targeting=dict(excluded_custom_audiences=[{"id": "10"}, {"id": "11"}]))
    api = Mock()
    api.adsets.return_value = [conjunto]
    base = estrutura.separar_preservados([conjunto], {})
    conjunto["targeting"]["excluded_custom_audiences"].reverse()
    assert estrutura.do_plano(api, "99", {}, base) == []
    conjunto["targeting"]["excluded_custom_audiences"].pop()
    with pytest.raises(ValueError, match="preservados mudaram"):
        estrutura.do_plano(api, "99", {}, base)


@pytest.mark.parametrize("objetivo", ["OUTCOME_LEADS", "OUTCOME_TRAFFIC", "OUTCOME_ENGAGEMENT"])
def test_individual_outros_formatos(capsys, objetivo):
    api, d, p = individual()
    expert = pub.P.META_EXPERTS["mateus"]
    p.update(usa_comentarios=False, cta_validado=True, revisao_criativo="teste",
             historico_revisao="sem_reprovacao", fonte_revisao="teste")
    d["11"]["objective"] = objetivo
    d["9"] = dict(d["33"]["creative"], account_id=p["conta"][4:])
    if objetivo == "OUTCOME_LEADS":
        d["22"].update(optimization_goal="OFFSITE_CONVERSIONS",
                       promoted_object=dict(pixel_id=expert["pixel_id"], custom_event_type="LEAD"))
    elif objetivo == "OUTCOME_TRAFFIC":
        d["22"]["optimization_goal"] = "LINK_CLICKS"
    else:
        d["22"].update(optimization_goal="THRUPLAY", destination_type="ON_VIDEO",
                       promoted_object=dict(page_id=expert["page_id"]))
        spec = d["9"]["object_story_spec"]
        spec["video_data"] = dict(video_id="55", call_to_action=spec.pop("link_data")["call_to_action"])
    manutencao.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    api._enviar.assert_not_called()
    manutencao.executar(api, p, chave)
    api._enviar.assert_called_once_with("33", status="ACTIVE")


def test_google_parcial():
    api = Mock()
    row = {"adGroupAd": {"resourceName": "a", "ad": {"id": "1"}}}
    api.buscar.return_value = [row]
    with pytest.raises(ValueError):
        Google.status_anuncios_video(api, "1", "2", "PAUSED", ["1", "3"])
    api.mutar_anuncios_video.assert_not_called()
    api.buscar.side_effect = [[row], []]
    with pytest.raises(RuntimeError):
        Google.status_anuncios_video(api, "1", "2", "PAUSED", ["1"])
    api.mutar_anuncios_video.assert_called_once()


def test_google_validacao_sem_releitura():
    api = Mock()
    api.buscar.return_value = [{"adGroupAd": {"resourceName": "a", "ad": {"id": "1"}}}]
    assert Google.status_anuncios_video(api, "1", "2", "ENABLED", ["1"], validar=True) == 1
    assert api.mutar_anuncios_video.call_args.kwargs["validar"] is True
    api.buscar.assert_called_once()


def test_tiktok_erro_http_200(monkeypatch):
    from etl import etl_tiktok_ads as t
    get = Mock()
    get.return_value.json.return_value = {"code": 100, "message": "falha simulada"}
    monkeypatch.setattr(t, "http_get", get)
    monkeypatch.setattr(t, "_token", lambda: "teste")
    with pytest.raises(t.TikTokApiError):
        t.api_get("/relatorio", ids=["1"])
    assert get.call_args.kwargs["headers"]["Access-Token"] == "teste"
    assert "teste" not in str(get.call_args.kwargs["params"])


def test_tiktok_janelas_e_entrega():
    from etl import etl_tiktok_ads as t
    assert t.janelas("2026-12-01", "2026-12-31") == [
        ("2026-12-01", "2026-12-30"), ("2026-12-31", "2026-12-31")]
    df = t.pd.DataFrame({"impressions": [0, 1, 0], "spend": [0, 0, 1]})
    assert t.sem_entrega(df).index.tolist() == [1, 2]


@pytest.mark.parametrize("erro", ["pixel", "reprovado", "troca", "sem_aceite", "aguardar", "evento"])
def test_individual_captacao_interrompe(capsys, erro):
    api, d, p = individual()
    p.update(usa_comentarios=False, cta_validado=True, revisao_criativo="teste",
             historico_revisao="sem_reprovacao", fonte_revisao="teste")
    d["11"]["objective"] = "OUTCOME_LEADS"
    d["9"] = dict(d["33"]["creative"], account_id=p["conta"][4:])
    promovido = dict(pixel_id=pub.P.META_EXPERTS["mateus"]["pixel_id"], custom_event_type="LEAD")
    d["22"].update(optimization_goal="OFFSITE_CONVERSIONS", promoted_object=promovido)
    manutencao.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    if erro == "pixel":
        promovido["pixel_id"] = "1"
    elif erro == "evento":
        promovido["custom_event_type"] = "PURCHASE"
    elif erro == "reprovado":
        d["33"]["effective_status"] = "DISAPPROVED"
    elif erro == "troca":
        d["33"]["creative"]["id"] = "88"
    elif erro == "sem_aceite":
        p["autorizacao"] = ""
    else:
        p["aguardar_todos"] = True
    with pytest.raises(ValueError):
        manutencao.executar(api, p, chave)
    api._enviar.assert_not_called()
