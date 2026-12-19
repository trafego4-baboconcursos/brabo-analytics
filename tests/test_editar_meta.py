from copy import deepcopy
from unittest.mock import Mock
import pytest
from scripts.ads import editar as ed


def exemplo():
    expert = ed.P.META_EXPERTS["mateus"]
    conta = expert["conta"]
    url = "https://example.org/original"
    docs = {"10": dict(id="10", name="[MA][PI-JAN-27]", status="ACTIVE"),
            "20": dict(id="20", name="60D", campaign_id="10", status="ACTIVE"),
            "40": dict(id="40", name="Peça", url_tags=ed.P.UTM_META,
                       object_story_spec=dict(page_id=expert["page_id"], link_data=dict(
                           image_hash="h", link=url, message="copy", name="título",
                           call_to_action=dict(type="LEARN_MORE", value=dict(link=url)))))}
    itens = []
    for i in ("31", "32"):
        docs[i] = dict(id=i, name="AD"+i, adset_id="20", campaign_id="10", status="ACTIVE",
                       effective_status="ACTIVE", creative={"id":"40"},
                       tracking_specs=[{"action.type":["offsite_conversion"], "fb_pixel":[expert["pixel_id"]]}])
        itens.append(dict(id=i, nome="AD"+i, campanha_id="10", conjunto_id="20", creative_id="40",
                          alterar={"url":"https://example.org/"+i}))
    for obj in docs.values():
        obj["account_id"] = conta[4:]
    api = ed.Meta("offline")
    api.get = lambda id, **kw: deepcopy(docs[id])
    def enviar(id, **kw):
        if "execution_options" not in kw:
            cr = "9"+id
            docs[cr] = dict(deepcopy(kw["creative"]), id=cr, account_id=conta[4:])
            docs[id].update(creative={"id":cr}, effective_status="PENDING_REVIEW")
        return {"success": True}
    api._enviar = Mock(side_effect=enviar)
    return api, docs, dict(conta=conta, lancamento="PI-JAN-27", anuncios=itens)


def test_lote(capsys):
    api, docs, p = exemplo()
    original = deepcopy(docs)
    ed.executar(api, p)
    assert docs == original
    chave = capsys.readouterr().out.split()[-1]
    with pytest.raises(ValueError, match="autorização"):
        ed.executar(api, p, chave)
    p.update(autorizar_edicao=True, autorizacao="teste")
    ed.executar(api, p, chave)
    calls = api._enviar.call_args_list
    assert all(c.kwargs["execution_options"] == ["validate_only"] for c in calls[:4])
    assert all(set(c.kwargs) == {"creative"} for c in calls[4:])
    assert docs["40"] == original["40"]
    for id in ("31", "32"):
        for k in ("status", "tracking_specs", "name", "id"):
            assert docs[id][k] == original[id][k]
        link = docs["9"+id]["object_story_spec"]["link_data"]
        assert link["link"] == link["call_to_action"]["value"]["link"] == "https://example.org/"+id
        assert link["message"] == "copy"
    with pytest.raises(ValueError, match="mudou"):
        ed.executar(api, p, chave)


@pytest.mark.parametrize("erro", ["validacao", "mudanca", "id", "pixel", "repetido", "invalido"])
def test_bloqueios(erro, capsys):
    api, docs, p = exemplo()
    ed.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    p.update(autorizar_edicao=True, autorizacao="teste")
    api._enviar.reset_mock()
    if erro == "validacao":
        api._enviar.side_effect = [{"success": True}, {"success": False}]
    if erro == "mudanca":
        docs["40"]["name"] = "mudou"
    if erro == "id":
        docs["32"]["adset_id"] = "222"
    if erro == "pixel":
        docs["32"]["tracking_specs"] = []
    if erro == "repetido":
        p["anuncios"].append(p["anuncios"][0])
    if erro == "invalido":
        p["anuncios"][1]["alterar"] = {"status":"ACTIVE"}
    with pytest.raises(ValueError):
        ed.executar(api, p, chave)
    assert all("execution_options" in c.kwargs for c in api._enviar.call_args_list)


def test_placement():
    _, docs, _ = exemplo()
    cr = docs["40"]
    cr["object_story_spec"].pop("link_data")
    cr["asset_feed_spec"] = dict(images=[{"hash":"a","adlabels":[{"name":"feed"}]},
                                         {"hash":"b","adlabels":[{"name":"story"}]}],
                                 link_urls=[{"website_url":"https://example.org/"}],
                                 bodies=[{"text":"antes"}], optimization_type="PLACEMENT")
    with pytest.raises(ValueError, match="ambíguas"):
        ed.alterar(cr, {"image_hash":"z"})
    novo = ed.alterar(cr, {"image_hash":"z", "texto":"depois"}, 1)["asset_feed_spec"]
    assert novo["images"][1] == {"hash":"z","adlabels":[{"name":"story"}]}
    assert novo["images"][0] == cr["asset_feed_spec"]["images"][0]
    assert novo["optimization_type"] == "PLACEMENT"
    assert novo["bodies"][0]["text"] == "depois"


def test_video_cta_e_utm():
    _, docs, _ = exemplo()
    cr = docs["40"]
    cr["object_story_spec"].pop("link_data")
    cr["object_story_spec"]["video_data"] = {"video_id":"111","message":"copy","call_to_action":{"type":"LEARN_MORE"}}
    cr["url_tags"] = "antiga"
    novo = ed.alterar(cr, dict(video_id="222", titulo="Novo título", cta="SIGN_UP", url_tags=ed.P.UTM_META))
    video = novo["object_story_spec"]["video_data"]
    assert video["message"] == "copy" and video["title"] == "Novo título"
    assert video["call_to_action"]["type"] == "SIGN_UP" and video["video_id"] == "222"
    assert novo["url_tags"] == ed.P.UTM_META


def test_sem_atalho():
    with pytest.raises(ValueError, match="editar"):
        ed.Meta("offline").post("10", creative={"name":"outra"})


def test_falha_parcial_nao_repete(capsys):
    api, docs, p = exemplo()
    ed.executar(api, p)
    saida = capsys.readouterr().out
    assert "https://example.org/original" in saida and "https://example.org/31" in saida
    p.update(autorizar_edicao=True, autorizacao="teste")
    enviar = api._enviar.side_effect
    def timeout(id, **kw):
        resultado = enviar(id, **kw)
        if "execution_options" not in kw:
            raise TimeoutError
        return resultado
    api._enviar.side_effect = timeout
    with pytest.raises(TimeoutError):
        ed.executar(api, p, saida.split()[-1])
    assert docs["31"]["creative"]["id"] == "931"
    assert docs["32"]["creative"]["id"] == "40"
    assert sum("execution_options" not in c.kwargs for c in api._enviar.call_args_list) == 1
