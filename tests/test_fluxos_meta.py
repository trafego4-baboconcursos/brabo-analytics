"""Regressões operacionais, sem credenciais e sem rede."""
from copy import deepcopy
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from scripts.ads import editar, estrutura, manutencao, publicacao as pub, versoes
from tests.test_captacao_meta import piloto
from tests.test_protecao_ads import plano


@pytest.mark.parametrize("imagem", [True, False])
def test_pbc_posicionamentos(imagem):
    p = plano()
    p.pop("creative_id")
    p.update(lancamento="PBC-JAN-27", conta=pub.P.META_EXPERTS["felipe"]["conta"],
             posicionamento="feed_story", formato="imagem_trafego" if imagem else "video")
    p["campanha"] = p["campanha"].replace("PI-JAN", "PBC-JAN").replace("[reels]", "[tráfego]" if imagem else "")
    campo = "imagem_posicionamentos" if imagem else "video_posicionamentos"
    p[campo] = dict(feed_id="1"*32, story_id="2"*32, texto="texto", titulo="título", cta="LEARN_MORE")
    expert, _, grupo = pub.montar(p)
    assert expert == versoes.contexto(p) == "felipe"
    assert grupo["targeting"]["instagram_positions"] == ["stream", "story", "reels"]
    cr = versoes.modelo_peca(p, thruplay=not imagem)
    af = cr["asset_feed_spec"]
    assert af["ad_formats"] == (["AUTOMATIC_FORMAT"] if imagem else ["SINGLE_VIDEO"])
    assert len(af["images" if imagem else "videos"]) == 2
    pub.validar_criativo(dict(p, creative_id="0"), cr, expert)
    af["asset_customization_rules"][0]["priority"] = 9
    with pytest.raises(ValueError):
        pub.validar_criativo(dict(p, creative_id="0"), cr, expert)
    p["conta"] = pub.P.META_EXPERTS["mateus"]["conta"]
    with pytest.raises(ValueError):
        versoes.contexto(p)


def test_carrossel():
    cr = dict(name="AD001", url_tags=pub.P.UTM_META, object_story_spec=dict(link_data=dict(
        message="antes", child_attachments=[dict(image_hash="a"), dict(image_hash="b", link="https://a.com")])))
    novo = editar.alterar(cr, {"texto": "depois"})
    assert novo["object_story_spec"]["link_data"]["message"] == "depois"
    mudancas = dict(image_hash="c", titulo="novo", url="https://b.com")
    cards = editar.alterar(cr, mudancas, cartao=1)["object_story_spec"]["link_data"]["child_attachments"]
    assert cards == [dict(image_hash="a"), dict(image_hash="c", name="novo", link="https://b.com")]
    assert cr["object_story_spec"]["link_data"]["child_attachments"][1]["image_hash"] == "b"
    for indice in (None, -1, 2, False):
        with pytest.raises(ValueError):
            editar.alterar(cr, mudancas, cartao=indice)


@pytest.mark.parametrize("live", [True, False])
def test_remarketing(live, capsys):
    p, api, docs = piloto("ABO")
    p.pop("posicionamento")
    p["total_vitalicio"] = p.pop("total_diario")
    p["formato"] = "live_instagram" if live else "remarketing_trafego"
    p["campanha"] = p["campanha"].replace("[cadastro][captação]", "[tráfego]" + ("[live instagram]" if live else "[replay]"))
    for g in p["conjuntos"]:
        g["vitalicio"] = g.pop("diaria")
        g["vitalicio_plano"] = g.pop("diaria_plano")
    api.listar.return_value = [dict(id=i, name=i) for g in p["conjuntos"] for i in g["incluir"] + g["excluir"]]
    estrutura.executar(api, p)
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    cid, ids = estrutura.executar(api, p, confirmar=chave)
    assert docs[cid]["objective"] == "OUTCOME_TRAFFIC"
    assert len(ids) == 7 and docs["2"]["lifetime_budget"] == "10000"
    assert docs["2"]["destination_type"] == ("INSTAGRAM_LIVE" if live else "WEBSITE")
    assert all(d["status"] == "PAUSED" for d in docs.values())
    p["total_vitalicio"] += 1
    with pytest.raises(ValueError):
        estrutura.montar(api, p)


@pytest.mark.parametrize("acao", ["garantir_pixel", "definir_fim", "fim_campanha", "publico_site"])
def test_manutencao(acao, capsys):
    api = Mock()
    expert = pub.P.META_EXPERTS["felipe"]
    agora = datetime.now(pub.BR)
    p = dict(acao=acao, conta=expert["conta"], lancamento="PBC-JAN-27", nome="teste PBC-JAN-27",
             autorizacao="teste", acao_autorizada=acao)
    comum = dict(status="ACTIVE", account_id=p["conta"][4:])
    docs = {"1": dict(comum, id="1", name="[PBC-JAN-27]"),
            "2": dict(comum, id="2", campaign_id="1", name=p["nome"], start_time=agora.isoformat()),
            "3": dict(comum, id="3", campaign_id="1", adset_id="2", name=p["nome"], tracking_specs=[])}
    if acao == "publico_site":
        p.update(dias=30, url_contem=["example.org/inscricao"])
    else:
        p.update(campanha_id="1", conjunto_id="2")
        p.update(dict(id="3") if acao == "garantir_pixel" else dict(tipo="conjunto", fim=(agora + timedelta(days=3)).isoformat()))
    if acao == "fim_campanha":
        p.update(acao="definir_fim", acao_autorizada="definir_fim", tipo="campanha", nome=docs["1"]["name"])
        p.pop("conjunto_id")
        api.adsets.side_effect = lambda *a, **kw: [deepcopy(docs["2"])]
    api.get.side_effect = lambda i, **kw: deepcopy(docs[i])
    api.listar.return_value = []
    def post(i, **kw):
        if i == "2":
            docs[i].update(kw)
        else:
            docs["4"] = dict(comum, id="4", **kw)
            return {"id": "4"}
    api.post.side_effect = post
    api.garantir_pixel.side_effect = lambda i, pix: docs[i]["tracking_specs"].append(
        {"fb_pixel": [pix], "action.type": ["offsite_conversion"]})
    manutencao.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    with pytest.raises(ValueError):
        manutencao.executar(api, dict(p, autorizacao=""), chave)
    api.post.assert_not_called()
    api.garantir_pixel.assert_not_called()
    manutencao.executar(api, p, chave)
    assert api.post.call_count + api.garantir_pixel.call_count == 1
    assert all(o["status"] == "ACTIVE" for o in docs.values())


def test_captacao_ativa_preserva_conjuntos(capsys):
    p, api, docs = piloto()
    estrutura.executar(api, p)
    cid, _ = estrutura.executar(api, p, confirmar=capsys.readouterr().out.split()[-1])
    docs[cid]["status"] = docs["2"]["status"] = "ACTIVE"
    antigos = deepcopy(docs)
    p["conjuntos"] = [dict(p["conjuntos"][0], conjunto="07 - novo", incluir=["1234"])]
    estrutura.executar(api, p, cid)
    estrutura.executar(api, p, cid, confirmar=capsys.readouterr().out.split()[-1])
    assert all(docs[i] == o for i, o in antigos.items())
    assert docs["9"]["status"] == "PAUSED"


def test_destino_live():
    p = plano()
    p.pop("creative_id")
    p.update(formato="live_instagram", url="http://instagram.com/expert/live")
    ig = pub.P.META_EXPERTS["mateus"]["instagram_user_id"]
    cta = dict(type="WATCH_LIVE_VIDEO", value=dict(app_destination="INSTAGRAM_LIVE_VIDEO",
               app_link="instagram://user?username=expert&userid=" + ig))
    p["object_story_spec"] = dict(link_data=dict(link=p["url"], image_hash="a"*32, call_to_action=cta))
    versoes.modelo_peca(p)
    cta["value"]["app_link"] = "instagram://user?username=expert&userid=1"
    with pytest.raises(ValueError):
        versoes.modelo_peca(p)


@pytest.mark.parametrize("erro", [None, "rotulo", "miniatura", "duracao", "dimensao", "descricao"])
def test_retomar_copia_pagina(monkeypatch, erro):
    p = plano()
    p.pop("creative_id")
    p["video_posicionamentos"] = dict(feed_id="101", story_id="102", texto="copy", titulo="evento", cta="LEARN_MORE")
    cr = versoes.modelo_peca(p)
    cr["id"] = p["creative_id"] = "123"
    af = cr["asset_feed_spec"]
    af["descriptions"] = [dict(text="extra" if erro == "descricao" else "")]
    evidencias = {"101": (146.41, (1080, 1080), b"feed"), "102": (146.773, (1080, 1920), b"story")}
    for v in af["videos"]:
        novo = str(500 - int(v["video_id"]))
        evidencias[novo] = evidencias[v["video_id"]]
        v["video_id"] = novo
    if erro == "rotulo":
        af["videos"][0]["adlabels"], af["videos"][1]["adlabels"] = af["videos"][1]["adlabels"], af["videos"][0]["adlabels"]
    if erro in ("duracao", "dimensao", "miniatura"):
        alterada = list(evidencias["399"])
        alterada[("duracao", "dimensao", "miniatura").index(erro)] = None
        evidencias["399"] = tuple(alterada)
    monkeypatch.setattr(versoes, "evidencia_video", lambda api, vid: evidencias[vid])
    antes = deepcopy(cr)
    if erro:
        with pytest.raises(ValueError):
            versoes.validar_peca(p, cr, "mateus", api=Mock())
    else:
        versoes.validar_peca(p, cr, "mateus", api=Mock())
    assert cr == antes


def _remarketing_plano():
    p, api, docs = piloto("ABO")
    p.pop("posicionamento")
    p["total_vitalicio"] = p.pop("total_diario")
    p["formato"] = "remarketing_trafego"
    p["campanha"] = p["campanha"].replace("[cadastro][captação]", "[tráfego][lembrete]")
    for g in p["conjuntos"]:
        g["vitalicio"] = g.pop("diaria")
        g["vitalicio_plano"] = g.pop("diaria_plano")
    api.listar.return_value = [dict(id=i, name=i) for g in p["conjuntos"] for i in g["incluir"] + g["excluir"]]
    return p, api, docs


def test_remarketing_so_feed_e_janela_do_conjunto():
    p, api, _ = _remarketing_plano()
    p["posicionamento"] = "feed"
    ini, fim = datetime.fromisoformat(p["inicio"]), datetime.fromisoformat(p["fim"])
    p["conjuntos"][0]["inicio"] = (fim - timedelta(days=1)).isoformat()
    p["conjuntos"][0]["fim"] = fim.isoformat()
    _, _, grupos, _, _ = estrutura.montar(api, p)
    g0, g1 = (grupos[g["conjunto"]] for g in p["conjuntos"][:2])
    assert g0["targeting"]["facebook_positions"] == ["feed"] and g0["targeting"]["instagram_positions"] == ["stream"]
    assert pub.horario(g0["start_time"]) == pub.horario(p["conjuntos"][0]["inicio"])
    assert pub.horario(g1["start_time"]) == pub.horario(p["inicio"])


@pytest.mark.parametrize("erro", ["posicao", "so_inicio", "fora"])
def test_remarketing_recusa_posicao_e_janela(erro):
    p, api, _ = _remarketing_plano()
    fim = datetime.fromisoformat(p["fim"])
    if erro == "posicao":
        p["posicionamento"] = "reels"
    elif erro == "so_inicio":
        p["conjuntos"][0]["inicio"] = p["inicio"]
    else:
        p["conjuntos"][0]["inicio"] = p["inicio"]
        p["conjuntos"][0]["fim"] = (fim + timedelta(days=1)).isoformat()
    with pytest.raises(ValueError):
        estrutura.montar(api, p)
