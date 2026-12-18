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


def cliente(p):
    api = Meta("offline")
    expert = pub.P.META_EXPERTS["mateus"]
    docs = {"88":dict(id="88", account_id=p["conta"][4:], url_tags=pub.P.UTM_META,
                      object_story_spec=dict(page_id=expert["page_id"],
                         video_data={"video_id":"5","call_to_action":{"value":{"link":p["url"]}}}))}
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
