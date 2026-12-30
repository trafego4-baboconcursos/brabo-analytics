from copy import deepcopy
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from scripts.ads import demand_gen as d


@pytest.fixture
def base(monkeypatch):
    api = Mock()
    api.campanhas.return_value = []
    api.buscar.side_effect = lambda conta, q: (
        [{"customConversionGoal": {"conversionActions": ["customers/6482320788/conversionActions/2"]}}]
        if "FROM custom_conversion_goal" in q else
        [{"conversionAction": dict(name="PI", category="SUBMIT_LEAD_FORM", status="ENABLED")}]
        if "FROM conversion_action" in q else
        [{"asset": {"resourceName": f"customers/{conta}/assets/77",
                    "callToActionAsset": {"callToAction": "LEARN_MORE"}}}])
    aluno = d.P.ALUNOS_POR_PRODUTO["PI"]["google"]["6482320788"]
    monkeypatch.setattr(d, "_listas_google", lambda *a: {
        aluno: ("Alunos INSS", 50000), "8": ("Cadastrados [PI-JAN-27]", 50000),
        "9": ("Pré-Quali INSS", 50000)})
    inicio = (datetime.now(d.BR) + timedelta(days=3)).replace(hour=0, minute=0, second=0, microsecond=0)
    p = dict(conta="6482320788", lancamento="PI-JAN-27", campanha="[GA][cadastro][captação][específico][PI-JAN-27]",
             inicio=inicio.isoformat(), fim=(inicio + timedelta(days=10, seconds=-1)).isoformat(),
             meta_id="1", acao_id="2", acao_nome="PI", orcamento_ref="simulado", diaria=100,
             diaria_plano=100, cpa=4.30, canal="todos", revisao="teste", empresa="Exemplo", logo_id="12",
             grupos=[dict(nome="00", utm="00", incluir=["9"], excluir=[aluno, "8"], otimizado=True)],
             anuncios=[dict(nome="AD001 - Teste", url="https://example.org/v1", utm="ad001", titulos=["Teste"],
                            descricoes=["Simulação"], titulos_longos=["Título longo"], videos=["ABCDEFGHIJK"])])
    http = Mock()
    http.return_value.status_code = 200
    http.return_value.json.return_value = {}
    monkeypatch.setattr(d, "_http", http)
    return api, p, http


def test_simulacao_sem_escrita_e_aceite_expira(base, capsys):
    api, p, http = base
    d.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    assert http.call_count == 1
    dados = http.call_args.kwargs["json"]
    assert dados["validateOnly"] and not dados["partialFailure"]
    ops = dados["mutateOperations"]
    ad = ops[-1]["adGroupAdOperation"]["create"]
    assert ad["ad"]["demandGenVideoResponsiveAd"]["callToActions"] == [{"asset": "customers/6482320788/assets/77"}]
    assert {v["assetAutomationType"]: v["assetAutomationStatus"]
            for v in ad["adGroupAdAssetAutomationSettings"]} == {
        "GENERATE_VERTICAL_YOUTUBE_VIDEOS": "OPTED_OUT",
        "GENERATE_SHORTER_YOUTUBE_VIDEOS": "OPTED_OUT",
        "GENERATE_LANDING_PAGE_PREVIEW": "OPTED_OUT"}
    assert ops[0]["campaignBudgetOperation"]["create"]["explicitlyShared"] is False
    assert ops[0]["campaignBudgetOperation"]["create"]["amountMicros"] == "100000000"
    assert ops[1]["campaignOperation"]["create"]["targetCpa"]["targetCpaMicros"] == "4300000"
    assert ops[2]["conversionGoalCampaignConfigOperation"]["update"]["customConversionGoal"].endswith("/1")
    assert [next(iter(op.values()))["create"]["status"] for op in ops
            if set(op) & {"campaignOperation", "adGroupOperation", "adGroupAdOperation"}] == ["PAUSED"] * 3
    p["anuncios"][0]["url"] += "2"
    with pytest.raises(ValueError, match="alterada"):
        d.executar(api, p, chave)
    assert http.call_count == 1


@pytest.mark.parametrize("campo,valor", [
    ("conta", "123"), ("diaria", 101), ("cpa", 0), ("acao_id", "9"), ("acao_nome", "BB"),
    ("revisao", ""), ("canal", "shorts"), ("utm_campanha", "com espaço")])
def test_rejeita_antes_do_envio(base, campo, valor):
    api, p, http = base
    p[campo] = valor
    with pytest.raises(ValueError):
        d.executar(api, p)
    http.assert_not_called()


def test_duplicata_e_seg4(base):
    api, p, http = base
    api.campanhas.return_value = [{"name": p["campanha"]}]
    with pytest.raises(ValueError, match="já existe"):
        d.executar(api, p)
    api.campanhas.return_value = []
    p["grupos"][0]["excluir"].pop()
    with pytest.raises(ValueError, match="SEG-4"):
        d.executar(api, p)
    http.assert_not_called()


def test_shorts_e_imagem(base):
    api, p, _ = base
    p["canal"] = "shorts"
    p["campanha"] += "[shorts]"
    with pytest.raises(ValueError, match="vertical"):
        d.montar(api, p)
    p["anuncios"][0]["vertical_conferido"] = True
    ops = d.montar(api, p)
    grupo = next(o["adGroupOperation"]["create"] for o in ops if "adGroupOperation" in o)
    assert grupo["demandGenAdGroupSettings"]["channelControls"] == {"selectedChannels": {"youtubeShorts": True}}
    p["canal"] = "youtube"
    p["campanha"] = p["campanha"].replace("[shorts]", "[imagem]")
    ad = p["anuncios"][0]
    del ad["videos"]
    ad.update(quadradas=["42"], horizontais=["43"])
    dados = d.montar(api, p)[-1]["adGroupAdOperation"]["create"]["ad"]["demandGenMultiAssetAd"]
    assert dados["marketingImages"][0]["asset"].endswith("/43")


def test_reutiliza_video_entre_grupos(base):
    api, p, _ = base
    p["grupos"].append(dict(deepcopy(p["grupos"][0]), nome="01", utm="01"))
    ops = d.montar(api, p)
    assert sum("assetOperation" in op for op in ops) == 1
    assert sum("adGroupAdOperation" in op for op in ops) == 2


def test_confirmacao_valida_antes_e_confere_depois(base, capsys):
    api, p, http = base
    d.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    ops = http.call_args.kwargs["json"]["mutateOperations"]
    resultados = []
    for i, op in enumerate(ops):
        tipo = next(iter(op)).removesuffix("Operation")
        resultados.append({tipo+"Result": {"resourceName": f"customers/6482320788/{tipo}s/{i+1}"}})
    http.return_value.json.return_value = {"mutateOperationResponses": resultados}
    api._campanha.return_value = dict(campaign=dict(name=p["campanha"], status="PAUSED",
                                                    advertisingChannelType="DEMAND_GEN"),
                                      campaignBudget=dict(resourceName=resultados[0]["campaignBudgetResult"]["resourceName"],
                                                          amountMicros="100000000", explicitlyShared=False))
    original = api.buscar.side_effect
    def buscar(conta, q):
        if "FROM conversion_goal_campaign_config" in q:
            return [{"conversionGoalCampaignConfig": {"customConversionGoal": "customers/6482320788/customConversionGoals/1"}}]
        if "ad_group_ad.ad." in q or "ad_group_ad.ad_group_ad_asset_automation_settings" in q:
            return [{"adGroupAd": dict(resultados[-1]["adGroupAdResult"], **ops[-1]["adGroupAdOperation"]["create"])}]
        if "FROM ad_group" in q:
            tipo = "adGroupAd" if "FROM ad_group_ad" in q else "adGroup"
            return [{tipo: dict(r[tipo+"Result"], status="PAUSED")} for r in resultados if tipo+"Result" in r]
        return original(conta, q)
    api.buscar.side_effect = buscar
    d.executar(api, p, chave)
    assert [c.kwargs["json"]["validateOnly"] for c in http.call_args_list] == [True, True, False]
    assert all(c.kwargs["tentativas"] == 1 for c in http.call_args_list)
    api._campanha.return_value["campaign"]["status"] = "ENABLED"
    with pytest.raises(ValueError, match="diária"):
        d.conferir_criacao(api, p, resultados, ops)


def test_erro_politica_nao_envia(base, capsys):
    api, p, http = base
    d.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    http.return_value.status_code = 400
    erro = {"errorCode": {"policyFindingError": "POLICY_FINDING"},
            "details": {"policyFindingDetails": {"policyTopicEntries": [{"topic": "TESTE"}]}}}
    http.return_value.json.return_value = {"error": {"details": [{"errors": [erro]}]}}
    with pytest.raises(d.GoogleErro, match="POLICY_FINDING") as exc:
        d.executar(api, p, chave)
    assert "TESTE" in exc.value.codigos
    assert all(c.kwargs["json"]["validateOnly"] for c in http.call_args_list)


@pytest.mark.parametrize("falha", ["botao", "ausente", "ativa", "duplicada"])
def test_releitura_divergente(base, falha):
    api, p, _ = base
    item = d.montar(api, p)[-1]["adGroupAdOperation"]["create"]
    item["resourceName"] = "anuncio"
    configs = item["adGroupAdAssetAutomationSettings"]
    if falha == "botao":
        item["ad"]["demandGenVideoResponsiveAd"]["callToActions"] = []
    elif falha == "ausente":
        configs.pop()
    elif falha == "ativa":
        configs[0]["assetAutomationStatus"] = "OPTED_IN"
    else:
        configs.append(configs[0])
    api.buscar.side_effect = lambda *args: [{"adGroupAd": item}]
    with pytest.raises(ValueError, match="Botão|GENERATE"):
        d.conferir_videos(api, p["conta"], "1", {"anuncio": "customers/6482320788/assets/77"})


def test_cta_da_conta_e_assinatura(base, capsys):
    api, p, http = base
    p["cta"] = "77"
    d.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    p["cta"] = "78"
    with pytest.raises(ValueError, match="divergente"):
        d.executar(api, p, chave)
    assert http.call_count == 1


def _lembrete(p):
    aluno = d.P.ALUNOS_POR_PRODUTO["PI"]["google"]["6482320788"]
    for k in ("meta_id", "acao_id", "acao_nome", "cpa"):
        p.pop(k)
    p.update(objetivo="lembrete", campanha="[GA][lembrete][PI-JAN-27][04.01.27]",
             grupos=[dict(nome="00 - Cadastrados [PI-JAN-27]", utm="00", incluir=["8"], excluir=[aluno], otimizado=False)])
    p["anuncios"][0]["url"] = "https://youtube.com/live/ABCDEFGHIJK"
    return p


def test_lembrete_maximiza_cliques_sem_meta(base, capsys):
    api, p, http = base
    _lembrete(p)
    d.executar(api, p)
    ops = http.call_args.kwargs["json"]["mutateOperations"]
    camp = ops[1]["campaignOperation"]["create"]
    assert camp["targetSpend"] == {} and "targetCpa" not in camp
    assert not any("conversionGoalCampaignConfigOperation" in op for op in ops)
    tv = [op["campaignCriterionOperation"]["create"] for op in ops if "campaignCriterionOperation" in op]
    assert tv == [dict(campaign=camp["resourceName"], device={"type": "CONNECTED_TV"}, bidModifier=0)]
    assert "Lembrete: maximizar cliques" in capsys.readouterr().out


@pytest.mark.parametrize("erro", ["cpa", "nome", "diaria", "aluno"])
def test_lembrete_recusa(base, erro):
    api, p, http = base
    _lembrete(p)
    if erro == "cpa":
        p["cpa"] = 4.3
    elif erro == "nome":
        p["campanha"] = "[GA][cadastro][captação][PI-JAN-27]"
    elif erro == "diaria":
        p["diaria"] = p["diaria_plano"] = 40
    else:
        p["grupos"][0]["excluir"] = ["9"]
    with pytest.raises(ValueError):
        d.executar(api, p)
    http.assert_not_called()


def test_enviar_imagem_previa_e_releitura(tmp_path, capsys):
    img = tmp_path / "AD102.png"
    img.write_bytes(b"\x89PNG fake")
    api = Mock()
    api._mutar.return_value = [{"resourceName": "customers/6482320788/assets/555"}]
    api.buscar.return_value = [{"asset": {"id": "555", "name": "AD102 - LT102 sq", "type": "IMAGE"}}]
    assert d.enviar_imagem(api, "6482320788", img, "AD102 - LT102 sq") is None
    api._mutar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    assert d.enviar_imagem(api, "6482320788", img, "AD102 - LT102 sq", chave) == "555"
    op = api._mutar.call_args.args[2][0]["create"]
    assert op["type"] == "IMAGE" and op["name"] == "AD102 - LT102 sq"
    img.write_bytes(b"\x89PNG outro")
    with pytest.raises(ValueError, match="alterada"):
        d.enviar_imagem(api, "6482320788", img, "AD102 - LT102 sq", chave)
    with pytest.raises(ValueError):
        d.enviar_imagem(api, "6482320788", img, "sem codigo")
