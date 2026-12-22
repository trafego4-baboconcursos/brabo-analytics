from copy import deepcopy
from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest

from scripts.ads import estrutura as e


def piloto(modo="CBO"):
    api = Mock()
    objetos = {}
    inicio = datetime.now(e.pub.BR) + timedelta(days=2)
    conta = e.P.META_EXPERTS["mateus"]["conta"]
    alunos = e.P.ALUNOS_POR_PRODUTO["PI"]["meta"]
    grupos = [dict(conjunto=f"{i:02} - envolvimento", incluir=[str(i + 100)], excluir=[alunos, "99"],
                   publico_ref="plano") for i in range(7)]
    p = dict(formato="captacao_sem_anuncios", conta=conta, lancamento="PI-JAN-27",
             campanha="[MA][cadastro][captação][quente][principal][PI-JAN-27]" + inicio.strftime("[%d.%m.%y]"),
             inicio=inicio.isoformat(), fim=(inicio + timedelta(days=15)).isoformat(),
             total_diario=700, total_plano=700, modo=modo, categoria_especial="nenhuma",
             posicionamento="feed_story", orcamento_ref="plano", conjuntos=grupos)
    if modo == "ABO":
        p["autorizacao_abo"] = "plano"
        for g in grupos:
            g.update(diaria=100, diaria_plano=100)
    api.listar.return_value = [dict(id="99", name="[SITE] Cadastrados [PI-JAN-27]")]
    api.get.side_effect = lambda chave, **kw: deepcopy(objetos[chave])
    api.campanhas.side_effect = lambda *a: [o for o in objetos.values() if "objective" in o]
    api.adsets.side_effect = lambda cid, **kw: [o for o in objetos.values() if o.get("campaign_id") == cid]
    api.anuncios.return_value = []

    def enviar(path, **payload):
        assert path in (conta+"/campaigns", conta+"/adsets")
        assert payload["status"] == "PAUSED"
        if "execution_options" in payload:
            assert payload["execution_options"] == ["validate_only"]
            return {"success": True}
        chave = str(1 + len(objetos))
        objetos[chave] = dict(deepcopy(payload), id=chave, account_id=conta[4:])
        return {"id": chave}

    api._enviar.side_effect = enviar
    return p, api, objetos


@pytest.mark.parametrize("modo", ["CBO", "ABO"])
def test_estrutura_vazia(modo, capsys):
    p, api, objetos = piloto(modo)
    e.executar(api, p)
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    e.executar(api, p, confirmar=chave)
    assert len(objetos) == 8 and objetos["1"]["objective"] == "OUTCOME_LEADS"
    assert ("daily_budget" in objetos["1"]) == (modo == "CBO")
    assert sum(int(x.get("daily_budget", 0)) for x in objetos.values()) == 70000
    assert api._enviar.call_count == 16
    api._criar_anuncio_pausado.assert_not_called()
    for g in api.adsets("1"):
        assert g["targeting"]["facebook_positions"] == ["feed", "story"]
        assert g["promoted_object"] == dict(pixel_id=e.P.META_EXPERTS["mateus"]["pixel_id"], custom_event_type="LEAD")
        assert g["optimization_goal"] == "OFFSITE_CONVERSIONS"
    with pytest.raises(ValueError, match="existe"):
        e.executar(api, p)
    api._enviar.reset_mock()
    e.executar(api, p, cid="1")
    api._enviar.assert_not_called()


@pytest.mark.parametrize("parcial", [True, False])
def test_retomar_pausada_com_anuncios(capsys, parcial):
    p, api, objetos = piloto()
    inicio = dict(p, conjuntos=p["conjuntos"][:3])
    e.executar(api, inicio)
    cid, _ = e.executar(api, inicio, confirmar=capsys.readouterr().out.split()[-1])
    antigos = deepcopy(objetos)
    api.anuncios.side_effect = lambda sid, **kw: [
        dict(id=str(100 + i), name=f"AD{i:03}") for i in range(8)
    ] if sid == "2" else []
    api._enviar.reset_mock()
    if parcial:
        p["conjuntos"] = p["conjuntos"][3:]
    e.executar(api, p, cid)
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    e.executar(api, p, cid, confirmar=chave)
    assert all(objetos[k] == v for k, v in antigos.items())
    assert objetos[cid]["status"] == "PAUSED"
    assert [v["name"][:2] for k, v in objetos.items() if k not in antigos] == ["03", "04", "05", "06"]
    assert all(c.args[0].endswith("/adsets") and c.kwargs["status"] == "PAUSED"
               for c in api._enviar.call_args_list)
    api._criar_anuncio_pausado.assert_not_called()
    api._enviar.reset_mock()
    e.executar(api, p, cid)
    api._enviar.assert_not_called()


def test_retomada_sem_duplicar(capsys):
    p, api, objetos = piloto()
    e.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    enviar = api._enviar.side_effect

    def interromper(*a, **kw):
        resposta = enviar(*a, **kw)
        if len(objetos) == 4:
            raise TimeoutError
        return resposta

    api._enviar.side_effect = interromper
    with pytest.raises(TimeoutError):
        e.executar(api, p, confirmar=chave)
    assert len(objetos) == 4
    api._enviar.side_effect = enviar
    e.executar(api, p, cid="1")
    nova = capsys.readouterr().out.split()[-1]
    assert nova != chave
    e.executar(api, p, cid="1", confirmar=nova)
    assert len(objetos) == 8


@pytest.mark.parametrize("erro", ["pixel", "conta", "verba", "status", "anuncios", "alunos", "assinatura", "validacao"])
def test_bloqueios(erro, capsys):
    p, api, objetos = piloto()
    e.executar(api, p)
    chave = capsys.readouterr().out.split()[-1]
    if erro == "pixel":
        p["pixel_id"] = "1"
    elif erro == "conta":
        p["conta"] = "act_1"
    elif erro == "verba":
        p["total_diario"] = 900
    elif erro == "status":
        p["status"] = "ACTIVE"
    elif erro == "anuncios":
        p["conjuntos"][0]["anuncios"] = ["teste"]
    elif erro == "alunos":
        p["conjuntos"][0]["excluir"] = ["99"]
    elif erro == "assinatura":
        p["conjuntos"][0]["incluir"] = ["199"]
    else:
        api._enviar.side_effect = lambda *a, **kw: {"success": False}
    with pytest.raises(ValueError):
        e.executar(api, p, confirmar=chave)
    assert not objetos
    api._criar_anuncio_pausado.assert_not_called()


def test_publicador_cli_sem_anuncios(tmp_path, monkeypatch, capsys):
    import json
    import sys
    from scripts.ads import publicacao
    p, api, objetos = piloto()
    arquivo = tmp_path / "plano.json"
    arquivo.write_text(json.dumps(p), encoding="utf8")
    monkeypatch.setattr(publicacao, "Meta", lambda: api)
    monkeypatch.setattr(sys, "argv", ["pub", str(arquivo)])
    assert publicacao.main() == 0
    chave = capsys.readouterr().out.split()[-1]
    api._enviar.assert_not_called()
    monkeypatch.setattr(sys, "argv", ["pub", str(arquivo), "--ativar-lote"])
    assert publicacao.main() == 1
    api._enviar.assert_not_called()
    monkeypatch.setattr(sys, "argv", ["pub", str(arquivo), "--confirmar", chave])
    assert publicacao.main() == 0
    assert len(objetos) == 8


def test_reels():
    p, api, _ = piloto()
    p["posicionamento"] = "reels"
    p["campanha"] = p["campanha"].replace("[principal]", "[reels]")
    _, _, grupos, _, _ = e.montar(api, p)
    assert all(g["targeting"]["facebook_positions"] == ["story", "facebook_reels"] for g in grupos.values())


def plano_frio():
    p, api, objetos = piloto()
    p["campanha"] = p["campanha"].replace("[quente]", "[frio]")
    p["conjuntos"] = [dict(p["conjuntos"][0], conjunto=nome, incluir=[],
                           interesse={"id": "6003270811593", "name": "Ensino superior (educação)"},
                           advantage_audience=i)
                      for i, nome in enumerate(("08 - Ensino superior", "08 - Advantage+ ativado"))]
    return p, api, objetos


@pytest.mark.parametrize("tipo,pos,fb,ig", [
    ("principal", "feed_story", ["feed", "story"], ["stream", "story"]),
    ("potencial", "feed_story", ["feed", "story"], ["stream", "story"]),
    ("carrossel", "feed", ["feed"], ["stream"]),
    ("reels", "reels", ["story", "facebook_reels"], ["story", "reels"]),
])
def test_frio_retomar_interesse_advantage(tipo, pos, fb, ig, capsys):
    p, api, objetos = plano_frio()
    p["campanha"] = p["campanha"].replace("[principal]", f"[{tipo}]")
    p["posicionamento"] = pos
    api.listar.return_value.extend(dict(id=str(i), name=f"Semelhante (BR, {i-99}%) - Alunos INSS",
                                        approximate_count_lower_bound=500000) for i in (100, 101))
    inicial = dict(p, conjuntos=piloto()[0]["conjuntos"][:2])
    e.executar(api, inicial)
    cid, _ = e.executar(api, inicial, confirmar=capsys.readouterr().out.split()[-1])
    antigos = deepcopy(objetos)
    api._enviar.reset_mock()
    e.executar(api, p, cid)
    api._enviar.assert_not_called()
    chave = capsys.readouterr().out.split()[-1]
    _, ids = e.executar(api, p, cid, confirmar=chave)
    assert all(objetos[k] == v for k, v in antigos.items())
    for i, item in enumerate(p["conjuntos"]):
        grupo = objetos[ids[item["conjunto"]]]
        assert grupo["status"] == "PAUSED" and "daily_budget" not in grupo
        alvo = grupo["targeting"]
        assert alvo["facebook_positions"] == fb and alvo["instagram_positions"] == ig
        assert alvo["targeting_automation"] == {"advantage_audience": i}
        assert alvo["flexible_spec"] == [{"interests": [item["interesse"]]}]
        assert alvo["age_max"] == (65 if i else 55)
        assert alvo.get("age_range") == ([25, 55] if i else None)
        assert not alvo.pop("custom_audiences")
        if not i:
            alvo["targeting_relaxation_types"] = {"lookalike": 0, "custom_audience": 0}
    api._enviar.reset_mock()
    e.executar(api, p, cid)
    api._enviar.assert_not_called()
    api._criar_anuncio_pausado.assert_not_called()
    objetos[ids[item["conjunto"]]]["targeting"]["flexible_spec"][0]["interests"][0]["id"] = "12"
    with pytest.raises(ValueError, match="flexible_spec"):
        e.executar(api, p, cid)


@pytest.mark.parametrize("mudanca", [
    {"incluir": ["123"]}, {"excluir": ["99"]}, {"advantage_audience": 1},
    {"advantage_audience": True}, {"advantage_audience": 2},
    {"interesse": {"id": "erro", "name": "Teste"}}, {"flexible_spec": []},
])
def test_frio_rejeita_plano_invalido(mudanca):
    p, api, _ = plano_frio()
    p["conjuntos"][0].update(mudanca)
    with pytest.raises(ValueError):
        e.executar(api, p)
    api._enviar.assert_not_called()


def test_frio_interesse_renomeado_nao_duplica(capsys):
    p, api, _ = plano_frio()
    e.executar(api, p)
    cid, _ = e.executar(api, p, confirmar=capsys.readouterr().out.split()[-1])
    p["conjuntos"][0]["conjunto"] = "Outro nome"
    with pytest.raises(ValueError, match="Interesse já"):
        e.executar(api, p, cid)
