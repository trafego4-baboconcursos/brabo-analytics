"""Sem credenciais e sem rede."""
from copy import deepcopy
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from scripts.ads import publicacao as pub
from scripts.ads import verba
from scripts.ads.meta import Meta
from scripts.ads.google import Google


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def proibido(*args, **kwargs):
        raise AssertionError("rede proibida")
    monkeypatch.setattr("requests.sessions.Session.request", proibido)
    monkeypatch.setattr("scripts.ads.meta.time.sleep", lambda seconds: None)


def plano():
    dt = datetime.now(pub.BR) + timedelta(days=2)
    return dict(modo="ABO", autorizacao_abo="pedido de teste", conta=pub.P.META_EXPERTS["mateus"]["conta"], lancamento="PI-JAN-27",
                campanha=f"[MA][pré-qualificação][frio][reels][ebook][PI-JAN-27][{dt:%d.%m.%y}]",
                anuncio="AD348 - teste", conjunto="00 - teste", incluir=["1"], excluir=["2"],
                inicio=dt.isoformat(), fim=(dt+timedelta(days=3)).isoformat(), posicionamento="reels",
                categoria_especial="nenhuma", usa_comentarios=False, diaria=100, diaria_plano=100, orcamento_ref="plano v1", publico_ref="regra 1",
                historico_revisao="sem_reprovacao", fonte_revisao="teste", revisao_criativo="histórico conferido", reprovacao_resolvida=True, creative_id="88",
                url="https://example.org/ebook", cta_validado=True)


def cliente(p, imagem=False):
    api = Meta("offline")
    expert = pub.P.META_EXPERTS["mateus"]
    conteudo = ({"link_data": {"link": p["url"], "image_hash": "h", "call_to_action": {"type": "LEARN_MORE", "value": {"link": p["url"]}}}}
                if imagem else {"video_data": {"video_id":"5","call_to_action":{"value":{"link":p["url"]}}}})
    docs = {"88":dict(id="88", account_id=p["conta"][4:], url_tags=pub.P.UTM_META,
                      object_story_spec=dict(page_id=expert["page_id"], **conteudo))}
    api.get = lambda id, **kw: deepcopy(docs[id])
    api.campanhas = lambda *args: []
    api.adsets = lambda *args, **kw: [{"id":"22"}]
    api.anuncios = lambda *args, **kw: [{"id":"33"}]

    def enviar(path, **dados):
        if path in docs:
            docs[path].update(dados)
            return {"success": True}
        id = {"campaigns":"11","adsets":"22","ads":"33"}[path.split("/")[-1]]
        if id == "33":
            dados["creative"] = {"id": dados["creative"]["creative_id"]}
        docs[id] = dict(id=id, account_id=p["conta"][4:], effective_status="PAUSED", **deepcopy(dados))
        return {"id":id}

    api._enviar = Mock(side_effect=enviar)
    return api, docs


def piloto(capsys):
    p = plano()
    api, docs = cliente(p)
    pub.executar(api,p)
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    pub.executar(api,p,confirmar=chave)
    assert all(docs[id]["status"] == "PAUSED" for id in ("11","22","33"))
    api._enviar.reset_mock()
    p["revisao_piloto"] = "aceite"
    return p, api, docs


def test_separa_ativacao(capsys):
    p, api, docs = piloto(capsys)
    ids = ["11","22","33"]
    pub.executar(api,p,ids)
    chave = capsys.readouterr().out.split()[-1]
    api._enviar.assert_not_called()
    pub.executar(api,p,ids,chave)
    assert [call.args[0] for call in api._enviar.call_args_list] == ids[::-1]


@pytest.mark.parametrize("erro", ["pixel","publico","status","utm","cta","inicio","aprovacao","verba","feed"])
def test_bloqueia_antes_da_ativacao(capsys,erro):
    p, api, docs = piloto(capsys)
    if erro == "pixel":
        docs["33"]["tracking_specs"] = []
    elif erro == "publico":
        docs["22"]["targeting"]["custom_audiences"] = []
    elif erro == "status":
        docs["33"]["effective_status"] = "DISAPPROVED"
    elif erro == "utm":
        docs["88"]["url_tags"] = ""
    elif erro == "cta":
        p["url"] = ""
    elif erro == "inicio":
        p["inicio"] = p["fim"]
    elif erro == "aprovacao":
        p["reprovacao_resolvida"] = False
    elif erro == "verba":
        p["diaria"] = 90
    else:
        docs["22"]["targeting"]["facebook_positions"].append("feed")
    with pytest.raises(ValueError):
        pub.executar(api,p,["11","22","33"])
    api._enviar.assert_not_called()


def test_nome_e_automacao():
    p = plano()
    api, docs = cliente(p)
    p["campanha"] = p["campanha"][:-10]+"[01.01.00]"
    with pytest.raises(ValueError, match="data"):
        pub.montar(p)
    p = plano()
    p["url"] = ""
    docs["88"]["object_story_spec"]["video_data"] = {"video_id":"5"}
    with pytest.raises(ValueError, match="automação"):
        pub.executar(api,p)
    api._enviar.assert_not_called()


def test_nao_escreve_por_atalho():
    m = Meta("offline")
    for path, campos in [("123", {"daily_budget":"50"}), ("123", {"status":"ACTIVE"}),
                         ("act_1/adsets", {}), ("123/copies", {})]:
        with pytest.raises(ValueError):
            m.post(path, **campos)


def lote():
    return {"total_aprovado":170, "campanhas":[dict(id=i,nome=i,conta="act_1",plataforma="meta",valor_atual=100,valor=85)
                         for i in ("101","102")]}


def meta_fake():
    m = Meta("offline")
    valores = {"101":"10000","102":"10000"}
    m.get = lambda id, **kw: dict(id=id, name=id, daily_budget=valores[id], account_id="1",status="ACTIVE")
    m._enviar = Mock(side_effect=lambda id, daily_budget: valores.update({id:daily_budget}))
    return m, valores


def test_mudanca_na_segunda_campanha_bloqueia_lote(capsys):
    m, valores = meta_fake()
    verba.executar(lote(),m,None)
    chave = capsys.readouterr().out.split()[-1]
    valores["102"] = "6000"
    with pytest.raises(ValueError, match="diverge"):
        verba.executar(lote(),m,None,chave)
    m._enviar.assert_not_called()


def test_lote_aprovado(capsys):
    m, valores = meta_fake()
    verba.executar(lote(),m,None)
    chave = capsys.readouterr().out.split()[-1]
    verba.executar(lote(),m,None,chave)
    assert valores == {"101":"8500","102":"8500"}


def test_concorrencia_entre_previa_e_post(capsys):
    m, valores = meta_fake()
    verba.executar(lote(),m,None)
    chave = capsys.readouterr().out.split()[-1]
    m._enviar.side_effect = lambda id, **kw: valores.update({"101":"8500","102":"6000"})
    with pytest.raises(RuntimeError,match="102.*101"):
        verba.executar(lote(),m,None,chave)
    assert m._enviar.call_count == 1


def test_google_compartilhado_bloqueia_meta():
    m, _ = meta_fake()
    g = Google.__new__(Google)
    g._campanha = Mock(return_value={"campaign":{"name":"102","status":"ENABLED"},
                                     "campaignBudget":{"explicitlyShared":True}})
    p = lote()
    p["campanhas"][1].update(plataforma="google", conta="1")
    with pytest.raises(ValueError,match="compartilhado"):
        verba.executar(p,m,g,"errada")
    m._enviar.assert_not_called()


def test_agendamento(tmp_path, monkeypatch, capsys):
    from scripts import ajustar_verba_lista as job
    import json
    m, valores = meta_fake()
    monkeypatch.setattr("scripts.ads.meta.Meta", lambda: m)
    p = lote()
    p["aplicar_em"] = job.hoje_brasilia().isoformat()
    path = tmp_path/"plano.json"
    path.write_text(json.dumps(p))
    args = ["--arquivo", str(path)]
    assert job.main(args + ["--agendado"]) == 1
    assert job.main(args + ["--dry-run"]) == 0
    p["confirmacao_previa"] = capsys.readouterr().out.split()[-1]
    path.write_text(json.dumps(p))
    assert job.main(args) == 0
    m._enviar.assert_not_called()
    assert job.main(args + ["--agendado"]) == 0
    assert valores["101"] == "8500"
    assert job.main(args + ["--agendado"]) == 1
    assert m._enviar.call_count == 2


def test_reconstrucao_origem_divergente():
    p = plano()
    api, docs = cliente(p)
    p.update(origem="55", nome_origem="modelo")
    docs["55"] = dict(name="outra", objective="OUTCOME_ENGAGEMENT", account_id=p["conta"][4:])
    with pytest.raises(ValueError, match="duplicação"):
        pub.executar(api,p)
    api._enviar.assert_not_called()


def test_google_previa_e_releitura(capsys):
    g = Google.__new__(Google)
    budget = dict(amountMicros="100000000",resourceName="customers/1/campaignBudgets/2")
    g._campanha = Mock(return_value={"campaign":{"name":"102","status":"ENABLED"},
                                    "campaignBudget":budget})
    def gravar(conta,recurso,ops):
        budget.update(ops[0]["update"])
    g._mutar = Mock(side_effect=gravar)
    p = {"campanhas":[dict(id="102",nome="102",conta="1",plataforma="google",valor_atual=100,valor=80)],
         "total_aprovado":80}
    verba.executar(deepcopy(p),None,g)
    chave = capsys.readouterr().out.split()[-1]
    verba.executar(p,None,g,chave)
    assert budget["amountMicros"] == "80000000"
    assert g._campanha.call_count == 4


def test_google_verba_de_campanha_video_passa(capsys):
    """GADS-1: o orçamento de campanha VIDEO aceita mutação (recurso separado da campanha)."""
    g = Google.__new__(Google)
    budget = dict(amountMicros="100000000",resourceName="customers/1/campaignBudgets/2")
    g._campanha = Mock(return_value={"campaign":{"name":"102","status":"ENABLED","advertisingChannelType":"VIDEO"},
                                     "campaignBudget":budget})
    g._mutar = Mock(side_effect=lambda conta,recurso,ops: budget.update(ops[0]["update"]))
    p = {"campanhas":[dict(id="102",nome="102",conta="1",plataforma="google",valor_atual=100,valor=80)],
         "total_aprovado":80}
    verba.executar(deepcopy(p),None,g)
    verba.executar(p,None,g,capsys.readouterr().out.split()[-1])
    assert budget["amountMicros"] == "80000000"


def test_google_video_campanha_e_grupo_seguem_manuais(monkeypatch):
    from scripts.ads.google import ManualObrigatorio
    from scripts.ads import padroes as P
    g = Google.__new__(Google)
    g._campanha = Mock(return_value={"campaign":{"name":"v","advertisingChannelType":"VIDEO"}})
    for chamada in (lambda: g.definir_status("1","9","PAUSED"), lambda: g.definir_fim("1","9","2027-01-15"),
                    lambda: g.mutar_anuncios_video("1","9","adGroups",[])):
        with pytest.raises(ManualObrigatorio):
            chamada()
    versoes = []
    monkeypatch.setattr(Google, "_mutar", lambda self,*a,**k: versoes.append(self.versao) or [])
    g.mutar_anuncios_video("1","9","adGroupAds",[{"update":{}}],validar=True)
    assert versoes == [P.GOOGLE_API_VERSAO_ANUNCIO_VIDEO]
    g._campanha = Mock(return_value={"campaign":{"name":"dg","advertisingChannelType":"DEMAND_GEN"}})
    with pytest.raises(ValueError, match="não é VIDEO"):
        g.mutar_anuncios_video("1","9","adGroupAds",[])


def plano_imagem():
    p = plano()
    dt = datetime.fromisoformat(p["inicio"])
    p.update(formato="imagem_trafego", posicionamento="feed", anuncio="AD162 - teste imagem",
             campanha=f"[MA][pré-qualificação][frio][tráfego][ebook][PI-JAN-27][{dt:%d.%m.%y}]")
    return p


def test_imagem_trafego_cria_pausado(capsys):
    p = plano_imagem()
    api, docs = cliente(p, imagem=True)
    pub.executar(api, p)
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    pub.executar(api, p, confirmar=chave)
    assert docs["11"]["objective"] == "OUTCOME_TRAFFIC"
    assert (docs["22"]["optimization_goal"], docs["22"]["destination_type"]) == ("LANDING_PAGE_VIEWS", "WEBSITE")
    assert "promoted_object" not in docs["22"] and docs["22"]["targeting"]["facebook_positions"] == ["feed"]
    assert all(docs[id]["status"] == "PAUSED" for id in ("11", "22", "33"))
    assert not any(call.kwargs.get("status") == "ACTIVE" for call in api._enviar.call_args_list)


@pytest.mark.parametrize("erro", ["reels", "sem_tag", "video", "sem_url", "comentarios", "carrossel"])
def test_imagem_trafego_bloqueia(erro):
    p = plano_imagem()
    api, docs = cliente(p, imagem=erro != "video")
    if erro == "reels":
        p["posicionamento"] = "reels"
    elif erro == "sem_tag":
        p["campanha"] = p["campanha"].replace("[tráfego]", "[imagem]")
    elif erro == "sem_url":
        p["url"] = "http://exemplo.org"
    elif erro == "comentarios":
        p["usa_comentarios"] = True
    elif erro == "carrossel":
        docs["88"]["object_story_spec"]["link_data"]["child_attachments"] = [{}]
    with pytest.raises(ValueError):
        pub.executar(api, p)
    api._enviar.assert_not_called()


def test_tag_trafego_so_no_formato_imagem():
    p = plano()
    p["campanha"] = p["campanha"].replace("[reels]", "[reels][tráfego]")
    api, docs = cliente(p)
    with pytest.raises(ValueError, match="tráfego"):
        pub.executar(api, p)


def test_alvo_aceita_so_o_padrao_de_semelhante_do_meta():
    esperado = {"custom_audiences": [{"id": "1"}], "excluded_custom_audiences": [{"id": "2"}], "age_min": 25}
    real = {"custom_audiences": [{"id": "1"}], "excluded_custom_audiences": [{"id": "2"}], "age_min": 25,
            "targeting_relaxation_types": {"lookalike": 1, "custom_audience": 0}}
    pub.conferir_alvo(real, esperado)
    real["targeting_relaxation_types"] = {"lookalike": 1, "custom_audience": 1}
    with pytest.raises(ValueError, match="adicional"):
        pub.conferir_alvo(real, esperado)


def test_retomar_apenas_anuncio(capsys):
    p, api, docs = piloto(capsys)
    del docs["33"]
    api.anuncios = lambda *args, **kw: [{"id":"33"}] if "33" in docs else []
    ids = ["11", "22"]
    pub.executar(api, p, retomar=ids)
    chave = capsys.readouterr().out.split()[-1]
    api._enviar.assert_not_called()
    docs["22"]["daily_budget"] = "1"
    with pytest.raises(ValueError):
        pub.executar(api, p, retomar=ids, confirmar=chave)
    docs["22"]["daily_budget"] = pub.montar(p)[2]["daily_budget"]
    pub.executar(api, p, retomar=ids, confirmar=chave)
    with pytest.raises(ValueError):
        pub.executar(api, p, retomar=ids, confirmar=chave)
    api._enviar.assert_called_once()
    assert docs["33"]["status"] == "PAUSED"


@pytest.mark.parametrize("cbo", [True, False])
def test_versao_preserva_ativos(capsys, cbo):
    from scripts.ads import versoes
    p, api, docs = piloto(capsys)
    docs["44"] = docs.pop("33")
    docs["44"]["id"] = "44"
    for i in ("11","22","44"):
        docs[i]["status"] = "ACTIVE"
    if cbo:
        docs["11"]["daily_budget"] = docs["22"].pop("daily_budget")
    antes = deepcopy(docs)
    api.anuncios = lambda *args, **kw: [deepcopy(a) for a in docs.values() if "adset_id" in a]
    docs["89"] = dict(docs["88"], id="89")
    p.update(campanha_id="11", conjunto_id="22", anterior_id="44", anuncio="AD348 - v2", creative_id="89")
    lote = dict(anuncios=[p])
    versoes.executar(api, lote)
    chave = capsys.readouterr().out.split()[-1]
    with pytest.raises(ValueError):
        versoes.executar(api, dict(anuncios=[p,p], revisao_piloto="ok"))
    docs["44"]["status"] = "PAUSED"
    with pytest.raises(ValueError):
        versoes.executar(api, lote, chave)
    docs["44"]["status"] = "ACTIVE"
    api._enviar.assert_not_called()
    versoes.executar(api, lote, chave)
    assert all(docs[k] == v for k,v in antes.items())
    assert docs["33"]["status"] == "PAUSED"
    with pytest.raises(ValueError):
        versoes.executar(api, lote, chave)
    api._enviar.assert_called_once()


@pytest.mark.parametrize("erro", [None, "video", "url", "posicao"])
def test_captacao_feed_story(capsys, erro):
    from scripts.ads import versoes
    p, api, docs = piloto(capsys)
    docs.pop("33")
    docs["11"].update(status="ACTIVE", objective="OUTCOME_LEADS")
    docs["22"].update(status="ACTIVE", optimization_goal="OFFSITE_CONVERSIONS", destination_type="WEBSITE")
    api.anuncios = lambda *args, **kwargs: []
    p.pop("creative_id")
    p.update(campanha_id="11", conjunto_id="22", video_posicionamentos=dict(
        feed_id="501", story_id="502", texto="Texto", titulo="Título", cta="LEARN_MORE"))

    def criar(conta, nome, expert, asset_feed_spec):
        spec = deepcopy(asset_feed_spec)
        spec["videos"].reverse()
        assert spec["videos"][0]["video_id"] == "501"
        assert spec["videos"][0]["adlabels"][0]["name"] == "midia_feed"
        regra = spec["asset_customization_rules"][0]
        assert regra["video_label"]["name"] == "midia_story"
        assert regra["customization_spec"]["instagram_positions"] == ["story", "reels"]
        if erro == "video":
            spec["videos"][0]["video_id"] = "502"
        if erro == "url":
            spec["link_urls"][0]["website_url"] += "/outra"
        if erro == "posicao":
            regra["video_label"]["name"] = "midia_feed"
        docs["88"]["object_story_spec"].pop("video_data")
        docs["88"]["asset_feed_spec"] = spec
        return "88"

    api.criar_criativo = Mock(side_effect=criar)
    lote = dict(anuncios=[p])
    versoes.executar(api, lote)
    chave = capsys.readouterr().out.split()[-1]
    api.criar_criativo.assert_not_called()
    if erro:
        with pytest.raises(ValueError):
            versoes.executar(api, lote, chave)
        assert "33" not in docs
    else:
        versoes.executar(api, lote, chave)
        assert docs["33"]["status"] == "PAUSED"
        assert docs["11"]["status"] == docs["22"]["status"] == "ACTIVE"
    api.criar_criativo.assert_called_once()


def test_criativo_carrossel(capsys):
    from scripts.ads import versoes
    p = plano()
    api, docs = cliente(p)
    p.pop("creative_id")
    card = dict(link=p["url"], image_hash="a")
    p["object_story_spec"] = dict(link_data=dict(link=p["url"], child_attachments=[card,dict(card,image_hash="b")]))
    def criar(conta, nome, expert, object_story_spec):
        docs["88"]["object_story_spec"].pop("video_data")
        docs["88"]["object_story_spec"].update(object_story_spec)
        return "88"
    api.criar_criativo = Mock(side_effect=criar)
    versoes.preparar(api,p)
    chave = capsys.readouterr().out.split()[-1]
    api.criar_criativo.assert_not_called()
    assert versoes.preparar(api,p,chave) == "88"
    card["link"] = "https://example.org/outra"
    with pytest.raises(ValueError):
        versoes.preparar(api,p)
    api.criar_criativo.assert_called_once()


@pytest.mark.parametrize("interromper", [False, True])
def test_replicar_conjuntos(capsys, interromper):
    from scripts.ads import versoes
    p, api, docs = piloto(capsys)
    del docs["33"]
    docs["23"] = dict(docs["22"], id="23", name="Outro")
    api.anuncios = lambda *args, **kw: []
    p.update(campanha_id="11", conjunto_id="22")
    lote = dict(anuncios=[p, dict(p, conjunto_id="23", conjunto="Outro")], revisao_piloto="ok")
    versoes.executar(api, lote)
    chave = capsys.readouterr().out.split()[-1]
    enviar = api._enviar.side_effect
    def aplicar(path, **kwargs):
        resp = enviar(path, **kwargs)
        if kwargs["adset_id"] == "22":
            docs["34"] = docs.pop("33")
            docs["34"]["id"] = resp["id"] = "34"
            if interromper:
                docs["23"]["status"] = "ACTIVE"
        return resp
    api._enviar.side_effect = aplicar
    if interromper:
        with pytest.raises(ValueError, match="mudou"):
            versoes.executar(api, lote, chave)
        api._enviar.assert_called_once()
    else:
        versoes.executar(api, lote, chave)
        assert docs["33"]["adset_id"] == "23"
    assert docs["34"]["adset_id"] == "22"


def test_subir_imagem_usa_adimages(tmp_path, monkeypatch):
    from scripts.ads import meta as meta_mod
    arq = tmp_path / "AD1 - teste.png"
    arq.write_bytes(b"png")
    chamadas = []

    class Resp:
        def __init__(self, corpo): self.corpo = corpo
        def json(self): return self.corpo

    def falso(metodo, url, tentativas=3, **kw):
        chamadas.append((metodo, url, tentativas, kw))
        return Resp(resposta["corpo"])

    monkeypatch.setattr(meta_mod, "_http", falso)
    api = Meta("offline")
    resposta = {"corpo": {"images": {"AD1 - teste.png": {"hash": "abc123"}}}}
    assert api.subir_imagem("act_9", arq) == "abc123"
    metodo, url, tentativas, kw = chamadas[0]
    assert (metodo, tentativas) == ("POST", 1) and url.endswith("/act_9/adimages") and "filename" in kw["files"]
    resposta["corpo"] = {"error": {"code": 100, "message": "x"}}
    with pytest.raises(meta_mod.MetaErro):
        api.subir_imagem("act_9", arq)
    resposta["corpo"] = {"images": {}}
    with pytest.raises(RuntimeError):
        api.subir_imagem("act_9", arq)
    with pytest.raises(ValueError):
        api.subir_imagem("act_9", tmp_path / "x.gif")


def test_enviar_imagem_previa_assinatura_e_arquivo(tmp_path, capsys):
    from scripts.ads import versoes
    arq = tmp_path / "AD172.png"
    arq.write_bytes(b"conteudo")
    plano_img = dict(conta=pub.P.META_EXPERTS["mateus"]["conta"], lancamento="PI-JAN-27", imagem=str(arq))
    api = Meta("offline")
    api.subir_imagem = Mock(return_value="h1")
    api.get = Mock(return_value={"data": [{"hash": "h1"}]})
    versoes.enviar_imagem(api, plano_img)
    api.subir_imagem.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    with pytest.raises(ValueError, match="alterada"):
        versoes.enviar_imagem(api, plano_img, "errada")
    arq.write_bytes(b"outro conteudo")
    with pytest.raises(ValueError):
        versoes.enviar_imagem(api, plano_img, chave)
    arq.write_bytes(b"conteudo")
    assert versoes.enviar_imagem(api, plano_img, chave) == "h1"
    api.subir_imagem.assert_called_once()
    plano_img["conta"] = "act_1"
    with pytest.raises(ValueError):
        versoes.enviar_imagem(api, plano_img)


@pytest.mark.parametrize("mudanca", ["nenhuma", "arquivo", "texto", "status", "destino", "retorno"])
def test_plano_integrado(tmp_path, capsys, mudanca):
    from scripts.ads import versoes
    p = plano_imagem()
    api, docs = cliente(p, imagem=True)
    pub.executar(api, p)
    pub.executar(api, p, confirmar=capsys.readouterr().out.split()[-1])
    del docs["33"]
    api._enviar.reset_mock()
    api.anuncios = lambda *args, **kwargs: []
    arq = tmp_path / "AD172.png"
    arq.write_bytes(b"arquivo aprovado")
    p = {k: v for k, v in p.items() if k not in ("creative_id", "diaria")}
    p.update(campanha_id="11", conjunto_id="22", imagem=str(arq),
             object_story_spec=dict(link_data=dict(link=p["url"], message="legenda original")))
    lote = dict(anuncios=[p])
    original = api.get
    api.get = lambda id, **kw: ({"data":[{"hash":"h1"}]} if id.endswith("/adimages") else original(id, **kw))
    api.subir_imagem = Mock(return_value="h1")

    def criar(conta, nome, expert, object_story_spec):
        assert object_story_spec["link_data"]["image_hash"] == "h1"
        docs["88"]["object_story_spec"].update(deepcopy(object_story_spec))
        if mudanca == "retorno":
            docs["88"]["object_story_spec"]["link_data"]["message"] = "outra"
        return "88"

    api.criar_criativo = Mock(side_effect=criar)
    versoes.executar(api, lote)
    chave = capsys.readouterr().out.split()[-1]
    api.subir_imagem.assert_not_called()
    api.criar_criativo.assert_not_called()
    api._enviar.assert_not_called()
    if mudanca == "arquivo":
        arq.write_bytes(b"novo")
    if mudanca == "texto":
        p["object_story_spec"]["link_data"]["message"] = "nova"
    if mudanca == "status":
        p["status"] = "ACTIVE"
    if mudanca == "destino":
        docs["22"]["daily_budget"] = "1"
    if mudanca != "nenhuma":
        with pytest.raises(ValueError):
            versoes.executar(api, lote, chave)
        api._enviar.assert_not_called()
        if mudanca != "retorno":
            api.subir_imagem.assert_not_called()
        return
    versoes.executar(api, lote, chave)
    api.subir_imagem.assert_called_once_with(p["conta"], arq, dados=b"arquivo aprovado")
    api.criar_criativo.assert_called_once()
    api._enviar.assert_called_once()
    assert docs["33"]["status"] == "PAUSED"


def test_alvo_aceita_padrao_do_meta_para_publico_de_clientes():
    esperado = {"custom_audiences": [{"id": "1"}], "excluded_custom_audiences": [{"id": "2"}], "age_min": 25}
    real = {"custom_audiences": [{"id": "1"}], "excluded_custom_audiences": [{"id": "2"}], "age_min": 25,
            "targeting_relaxation_types": {"lookalike": 0, "custom_audience": 1}}
    pub.conferir_alvo(real, esperado)
    real["targeting_relaxation_types"] = {"lookalike": 1, "custom_audience": 1}
    with pytest.raises(ValueError, match="adicional"):
        pub.conferir_alvo(real, esperado)


def estrutura_fake(modo="ABO"):
    p = plano_imagem()
    api, docs = cliente(p, imagem=True)
    docs["89"] = dict(deepcopy(docs["88"]), id="89")
    docs["89"]["object_story_spec"]["link_data"]["image_hash"] = "outra"
    campos = "anuncio creative_id url usa_comentarios historico_revisao fonte_revisao revisao_criativo reprovacao_resolvida cta_validado"
    a = {k: p.pop(k) for k in campos.split()}
    for k in "conjunto incluir excluir publico_ref diaria diaria_plano".split():
        p.pop(k)
    p.update(modo=modo, total_diario="91.03", total_plano="91.03", revisao_piloto="teste",
             biblioteca={"a": a, "b": dict(a, anuncio="AD172 - novo", creative_id="89")},
             conjuntos=[])
    for i, valor in enumerate(("45.52", "45.51")):
        g = dict(conjunto=["60D", "180D"][i], incluir=[str(i+1)], excluir=["3"],
                 publico_ref="origem", anuncios=["a", "b"])
        if modo == "ABO":
            g.update(diaria=valor, diaria_plano=valor)
        p["conjuntos"].append(g)

    def enviar(path, **dados):
        chave = str(100 + len(docs))
        if path.endswith("/ads"):
            dados["creative"] = {"id": dados["creative"]["creative_id"]}
        docs[chave] = dict(id=chave, account_id=p["conta"][4:], effective_status="PAUSED", **deepcopy(dados))
        return {"id": chave}
    api._enviar = Mock(side_effect=enviar)
    api.adsets = lambda cid, **kw: [d for d in docs.values() if d.get("campaign_id") == cid]
    api.anuncios = lambda sid, **kw: [d for d in docs.values() if d.get("adset_id") == sid]
    api.campanhas = lambda *args: [d for d in docs.values() if "objective" in d]
    return p, api, docs


@pytest.mark.parametrize("modo", ["ABO", "CBO"])
def test_estrutura_multipla(modo, capsys, tmp_path):
    from scripts.ads import estrutura as e
    p, api, docs = estrutura_fake(modo)
    arquivo = tmp_path / "mapa.opml"
    arquivo.write_text('<opml><body><outline text="AD162"><outline text="AD172"/></outline></body></opml>')
    e.executar(api, p, arquivo=arquivo)
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    e.executar(api, p, confirmar=chave, arquivo=arquivo)
    c, = api.campanhas()
    grupos = api.adsets(c["id"])
    assert len(grupos) == 2 and all(len(api.anuncios(g["id"])) == 2 for g in grupos)
    assert sum(int(d.get("daily_budget", 0)) for d in docs.values()) == 9103
    assert ("daily_budget" in c) == (modo == "CBO")
    assert all(d.get("status", "PAUSED") == "PAUSED" for d in docs.values())
    api._enviar.reset_mock()
    e.executar(api, p, c["id"])
    with pytest.raises(ValueError, match="existe"):
        e.executar(api, p)
    p.update(origem=c["id"], nome_origem=c["name"], objetivo_origem=c["objective"],
             campanha=c["name"].replace("[ebook]", "[imagem]"))
    for g, real in zip(p["conjuntos"], grupos):
        g["origem_id"] = real["id"]
    e.executar(api, p)
    p["conjuntos"][1]["incluir"] = ["9"]
    with pytest.raises(ValueError, match="Público"):
        e.executar(api, p)
    api._enviar.assert_not_called()


def test_estrutura_retomada(capsys):
    from scripts.ads import estrutura as e
    p, api, docs = estrutura_fake()
    e.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    enviar = api._enviar.side_effect
    def timeout(path, **dados):
        resp = enviar(path, **dados)
        if dados["name"] == "180D":
            raise TimeoutError
        return resp
    api._enviar.side_effect = timeout
    with pytest.raises(TimeoutError):
        e.executar(api, p, confirmar=chave)
    cid = api.campanhas()[0]["id"]
    api._enviar.side_effect = enviar
    api._enviar.reset_mock()
    with pytest.raises(ValueError, match="alterada"):
        e.executar(api, p, cid, chave)
    e.executar(api, p, cid)
    nova = capsys.readouterr().out.split()[-1]
    e.executar(api, p, cid, nova)
    assert api._enviar.call_count == 2
    assert all(call.args[0].endswith("/ads") for call in api._enviar.call_args_list)


def test_estrutura_bloqueios(tmp_path, capsys):
    from scripts.ads import estrutura as e
    p, api, docs = estrutura_fake()
    arq = tmp_path / "mapa.txt"
    arq.write_text("AD162 AD172 AD173")
    with pytest.raises(ValueError, match="mapa"):
        e.executar(api, p, arquivo=arq)
    e.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    docs["88"]["object_story_spec"]["link_data"]["message"] = "alterada"
    with pytest.raises(ValueError, match="alterada"):
        e.executar(api, p, confirmar=chave)
    for g in p["conjuntos"]:
        g.update(diaria="91.03", diaria_plano="91.03")
    with pytest.raises(ValueError, match="Soma ABO"):
        e.executar(api, p)
    p["modo"] = "CBO"
    with pytest.raises(ValueError, match="CBO"):
        e.executar(api, p)
    api._enviar.assert_not_called()


def test_inventario_sem_aceite_e_capacidade(tmp_path, capsys):
    from scripts.ads import estrutura as e
    p, api, docs = estrutura_fake("CBO")
    p.update(limite_pagina=10, em_uso=7, fonte_limite="painel simulado")
    with pytest.raises(ValueError, match="excede"):
        e.executar(api, p)
    api._enviar.assert_not_called()
    p["em_uso"] = 6
    e.executar(api, p)
    e.executar(api, p, confirmar=capsys.readouterr().out.split()[-1])
    api._enviar.reset_mock()
    mapa = tmp_path / "mapa.txt"
    mapa.write_text("AD162 AD173")
    p.update(origem=api.campanhas()[0]["id"], nome_origem=p["campanha"])
    docs["88"]["object_story_spec"]["link_data"]["message"] = "Texto original"
    dados = e.inventario(api, p, mapa)
    assert dados["faltam"] == ["AD173"] and dados["fora_do_mapa"] == ["AD172"]
    assert dados["referencias"]["88"]["texto"] == "Texto original"
    assert len(dados["biblioteca"]) == 4
    assert not any(a["cta_validado"] for a in dados["biblioteca"].values())
    api._enviar.assert_not_called()


def test_estrutura_verba_mudou_entre_conjuntos(capsys):
    from scripts.ads import estrutura as e
    p, api, docs = estrutura_fake()
    e.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    enviar = api._enviar.side_effect

    def concorrente(path, **dados):
        resposta = enviar(path, **dados)
        if dados["name"] == "AD172 - novo":
            docs[dados["adset_id"]]["daily_budget"] = "9103"
        return resposta

    api._enviar.side_effect = concorrente
    with pytest.raises(ValueError, match="verba"):
        e.executar(api, p, confirmar=chave)
    assert len(api.adsets(api.campanhas()[0]["id"])) == 1


def _api_conjunto(p):
    api = Meta("offline")
    conta = p["conta"][4:]
    docs = {"11": dict(id="11", account_id=conta, name=p["campanha"], status="PAUSED", objective="OUTCOME_TRAFFIC")}
    api.get = lambda id, **kw: deepcopy(docs[id])
    api.adsets = lambda *a, **kw: [{"id": "22", "name": "00 - outro", "status": "PAUSED"}]

    def enviar(path, **dados):
        docs["44"] = dict(id="44", account_id=conta, effective_status="PAUSED", **deepcopy(dados))
        return {"id": "44"}

    api._enviar = Mock(side_effect=enviar)
    return api, docs


def test_novo_conjunto_pausado_em_campanha_de_trafego(capsys):
    p = plano_imagem()
    p["conjunto"] = "01 - Envolvimento 180D"
    api, docs = _api_conjunto(p)
    pub.novo_conjunto(api, p, "11")
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    with pytest.raises(ValueError, match="alterada"):
        pub.novo_conjunto(api, p, "11", "errada")
    assert pub.novo_conjunto(api, p, "11", chave) == "44"
    assert docs["44"]["status"] == "PAUSED" and docs["44"]["campaign_id"] == "11"
    assert docs["44"]["optimization_goal"] == "LANDING_PAGE_VIEWS" and "promoted_object" not in docs["44"]


@pytest.mark.parametrize("erro", ["campanha_ativa", "nome_repetido", "cbo", "video", "conjunto_ativo", "nome_campanha"])
def test_novo_conjunto_bloqueia(erro):
    p = plano_imagem()
    p["conjunto"] = "01 - Envolvimento 180D"
    api, docs = _api_conjunto(p)
    if erro == "campanha_ativa":
        docs["11"]["status"] = "ACTIVE"
    elif erro == "nome_repetido":
        p["conjunto"] = "00 - outro"
    elif erro == "cbo":
        docs["11"]["daily_budget"] = "5000"
    elif erro == "video":
        p["formato"] = "video"
        p["posicionamento"] = "reels"
        p["campanha"] = p["campanha"].replace("[tráfego]", "[reels]")
    elif erro == "conjunto_ativo":
        api.adsets = lambda *a, **kw: [{"id": "22", "name": "00 - outro", "status": "ACTIVE"}]
    else:
        docs["11"]["name"] = "outra campanha"
    with pytest.raises(ValueError):
        pub.novo_conjunto(api, p, "11")
    api._enviar.assert_not_called()


def _lote():
    from scripts.ads import padroes as PP
    conta = PP.META_EXPERTS["mateus"]["conta"]
    pixel = PP.META_EXPERTS["mateus"]["pixel_id"]
    fim = (datetime.now(pub.BR) + timedelta(days=20)).isoformat()
    docs = {"11": dict(id="11", account_id=conta[4:], name="[MA][pré-qualificação][frio][tráfego][imagem][PI-JAN-27][18.12.26]",
                       status="PAUSED", objective="OUTCOME_TRAFFIC"),
            "22": dict(id="22", account_id=conta[4:], campaign_id="11", name="00 - teste", status="PAUSED",
                       optimization_goal="LANDING_PAGE_VIEWS", destination_type="WEBSITE", daily_budget="10000", end_time=fim)}
    for i in ("33", "34"):
        docs[i] = dict(id=i, account_id=conta[4:], adset_id="22", name=f"AD{i} - teste", status="PAUSED", effective_status="PAUSED",
                       tracking_specs=[{"action.type": ["offsite_conversion"], "fb_pixel": [pixel]}], creative={"id": "9", "url_tags": pub.P.UTM_META, "object_story_spec": {
                           "page_id": PP.META_EXPERTS["mateus"]["page_id"],
                           "link_data": {"image_hash":"h", "link":"https://example.org/",
                               "call_to_action":{"type":"LEARN_MORE","value":{"link":"https://example.org/"}}}}})
    plano_l = dict(conta=conta, lancamento="PI-JAN-27", autorizacao="Michel autorizou a ativação em 18/12/26",
                   autorizar_ativacao=True, revisao_humana="teste", rotulos_conferidos=True,
                   ativo_atual=0, plano_diario=100, total_aprovado=100,
                   campanhas=[dict(modo="ABO", campanha_id="11", campanha=docs["11"]["name"],
                                   conjuntos=[dict(conjunto_id="22", conjunto="00 - teste", diaria=100, anuncios=2)])])
    api = Meta("offline")
    api.get = lambda id, **kw: deepcopy(docs[id])
    api.adsets = lambda cid, **kw: [deepcopy(docs["22"])]
    api.anuncios = lambda sid, **kw: [deepcopy(docs["33"]), deepcopy(docs["34"])]

    def enviar(path, **dados):
        docs[path].update(dados)
        return {"success": True}

    api._enviar = Mock(side_effect=enviar)
    return api, docs, plano_l


def test_ativar_lote_previa_e_ordem(capsys):
    api, docs, p = _lote()
    pub.ativar_lote(api, p)
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    with pytest.raises(ValueError, match="alterada"):
        pub.ativar_lote(api, p, "errada")
    pub.ativar_lote(api, p, chave)
    ordem = [call.args[0] for call in api._enviar.call_args_list]
    assert ordem == ["33", "34", "22", "11"]
    assert all(docs[i]["status"] == "ACTIVE" for i in ("11", "22", "33", "34"))


@pytest.mark.parametrize("erro", ["revisao", "reprovado", "verba", "qtd", "pixel", "sem_autorizacao", "campanha_ativa", "nome"])
def test_ativar_lote_bloqueia(capsys, erro):
    api, docs, p = _lote()
    if erro == "revisao":
        docs["34"]["effective_status"] = "PENDING_REVIEW"
        p["aguardar_todos"] = True
        with pytest.raises(ValueError, match="Revisão pendente"):
            pub.ativar_lote(api, p)
        api._enviar.assert_not_called()
        return
    if erro == "reprovado":
        docs["34"]["ad_review_feedback"] = {"global": {"x": "y"}}
    elif erro == "verba":
        p["campanhas"][0]["conjuntos"][0]["diaria"] = 90
    elif erro == "qtd":
        p["campanhas"][0]["conjuntos"][0]["anuncios"] = 3
    elif erro == "pixel":
        docs["33"]["tracking_specs"] = []
    elif erro == "sem_autorizacao":
        p["autorizacao"] = ""
        pub.ativar_lote(api, p)
        chave = capsys.readouterr().out.split()[-1]
        with pytest.raises(ValueError, match="aceite"):
            pub.ativar_lote(api, p, chave)
        api._enviar.assert_not_called()
        return
    elif erro == "campanha_ativa":
        docs["11"]["status"] = "ACTIVE"
    else:
        docs["11"]["name"] = "outra"
    with pytest.raises(ValueError):
        pub.ativar_lote(api, p)
    api._enviar.assert_not_called()


def test_padrao_cbo_sem_tag_e_excecao_abo(capsys):
    p = plano_imagem()
    p.pop("modo")
    p.pop("autorizacao_abo")
    api, docs = cliente(p, imagem=True)
    pub.executar(api, p)
    pub.executar(api, p, confirmar=capsys.readouterr().out.split()[-1])
    assert docs["11"]["daily_budget"] == "10000" and "daily_budget" not in docs["22"]
    with pytest.raises(ValueError, match="tag"):
        pub.montar(dict(p, campanha=p["campanha"].replace("[ebook]", "[CBO]")))
    with pytest.raises(ValueError, match="ABO"):
        pub.montar(dict(p, modo="ABO"))


def test_ativacao_mista_e_impacto(capsys):
    api, d, p = _lote()
    p.update(ativo_atual="4334.98", plano_diario=4335, total_aprovado="576.55", excedente_aprovado="teste")
    p["campanhas"][0]["conjuntos"][0]["diaria"] = "485.52"
    d["22"]["daily_budget"] = "48552"
    d["12"] = dict(d["11"], id="12", name=d["11"]["name"].replace("frio", "quente"), daily_budget="9103")
    grupos = []
    for sid, aid in [("23", "35"), ("24", "36")]:
        d[sid] = dict(d["22"], id=sid, name=sid, campaign_id="12")
        d[sid].pop("daily_budget")
        d[aid] = dict(d["33"], id=aid, adset_id=sid)
        grupos.append(dict(conjunto_id=sid, conjunto=sid, anuncios=1))
    p["campanhas"].append(dict(campanha_id="12", campanha=d["12"]["name"], diaria="91.03", conjuntos=grupos))
    api.adsets = lambda cid, **kw: [deepcopy(g) for g in d.values() if g.get("campaign_id") == cid]
    api.anuncios = lambda sid, **kw: [deepcopy(a) for a in d.values() if a.get("adset_id") == sid]
    pub.ativar_lote(api, p)
    out = capsys.readouterr().out
    assert "576.55" in out and "4911.53" in out and "+576.53" in out
    chave = out.split()[-1]
    d["24"]["daily_budget"] = "1000"
    with pytest.raises(ValueError, match="duplicada"):
        pub.ativar_lote(api, p, chave)
    d["24"].pop("daily_budget")
    api._enviar.assert_not_called()
    pub.ativar_lote(api, p, chave)
    assert [x.args[0] for x in api._enviar.call_args_list][-2:] == ["11", "12"]


@pytest.mark.parametrize("mudanca", ["peca", "feedback", "revisao", "cta", "utm", "sem_aceite"])
def test_monitor_e_vinculo_com_previa(capsys, mudanca):
    api, d, p = _lote()
    pub.ativar_lote(api, p)
    chave = capsys.readouterr().out.split()[-1]
    a = d["34"]
    if mudanca == "peca":
        a["creative"]["id"] = "111"
    elif mudanca == "feedback":
        a["ad_review_feedback"] = {"global": "restrição"}
    elif mudanca == "revisao":
        a["effective_status"] = "PENDING_REVIEW"
    elif mudanca == "cta":
        a["creative"]["object_story_spec"]["link_data"]["call_to_action"] = {}
    elif mudanca == "utm":
        a["creative"]["url_tags"] = ""
    else:
        p["autorizar_ativacao"] = False
    if mudanca == "revisao":
        pub.ativar_lote(api, p, chave)
        assert d["34"]["status"] == "ACTIVE"
        return
    if mudanca not in ("peca", "sem_aceite"):
        assert pub.monitorar(api, dict(p, autorizacao="")) == ["34"]
    with pytest.raises(ValueError):
        pub.ativar_lote(api, p, chave)
    api._enviar.assert_not_called()


def test_revisao_reaberta_bloqueia_se_exigido(capsys):
    api, d, p = _lote()
    p["aguardar_todos"] = True
    pub.ativar_lote(api, p)
    chave = capsys.readouterr().out.split()[-1]
    enviar = api._enviar.side_effect
    def reabrir(chave, **dados):
        d["33"]["effective_status"] = "PENDING_REVIEW"
        return enviar(chave, **dados)
    api._enviar.side_effect = reabrir
    with pytest.raises(ValueError, match="Revisão pendente"):
        pub.ativar_lote(api, p, chave)
    assert d["11"]["status"] == "PAUSED"


def test_historico_nao_e_booleano():
    p = plano_imagem()
    api, docs = cliente(p, imagem=True)
    for estado in ["", "pendente", "corrigida"]:
        with pytest.raises(ValueError):
            pub.executar(api, dict(p, historico_revisao=estado))
    api._enviar.assert_not_called()


@pytest.mark.parametrize("acao", ["renomear", "arquivar", "excluir", "substituir"])
def test_manutencao(acao, capsys):
    from scripts.ads import manutencao
    api, docs, lote = _lote()
    docs["10"] = dict(docs["11"], id="10", name=docs["11"]["name"].replace("[imagem]", "[anterior]"))
    p = dict(acao=acao, tipo="campanha", conta=lote["conta"], lancamento=lote["lancamento"], id="10",
             nome=docs["10"]["name"], novo_nome=docs["10"]["name"].replace("[anterior]", "[nova]"),
             autorizacao="teste", acao_autorizada=acao, substituta=lote)
    if acao == "renomear":
        docs["10"]["status"] = "ACTIVE"
    api.campanhas = lambda *a: [docs["11"], docs["10"]]
    docs["10/insights"] = {"data": [{"spend": "1.00"}]}
    if acao == "excluir":
        with pytest.raises(ValueError, match="Gasto"):
            manutencao.executar(api, p)
    docs["10/insights"] = {"data": []}
    manutencao.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    api._enviar.assert_not_called()
    manutencao.executar(api, p, chave)
    api._enviar.assert_called_once()
    assert docs["11"]["status"] == "PAUSED"
    if acao == "renomear":
        assert docs["10"]["name"] == p["novo_nome"]
        assert docs["10"]["status"] == "ACTIVE"
    else:
        assert docs["10"]["status"] == manutencao.STATUS[acao]


def test_manutencao_impede_atalho():
    api = Meta("offline")
    for dados in ({"status":"DELETED"}, {"status":"ARCHIVED"}, {"name":"novo"}):
        with pytest.raises(ValueError):
            api.post("10", **dados)


def test_historico_filtra_id(capsys):
    from scripts.ads import manutencao
    api, d, p = _lote()
    api.listar = Mock(return_value=[dict(event_time="antes", event_type="evento1", object_id="11"),
                                    dict(event_time="depois", event_type="evento2", object_id="12")])
    d["11"]["status"] = "ACTIVE"
    manutencao.executar(api, dict(acao="historico", tipo="campanha", id="11", nome=d["11"]["name"],
                                conta=p["conta"], lancamento=p["lancamento"]))
    saida = capsys.readouterr().out
    assert "evento1" in saida and "evento2" not in saida
    api._enviar.assert_not_called()


def test_previa_antes_do_aceite(capsys):
    api, d, p = _lote()
    antes = dict(p, autorizar_ativacao=False, autorizacao="", revisao_humana="", rotulos_conferidos=False)
    pub.ativar_lote(api, antes)
    chave = capsys.readouterr().out.split()[-1]
    api._enviar.assert_not_called()
    pub.ativar_lote(api, p, chave)
    assert d["11"]["status"] == "ACTIVE"


@pytest.mark.parametrize("status", ["PENDING_REVIEW", "IN_PROCESS"])
def test_ativar_tambem_pendentes(capsys, status):
    api, docs, p = _lote()
    docs["34"]["effective_status"] = status
    pub.ativar_lote(api, p)
    texto = capsys.readouterr().out
    assert "Entrega depende da Meta 34" in texto and "Acréscimo 100.00" in texto
    chave = texto.split()[-1]
    api._enviar.assert_not_called()
    pub.ativar_lote(api, p, chave)
    assert [call.args[0] for call in api._enviar.call_args_list] == ["33", "34", "22", "11"]
    assert docs["34"]["status"] == "ACTIVE" and docs["34"]["effective_status"] == status
    assert pub.monitorar(api, p) == ["34"]


def test_revisao_concluida_entre_previa_e_envio(capsys):
    api, d, p = _lote()
    d["34"]["effective_status"] = "PENDING_REVIEW"
    pub.ativar_lote(api, p)
    chave = capsys.readouterr().out.split()[-1]
    d["34"]["effective_status"] = "PAUSED"
    pub.ativar_lote(api, p, chave)
    assert d["11"]["status"] == "ACTIVE"


def test_reprovacao_durante_envio_bloqueia_campanha(capsys):
    api, d, p = _lote()
    d["34"]["effective_status"] = "PENDING_REVIEW"
    pub.ativar_lote(api, p)
    chave = capsys.readouterr().out.split()[-1]
    enviar = api._enviar.side_effect

    def reprovar(chave, **dados):
        d["34"]["effective_status"] = "DISAPPROVED"
        return enviar(chave, **dados)

    api._enviar.side_effect = reprovar
    with pytest.raises(ValueError, match="AD34.*revisão Meta"):
        pub.ativar_lote(api, p, chave)
    assert d["11"]["status"] == "PAUSED"


def individual():
    api, d, lote = _lote()
    d["11"]["status"] = d["22"]["status"] = "ACTIVE"
    d["33"].update(campaign_id="11", effective_status="PENDING_REVIEW")
    p = dict(acao="ativar", tipo="anuncio", id="33", campanha_id="11", conjunto_id="22",
             conta=lote["conta"], lancamento=lote["lancamento"], nome=d["33"]["name"],
             campanha=d["11"]["name"], conjunto=d["22"]["name"], creative_id="9", url="https://example.org/",
             acao_autorizada="ativar", autorizacao="teste", revisao_humana="teste", rotulos_conferidos=True)
    return api, d, p


@pytest.mark.parametrize("cbo", [True, False])
def test_individual_idempotente(capsys, cbo):
    from scripts.ads import manutencao as m
    api, d, p = individual()
    if cbo:
        d["11"]["daily_budget"] = d["22"].pop("daily_budget")
    antes = deepcopy(d)
    m.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    api._enviar.assert_not_called()
    m.executar(api, p, chave)
    m.executar(api, p, chave)
    api._enviar.assert_called_once_with("33", status="ACTIVE")
    assert d["33"]["status"] == "ACTIVE"
    assert all(d[k] == antes[k] for k in ("11", "22", "34"))


@pytest.mark.parametrize("erro", ["campanha", "conjunto", "id", "reprovado", "verba", "aceite", "url", "criativo", "pixel", "rotulos"])
def test_individual_bloqueia(capsys, erro):
    from scripts.ads import manutencao as m
    api, d, p = individual()
    m.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    if erro == "campanha":
        d["11"]["status"] = "PAUSED"
    elif erro == "conjunto":
        d["22"]["status"] = "PAUSED"
    elif erro == "id":
        d["33"]["adset_id"] = "99"
    elif erro == "reprovado":
        d["33"]["effective_status"] = "DISAPPROVED"
    elif erro == "verba":
        d["22"]["daily_budget"] = "10100"
    elif erro == "aceite":
        p["autorizacao"] = ""
    elif erro == "url":
        p["url"] = "https://example.org/outra"
    elif erro == "criativo":
        d["33"]["creative"]["id"] = "42"
    elif erro == "pixel":
        d["33"]["tracking_specs"] = []
    else:
        p["rotulos_conferidos"] = False
    with pytest.raises(ValueError):
        m.executar(api, p, chave)
    api._enviar.assert_not_called()


def test_ampliar_cbo_ativa_sem_interromper(capsys):
    from scripts.ads import estrutura as e
    p, api, docs = estrutura_fake("CBO")
    segundo = p["conjuntos"].pop()
    e.executar(api, p)
    e.executar(api, p, confirmar=capsys.readouterr().out.split()[-1])
    campanha, = api.campanhas()
    cid = campanha["id"]
    primeiro, = api.adsets(cid)
    for obj in (campanha, primeiro, *api.anuncios(primeiro["id"])):
        obj["status"] = "ACTIVE"
    docs["900"] = dict(campanha, id="900", name="origem", daily_budget="10000")
    docs["901"] = dict(primeiro, id="901", campaign_id="900")
    docs["902"] = dict(primeiro, id="902", campaign_id="900", name=segundo["conjunto"],
                       targeting={"custom_audiences": [{"id": "2"}]})
    p.update(origem="900", nome_origem="origem", objetivo_origem=campanha["objective"])
    segundo["origem_id"] = "902"
    antes = deepcopy(docs)
    api._enviar.reset_mock()
    p["conjuntos"] = [segundo]
    e.executar(api, p, cid)
    chave = capsys.readouterr().out.split()[-1]
    primeiro["status"] = "PAUSED"
    with pytest.raises(ValueError, match="alterada"):
        e.executar(api, p, cid, chave)
    primeiro["status"] = "ACTIVE"
    api._enviar.assert_not_called()
    e.executar(api, p, cid, chave)
    assert all(docs[k] == v for k, v in antes.items())
    assert [c.args[0].split("/")[-1] for c in api._enviar.call_args_list] == ["adsets", "ads", "ads"]
    assert all(docs[k]["status"] == "PAUSED" for k in docs.keys() - antes.keys())
    api._enviar.reset_mock()
    e.executar(api, p, cid)
    api._enviar.assert_not_called()


def ampliacao_cbo():
    api, docs, p = _lote()
    docs["11"].update(status="ACTIVE", daily_budget="48552")
    docs["22"].pop("daily_budget")
    docs["23"] = dict(docs["22"], id="23", name="1%", status="ACTIVE")
    docs["34"]["effective_status"] = "PENDING_REVIEW"
    api.adsets = lambda cid, **kw: [deepcopy(docs[k]) for k in ("22", "23")]
    item = p["campanhas"][0]
    item.update(modo="CBO", diaria=485.52, campanha_ativa=True)
    item["conjuntos"][0].pop("diaria")
    p.update(total_aprovado=0, ativo_atual=4911.53, plano_diario=4911.53)
    return api, docs, p


def test_ativar_apenas_novo_publico(capsys):
    api, docs, p = ampliacao_cbo()
    antes = deepcopy(docs)
    pub.ativar_lote(api, p)
    previa = capsys.readouterr().out
    assert "Acréscimo 0.00 Projeção 4911.53" in previa
    api._enviar.assert_not_called()
    pub.ativar_lote(api, p, previa.split()[-1])
    assert [c.args[0] for c in api._enviar.call_args_list] == ["33", "34", "22"]
    assert all(docs[k] == antes[k] for k in ("11", "23"))


@pytest.mark.parametrize("erro", ["status", "base", "verba", "alvo", "aceite", "reprovado"])
def test_ampliacao_bloqueia_divergencia(erro, capsys):
    api, docs, p = ampliacao_cbo()
    pub.ativar_lote(api, p)
    chave = capsys.readouterr().out.split()[-1]
    if erro == "status":
        docs["11"]["status"] = "PAUSED"
    elif erro == "base":
        p["ativo_atual"] = 100
    elif erro == "verba":
        docs["11"]["daily_budget"] = "50000"
    elif erro == "alvo":
        p["campanhas"][0]["conjuntos"] = []
    elif erro == "aceite":
        p["autorizar_ativacao"] = False
    else:
        docs["34"]["effective_status"] = "DISAPPROVED"
    with pytest.raises(ValueError):
        pub.ativar_lote(api, p, chave)
    api._enviar.assert_not_called()


def test_versoes_memo_so_dentro_da_execucao(monkeypatch):
    from scripts.ads import versoes
    class Api:
        pass
    api, chamadas = Api(), []
    ler = lambda: chamadas.append(1) or {"videos": [1]}
    # Sem execução em curso não há cache.
    versoes.memo(api, ("k",), ler); versoes.memo(api, ("k",), ler)
    assert len(chamadas) == 2
    api._memo_versoes = {}
    primeiro = versoes.memo(api, ("k",), ler)
    primeiro["videos"].append(2)
    assert versoes.memo(api, ("k",), ler) == {"videos": [1]} and len(chamadas) == 3
    # A evidência de vídeo é calculada uma vez por vídeo na execução.
    evid = []
    monkeypatch.setattr(versoes, "_evidencia_video", lambda a, v: evid.append(v) or (10, (1, 1), b"x"))
    assert versoes.evidencia_video(api, "5") == versoes.evidencia_video(api, "5") and evid == ["5"]
    api._memo_versoes = None
    versoes.evidencia_video(api, "5")
    assert evid == ["5", "5"]

def lote_replica(capsys):
    p, api, docs = piloto(capsys)
    docs["40"] = dict(docs.pop("33"), id="40")
    api.anuncios = lambda sid, **kw: [deepcopy(a) for a in docs.values() if a.get("adset_id") == sid]
    itens = []
    for sid in ("23", "24"):
        docs[sid] = dict(docs["22"], id=sid, name="08 - " + sid)
        itens.append(dict(p, campanha_id="11", origem_id="22", conjunto_id=sid, conjunto=docs[sid]["name"]))
    enviar = api._enviar.side_effect

    def criar(path, **dados):
        resp = enviar(path, **dados)
        aid = "5" + dados["adset_id"]
        docs[aid] = docs.pop("33")
        docs[aid]["id"] = resp["id"] = aid
        return resp

    api._enviar.side_effect = criar
    return api, docs, dict(anuncios=itens, revisao_piloto="00 revisado")


def test_replica_retomada_cache_e_preservacao(capsys):
    from scripts.ads import replicar
    api, docs, plano = lote_replica(capsys)
    api.get = Mock(wraps=api.get)
    antes = deepcopy(docs)
    chave = replicar.executar(api, plano)
    api._enviar.assert_not_called()
    assert sum(c.args == ("88",) for c in api.get.call_args_list) == 1
    replicar.executar(api, plano, chave)
    assert api._enviar.call_count == 2
    assert all(docs[k] == v for k, v in antes.items())
    assert all(docs[i]["status"] == "PAUSED" for i in ("523", "524"))
    docs["523"]["status"] = "ACTIVE"
    nova = replicar.executar(api, plano)
    assert nova != chave
    replicar.executar(api, plano, nova)
    assert api._enviar.call_count == 2 and docs["523"]["status"] == "ACTIVE"


@pytest.mark.parametrize("erro", ["criativo", "nome", "codigo", "revisao", "origem", "duplicata", "verba", "pixel"])
def test_replica_recusa_conflito(capsys, erro):
    from scripts.ads import replicar
    api, docs, plano = lote_replica(capsys)
    p = plano["anuncios"][1]
    if erro in ("criativo", "nome", "codigo", "pixel"):
        a = docs["60"] = deepcopy(docs["40"])
        a.update(id="60", adset_id="24")
        if erro == "criativo":
            a["creative"]["id"] = "99"
        elif erro == "nome":
            a["name"] = "AD777 - outro"
        elif erro == "codigo":
            a.update(name="AD0348 - outro", creative={"id": "99"})
        else:
            a["tracking_specs"] = []
    elif erro == "revisao":
        p["revisao_criativo"] = ""
    elif erro == "origem":
        docs["22"]["campaign_id"] = "12"
    elif erro == "duplicata":
        plano["anuncios"].append(p)
    else:
        p["daily_budget"] = 20
    with pytest.raises(ValueError):
        replicar.executar(api, plano)
    api._enviar.assert_not_called()
    assert getattr(api, "_memo_versoes", None) is None


@pytest.mark.parametrize("modo", ["verba", "aceito", "incerto"])
def test_replica_interrupcao(capsys, modo):
    import requests
    from scripts.ads import replicar
    api, docs, plano = lote_replica(capsys)
    chave = replicar.executar(api, plano)
    enviar = api._enviar.side_effect

    def rede(path, **dados):
        if modo == "incerto":
            raise requests.Timeout()
        resp = enviar(path, **dados)
        if modo == "aceito":
            raise requests.Timeout()
        docs["11"]["daily_budget"] = "999"
        return resp

    api._enviar.side_effect = rede
    if modo == "aceito":
        replicar.executar(api, plano, chave)
        assert api._enviar.call_count == 2
    else:
        with pytest.raises(ValueError, match="alterada|incerto"):
            replicar.executar(api, plano, chave)
        api._enviar.assert_called_once()
        if modo == "verba":
            api._enviar.side_effect = enviar
            nova = replicar.executar(api, plano)
            replicar.executar(api, plano, nova)
            assert api._enviar.call_count == 2


@pytest.mark.parametrize("uso", ["{}", "invalido", '{"call_count":80}', '{"call_count":100}'])
def test_replica_espera_limitada(monkeypatch, uso):
    from scripts.ads import replicar
    resposta = Mock(status_code=200, headers={"x-app-usage": uso})
    resposta.json.return_value = {"id": "1"}
    http = Mock(return_value=resposta)
    monkeypatch.setattr(replicar.meta, "_http", http)
    api = replicar.MetaReplicacao("offline")
    with pytest.raises(ValueError, match="Espera encerrada"):
        replicar.consultar(lambda: api.get("1"))
    assert http.call_count == 13
    resposta.headers["x-app-usage"] = '{"call_count":79}'
    assert api.get("1")["id"] == "1"


@pytest.mark.parametrize("interromper", [False, True])
def test_replica_325_com_retomada(capsys, interromper):
    from collections import Counter
    from scripts.ads import replicar
    api, docs, plano = lote_replica(capsys)
    modelo = plano["anuncios"][0]
    itens = plano["anuncios"] = []
    origem = docs.pop("40")
    for i in range(13):
        cr, aid = str(700 + i), str(800 + i)
        docs[cr] = dict(docs["88"], id=cr)
        nome = f"AD{i:03} - teste"
        docs[aid] = dict(origem, id=aid, creative={"id": cr}, name=nome)
        for j in range(25):
            sid = str(100 + j)
            docs[sid] = dict(docs["23"], id=sid, name=f"Destino {j}")
            itens.append(dict(modelo, conjunto_id=sid, conjunto=docs[sid]["name"], anuncio=nome, creative_id=cr))
    eventos = []

    def expandir(sid, *, fields):
        eventos.append(("GET", sid))
        assert "ads.limit(" in fields
        ads = [deepcopy(a) for a in docs.values() if a.get("adset_id") == sid]
        obj = deepcopy(docs[sid])
        if sid == "22":
            assert "creative{" + pub.CRIATIVO + "}" in fields
            for ad in ads:
                ad["creative"] = deepcopy(docs[ad["creative"]["id"]])
        else:
            assert "creative{id}" in fields and "campaign{" in fields
            obj["campaign"] = deepcopy(docs["11"])
        return dict(obj, ads={"data": ads})

    api.get = Mock(side_effect=expandir)
    api.anuncios = Mock(side_effect=AssertionError("Listagem redundante"))

    def criar(path, **dados):
        eventos.append(("POST", dados["adset_id"]))
        aid = str(1000 + api._enviar.call_count)
        dados["creative"] = {"id": dados["creative"]["creative_id"]}
        docs[aid] = dict(dados, id=aid, effective_status="PAUSED", account_id=origem["account_id"])
        if interromper and api._enviar.call_count == 101:
            raise RuntimeError("interrupção simulada")
        return {"id": aid}

    api._enviar.side_effect = criar
    chave = replicar.executar(api, plano)
    assert api.get.call_count == 26
    if not interromper:
        eventos.clear()
        api.get.reset_mock()
        replicar.executar(api, plano, chave)
        assert api.get.call_count == 51
        assert eventos[26:] == [(op, str(sid)) for sid in range(100, 125)
                                for op in ["POST"] * 13 + ["GET"]]
        assert api._enviar.call_count == 325
        return
    with pytest.raises(RuntimeError, match="simulada"):
        replicar.executar(api, plano, chave)
    assert api._memo_versoes is None
    nova = replicar.executar(api, plano)
    assert nova != chave
    api.get.reset_mock()
    eventos.clear()
    replicar.executar(api, plano, nova)
    leituras = Counter(c.args[0] for c in api.get.call_args_list)
    assert leituras["22"] == 1
    # 7 destinos completos, outros 18 conferidos uma vez após o último POST.
    assert sum(leituras.values()) == 1 + 25 + 18
    assert eventos[26:] == [(op, str(sid)) for sid in range(107, 125)
                            for op in ["POST"] * (3 if sid == 107 else 13) + ["GET"]]
    assert api._enviar.call_count == 325
    assert "Conferidos 325 criados PAUSED 224 preservados 101" in capsys.readouterr().out


def configurar_pbc(p, docs, formato):
    e = pub.P.META_EXPERTS["felipe"]
    data = datetime.fromisoformat(p["inicio"]).strftime("%d.%m.%y")
    tag = {"imagem_alcance": "[imagem]", "reels": "[reels]", "video": ""}[formato]
    p.update(lancamento="PBC-JAN-27", conta=e["conta"],
             campanha=f"[MA][pré-qualificação][quente]{tag}[PBC-JAN-27][{data}]",
             formato="imagem_alcance" if formato == "imagem_alcance" else "video",
             posicionamento="reels" if formato == "reels" else "feed")
    for cr in docs.values():
        cr["account_id"] = e["conta"][4:]
        oss = cr["object_story_spec"]
        oss.update(page_id=e["page_id"], instagram_user_id=e["instagram_user_id"])
        if formato != "imagem_alcance":
            oss["video_data"] = dict(video_id="5", call_to_action=oss.pop("link_data")["call_to_action"])
    return e


@pytest.mark.parametrize("modo", ["ABO", "CBO"])
@pytest.mark.parametrize("formato", ["imagem_alcance", "video", "reels"])
def test_pbc_piloto_e_estrutura(modo, formato, capsys):
    from scripts.ads import estrutura
    for multi in (False, True):
        if multi:
            p, api, docs = estrutura_fake(modo)
            if modo == "ABO":
                p.update(total_diario="12.92", total_plano="12.92")
                for g in p["conjuntos"]:
                    g.update(diaria="6.46", diaria_plano="6.46")
        else:
            p = dict(plano_imagem(), modo=modo)
            api, docs = cliente(p, imagem=True)
        e = configurar_pbc(p, docs, formato)
        executar = estrutura.executar if multi else pub.executar
        executar(api, p)
        previa = capsys.readouterr().out
        assert all(str(e[k]) in previa for k in ("conta", "page_id", "instagram_user_id", "pixel_id"))
        api._enviar.assert_not_called()
        executar(api, p, confirmar=previa.split()[-1])
        c, = [d for d in docs.values() if "objective" in d]
        grupos = [d for d in docs.values() if "optimization_goal" in d]
        assert len(grupos) == (2 if multi else 1)
        assert ("daily_budget" in c) == (modo == "CBO")
        for g in grupos:
            if formato == "imagem_alcance":
                assert c["objective"] == "OUTCOME_AWARENESS" and g["optimization_goal"] == "REACH"
                assert g["targeting"]["facebook_positions"] == ["feed"]
                assert g["targeting"]["instagram_positions"] == ["stream"]
            else:
                assert g["optimization_goal"] == "THRUPLAY"
                assert g["promoted_object"]["page_id"] == e["page_id"]
        assert all(d.get("status", "PAUSED") == "PAUSED" for d in docs.values())


@pytest.mark.parametrize("erro", ["tag", "reels", "instagram", "conta"])
def test_pbc_alcance_recusa_divergencia(erro):
    p = plano_imagem()
    api, docs = cliente(p, imagem=True)
    configurar_pbc(p, docs, "imagem_alcance")
    if erro == "tag":
        p["campanha"] = p["campanha"].replace("[imagem]", "[imagem][alcance]")
    elif erro == "reels":
        p["posicionamento"] = "reels"
    elif erro == "instagram":
        docs["88"]["object_story_spec"]["instagram_user_id"] = "99"
    else:
        p["conta"] = pub.P.META_EXPERTS["mateus"]["conta"]
    with pytest.raises(ValueError):
        pub.executar(api, p)
    api._enviar.assert_not_called()


def test_renomear_pbc_previa(capsys):
    from scripts.ads import manutencao
    p = plano_imagem()
    api, docs = cliente(p, imagem=True)
    configurar_pbc(p, docs, "imagem_alcance")
    docs["11"] = dict(id="11", name=p["campanha"], account_id=p["conta"][4:], status="PAUSED")
    docs["33"] = dict(id="33", name="AD021 - antigo", campaign_id="11", adset_id="22",
                      account_id=p["conta"][4:], status="PAUSED")
    manutencao.executar(api, dict(acao="renomear", tipo="anuncio", id="33", conta=p["conta"],
                                lancamento=p["lancamento"], campanha_id="11", conjunto_id="22",
                                nome="AD021 - antigo", novo_nome="AD021 - revisado"))
    assert "AD021 - revisado" in capsys.readouterr().out
    api._enviar.assert_not_called()


def test_replica_paginas_e_pixel_no_fechamento(capsys):
    from scripts.ads import replicar
    api, docs, plano = lote_replica(capsys)
    docs["22"]["ads"] = {"data": [], "paging": {"next": "mais"}}
    chave = replicar.executar(api, plano)
    criar = api._enviar.side_effect

    def sem_pixel(path, **dados):
        resultado = criar(path, **dados)
        docs[resultado["id"]]["tracking_specs"] = []
        return resultado

    api._enviar.side_effect = sem_pixel
    with pytest.raises(ValueError, match="Pixel"):
        replicar.executar(api, plano, chave)
    api._enviar.assert_called_once()


def test_replica_videos_em_lote():
    from scripts.ads import replicar
    api = Mock()
    api._memo_versoes = {("criativo", "9"): {"asset_feed_spec": {"videos": [
        {"video_id": "10"}, {"video_id": "21"}]}}}
    grupo = [{"creative_id": "9", "video_posicionamentos": {"feed_id": "10", "story_id": "20"}}]
    api.get.return_value = {"20": {"id": "20"}, "21": {"id": "21"}}
    for _ in range(3):
        replicar.carregar_videos(api, grupo)
    api.get.assert_called_once_with("", ids="20,21", fields="id,length,format")


def test_replica_cota_preserva_resposta(monkeypatch):
    from scripts.ads import replicar
    r = Mock(status_code=200, headers={"x-app-usage": '{"call_count":81}'})
    r.json.return_value = {"id": "1"}
    http = Mock(side_effect=[r, Mock(ok=True, headers={"x-app-usage": '{"call_count":55}'})])
    monkeypatch.setattr(replicar.meta, "_http", http)
    api = replicar.MetaReplicacao("offline")
    assert api.get("1") == {"id": "1"}
    assert [c.args[1].split("/")[-1] for c in http.call_args_list] == ["1", "me"]


def test_replica_revalida_depois_de_espera(monkeypatch, capsys):
    from scripts.ads import replicar
    api, docs, plano = lote_replica(capsys)
    chave = replicar.executar(api, plano)
    chamadas = iter([0, 0, 301])

    def relogio():
        instante = next(chamadas)
        if instante > 300:
            docs["23"]["status"] = "ACTIVE"
        return instante

    monkeypatch.setattr(replicar, "time", Mock(monotonic=relogio))
    with pytest.raises(ValueError, match="durante espera"):
        replicar.executar(api, plano, chave)
    api._enviar.assert_not_called()


def test_replica_sem_expansao_preserva_conferencia(capsys):
    from scripts.ads import replicar
    api, docs, plano = lote_replica(capsys)
    ler = api.get

    def campos_simples(sid, fields):
        if "ads.limit" in fields:
            raise replicar.meta.MetaErro(sid, {"code": 100})
        return ler(sid, fields=fields)

    api.get = campos_simples
    chave = replicar.executar(api, plano)
    replicar.executar(api, plano, chave)
    assert api._enviar.call_count == 2
    assert "Conferidos 2 criados PAUSED 2" in capsys.readouterr().out
