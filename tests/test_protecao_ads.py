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
    return dict(conta=pub.P.META_EXPERTS["mateus"]["conta"], lancamento="PI-JAN-27",
                campanha=f"[MA][pré-qualificação][frio][reels][ebook][PI-JAN-27][{dt:%d.%m.%y}]",
                anuncio="AD348 - teste", conjunto="00 - teste", incluir=["1"], excluir=["2"],
                inicio=dt.isoformat(), fim=(dt+timedelta(days=3)).isoformat(), posicionamento="reels",
                categoria_especial="nenhuma", usa_comentarios=False, diaria=100, diaria_plano=100, orcamento_ref="plano v1", publico_ref="regra 1",
                revisao_criativo="histórico conferido", reprovacao_resolvida=True, creative_id="88",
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
    g._nao_video = Mock(return_value={"campaign":{"name":"102","status":"ENABLED"},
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
    g._nao_video = Mock(return_value={"campaign":{"name":"102","status":"ENABLED"},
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
    assert g._nao_video.call_count == 4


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
