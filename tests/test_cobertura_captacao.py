from copy import deepcopy
from unittest.mock import Mock

import pytest

from scripts.ads import cobertura_captacao as cc
from scripts.ads import estrutura
from tests.test_captacao_meta import piloto, plano_frio


def ad(i, cr, nome="AD001 - aula"):
    return dict(id=i, name=nome, creative={"id": cr})


def test_replicacao_parcial_e_conflitos():
    base = [ad("1", "11"), ad("2", "22", "AD002 - outro")]
    assert cc.diferenca(base, [ad("3", "11")]) == dict(presentes=["1"], faltam=["2"], conflitos=[])
    for anterior in (ad("4", "33"), ad("5", "11", "AD003 - outro"), ad("6", "11", "AD001 - edição")):
        assert cc.diferenca(base, [anterior])["conflitos"] == ["1"]
    assert cc.diferenca(base, [ad("7", "11"), ad("8", "11")])["conflitos"] == ["1"]
    assert cc.diferenca([ad("1", "11"), ad("2", "22")], [])["conflitos"] == ["1", "2"]


@pytest.mark.parametrize("pos", ["feed", "reels", "feed_story", "feed_story_reels"])
def test_posicoes_reais_e_inventario(pos, capsys):
    p, api, objetos = plano_frio()
    p["posicionamento"] = pos
    tipo = {"feed": "carrossel", "reels": "reels"}.get(pos, "principal")
    p["campanha"] = p["campanha"].replace("[principal]", f"[{tipo}]")
    estrutura.executar(api, p)
    cid, ids = estrutura.executar(api, p, confirmar=capsys.readouterr().out.split()[-1])
    api._enviar.reset_mock()
    dados = estrutura.inventario(api, dict(p, origem=cid, nome_origem=p["campanha"]))
    for i, item in enumerate(dados["conjuntos"]):
        assert item["interesse"]["id"] == "6003270811593" and item["advantage_audience"] == i
        alvo = deepcopy(dados["segmentacoes"][item["origem_id"]])
        alvo["instagram_positions"].reverse()
        assert cc.posicao(alvo) == pos
    api._enviar.assert_not_called()


def test_dois_destinos_08_por_id_e_origem_vazia():
    p, api, _ = piloto()
    _, camp, grupos, _, _ = estrutura.montar(api, p)
    camp.update(id="1", account_id=p["conta"][4:])
    gs = list(grupos.values())[:3]
    for i, g in enumerate(gs):
        g.update(id=str(i+2), campaign_id="1", account_id=camp["account_id"])
    gs[1]["name"], gs[2]["name"] = "08 - Ensino", "08 - Advantage+"
    publicos = {"99": ("[SITE] Cadastrados [PI-JAN-27]", None)}
    pixel = gs[0]["promoted_object"]["pixel_id"]
    assert "00 sem anúncios" in cc.simular(camp, gs, [], publicos, pixel)["alertas"]
    origem = dict(ad("8", "10"), adset_id="2", account_id=camp["account_id"],
                  tracking_specs=[{"fb_pixel": [pixel], "action.type": ["offsite_conversion"]}])
    resultado = cc.simular(camp, gs, [origem], publicos, pixel)
    assert not resultado["alertas"]
    assert {k: v["faltam"] for k, v in resultado["destinos"].items()} == {"3": ["8"], "4": ["8"]}


def test_google_demand_gen_sem_tipo_de_grupo():
    api = Mock()
    campanha = dict(name="[captação][PI-NOV-26]", id="1", advertisingChannelType="DEMAND_GEN",
                    biddingStrategyType="TARGET_CPA")
    api.buscar.side_effect = [
        [dict(campaign=campanha, campaignBudget={"referenceCount": "1"})],
        [dict(campaign=campanha, adGroup={"id": "2", "trackingUrlTemplate": "modelo"},
              adGroupAd={"ad": {"type": "DEMAND_GEN_VIDEO_RESPONSIVE_AD", "finalUrls": ["https://site"]}})]]
    r = cc.google(api, "123", "PI-NOV-26")
    assert r["formatos"]["DEMAND_GEN_VIDEO_RESPONSIVE_AD"] == 1
    assert r["anuncios_sem_campo_por_nivel"] == {"campanha": 1, "grupo": 1, "anuncio": 1}
    assert "campaign_budget." not in api.buscar.call_args.args[1]
    api.mutar.assert_not_called()


def test_mapa_por_tipo_sem_misturar_canais():
    texto = "| Meta Principal | AD001, AD002 |\n| YT Principal | AD003 |\n| Fora | AD004 |"
    resumo = dict(nome="[frio][principal]", alertas=[], codigos_00=["AD001", "AD005"])
    cc.comparar_mapa(resumo, cc.mapa_por_tipo(texto, "meta"))
    assert resumo["faltam_00"] == ["AD002"]
    assert resumo["fora_do_mapa_00"] == ["AD005"]
    assert cc.mapa_por_tipo(texto, "google") == {"principal": {"AD003"}}
    with pytest.raises(ValueError):
        cc.mapa_por_tipo("| Meta Principal | AD001-AD010 |", "meta")


def test_videos_candidatos_sem_contar_imagens_e_duplicatas():
    api = Mock()
    api.buscar.return_value = [{"asset": {"name": nome, "youtubeVideoAsset": {"youtubeVideoId": yt}}}
                               for nome, yt in [("AD001 - feed", "a"), ("AD001", "a"), ("AD0010", "b")]]
    mapa = {"shorts": {"AD001", "AD002"}, "imagem": {"AD003"}}
    assert cc.videos_google(api, "123", mapa) == {"AD001": 1, "AD002": 0}


def test_ids_youtube_do_diario_prevalecem_sobre_nome_antigo():
    texto = "### YouTube\n| AD001 | A1234567890 | AD002 | B1234567890 |\nAD003 `C1234567890`\n### Meta\nAD001 `D1234567890`"
    api = Mock()
    api.buscar.return_value = [{"asset": {"name": "AD001", "youtubeVideoAsset": {"youtubeVideoId": "B1234567890"}}}]
    r = cc.videos_google(api, "123", {"principal": {"AD001", "AD002", "AD003"}}, texto)
    assert r["AD001"] == {"ids_no_diario": 1, "ids_na_biblioteca": 0, "outros_ids_com_mesmo_codigo": 1}
    assert r["AD002"]["ids_na_biblioteca"] == r["AD003"]["ids_no_diario"] == 1
    plano = cc.plano_videos("PI-JAN-27", "123", texto, r)
    assert [item["codigo"] for item in plano["pendentes"]] == ["AD001", "AD003"]


def test_plano_nao_escolhe_video_ambiguo():
    diario = "### YouTube\nAD001 `A1234567890` e AD001 `B1234567890`"
    plano = cc.plano_videos("PI-JAN-27", "123", diario, {"AD001": {}, "AD002": {}})
    assert not plano["pendentes"] and plano["conferir"] == ["AD001", "AD002"]
