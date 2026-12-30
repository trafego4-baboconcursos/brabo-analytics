"""etl/robo_cpa.py e Google.definir_cpa_grupos: regra CPA-4, travas e gravação (sem chamar o Google)."""
import base64
import datetime as dt
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "etl"), str(RAIZ)]

import robo_cpa as rc  # noqa: E402

from scripts.ads.google import Google  # noqa: E402

CAMP = "[GA][cadastro][captação][quente][principal][PI-JAN-27][28.12.26]"
HORA = {"manha": (8, 0), "meio_dia": (12, 0), "noite": (18, 30), "madrugada": (23, 0)}
# campanha a CPA 10: caro = 15, barato = 7,5
CARO, BARATO = dict(custo=600.0, conv=40), dict(custo=600.0, conv=80)


@pytest.fixture(autouse=True)
def ambiente(monkeypatch):
    for v in ("ROBO_CPA_DESLIGADO", "ROBO_CPA_MODO", "GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA", "BRAIN_GITHUB_TOKEN"):
        monkeypatch.delenv(v, raising=False)


def em(h, m=0, dia=30):
    return dt.datetime(2026, 12, dia, h, m, tzinfo=rc.BRASILIA)


def g(i=0, alvo=6.0, custo=200.0, conv=20, camp=CAMP):
    return rc.Grupo(str(i), f"G{i}", "c1", camp, alvo, custo, conv)


def um(rodada, grupos, mudancas=()):
    ds, aviso = rc.decidir(rodada, grupos, list(mudancas), em(*HORA[rodada]))
    return ds[0] if ds else None, aviso


@pytest.mark.parametrize("rodada", ["meio_dia", "noite"])
def test_acima_baixa_8_e_abaixo_sobe_7(rodada):
    assert (um(rodada, [g(0, **CARO), g(1, **BARATO)])[0].novo) == 5.52
    assert (um(rodada, [g(0, **BARATO), g(1, **CARO)])[0].novo) == 6.42


def test_madrugada_baixa_20_em_todos_mesmo_sem_conversao_ou_com_verba_recente():
    ds, _ = rc.decidir("madrugada", [g(0, **CARO), g(1, conv=0)], [rc.Mudanca(em(22, 50), "x", "verba", "c1")], em(23))
    assert [d.novo for d in ds] == [4.8, 4.8]


def test_cortes_seguidos_param_no_piso():
    alvo, noites = 6.0, []
    for _ in range(4):
        d, _ = um("madrugada", [g(alvo=alvo)])
        alvo = d.novo
        noites.append(alvo)
    assert noites == [4.8, 4.0, 4.0, 4.0] and d.acao == "manter"


def test_abaixo_do_piso_nao_sobe_por_engano():
    d, _ = um("madrugada", [g(alvo=3.5)])
    assert (d.acao, d.novo) == ("manter", 3.5)


def test_teto():
    assert um("noite", [g(0, alvo=10.9, **BARATO), g(1, **CARO)])[0].novo == 11.0


@pytest.mark.parametrize("rodada,dentro,fora", [
    ("meio_dia", (10, 30), (10, 29)), ("noite", (17, 30), (17, 29)), ("madrugada", (22, 30), (18, 31))])
def test_mudanca_na_janela_para_a_rodada_inteira(rodada, dentro, fora):
    grupos = [g(0, **CARO), g(1, **BARATO)]
    d, aviso = um(rodada, grupos, [rc.Mudanca(em(*dentro), "fulano", "cpa", "c1")])
    assert d is None and "fulano" in aviso
    assert um(rodada, grupos, [rc.Mudanca(em(*fora), "fulano", "cpa", "c1")])[0].acao == "baixar"


@pytest.mark.parametrize("rodada,inicio,ponte", [("noite", (17, 30), (19, 0)), ("madrugada", (22, 30), (23, 30))])
def test_roda_dentro_da_janela_da_ponte_com_folga(rodada, inicio, ponte):
    """A ponte do Murilo só fica parada se a mudança do robô cair na janela dela e já aparecer no histórico."""
    hora = em(*rc.RODADAS[rodada])
    assert em(*inicio) < hora and em(*ponte) - hora >= dt.timedelta(minutes=15)


def test_ajuste_do_murilo_por_cima_do_corte_fica_de_manha():
    d = volta(g(0, alvo=5.2, **BOM), corte(quando=em(23, 0, dia=29)),
              corte(antes=4.8, depois=5.2, quando=em(23, 25, dia=29)))
    assert (d.acao, d.novo) == ("manter", 5.2)


def test_travas_das_rodadas_de_comparacao():
    outro = g(1, **BARATO)
    assert "verba" in um("noite", [g(0, **CARO), outro], [rc.Mudanca(em(18), "x", "verba", "c1")])[0].motivo
    assert um("noite", [g(0, conv=40), g(1, conv=40)])[0].acao == "manter"
    assert "piso e teto" in um("madrugada", [g(camp="[GA][cadastro][captação][BV-26]")])[0].motivo


@pytest.mark.parametrize("rodada", ["meio_dia", "noite"])
@pytest.mark.parametrize("conv", [0.5, 1, 14, 29])
def test_compara_sem_minimo_de_conversoes(rodada, conv):
    caro = g(0, custo=15 * conv, conv=conv)
    barato = g(1, custo=5 * conv, conv=conv)
    assert um(rodada, [caro, barato])[0].novo == 5.52
    assert um(rodada, [barato, caro])[0].novo == 6.42


@pytest.mark.parametrize("produto", sorted(rc.LIMITES))
def test_baixo_volume_em_todos_os_produtos(produto):
    camp = CAMP.replace("PI-JAN", produto + "-JAN")
    caro = g(0, alvo=9, custo=15, conv=1, camp=camp)
    barato = g(1, alvo=9, custo=5, conv=1, camp=camp)
    assert um("noite", [caro, barato])[0].novo == 8.28
    assert um("meio_dia", [barato, caro])[0].novo == 9.63


@pytest.mark.parametrize("rodada", ["meio_dia", "noite"])
def test_sem_cpa_comparavel_mantem(rodada):
    sem_conv = g(0, custo=20, conv=0)
    assert um(rodada, [sem_conv, g(1, **BOM)])[0].acao == "manter"
    assert um(rodada, [sem_conv])[0].acao == "manter"
    assert um(rodada, [g(custo=0, conv=1)])[0].acao == "manter"


def test_so_mexe_com_10_por_cento_de_diferenca():
    grande = g(1, custo=100_000, conv=10_000)      # segura a campanha em CPA 10
    for custo, acao in ((430, "manter"), (450, "baixar"), (370, "manter"), (350, "subir")):
        assert um("noite", [g(0, custo=custo, conv=40), grande])[0].acao == acao


def test_horas_que_contam_para_o_cpa():
    """Comparação: 5 horas, sem a última fechada (conversão atrasada) e sem a madrugada."""
    assert rc.janela("meio_dia", em(12)) == (em(6), em(11))
    assert rc.janela("noite", em(18, 30)) == (em(12), em(17))
    assert rc.janela("manha", em(8)) == (em(0), em(8))


def corte(i=0, antes=6.0, depois=4.8, quando=None):
    return rc.Mudanca(quando or em(23, 40, dia=29), "trafego4", "cpa", "c1", str(i), antes, depois)


def volta(grupo, *mudancas, outro=None):
    return um("manha", [grupo, *([outro] if outro else [])], mudancas)[0]


# campanha a CPA 6: bom = 5, caro = 7,5
BOM, RUIM = dict(custo=150.0, conv=30), dict(custo=150.0, conv=20)


def test_volta_das_8h():
    d = volta(g(0, alvo=4.8, **BOM), corte(), outro=g(1, **RUIM))
    assert (d.acao, d.novo) == ("voltar", 6.0)
    assert volta(g(0, alvo=4.8, **RUIM), corte(), outro=g(1, **BOM)).novo == 5.52
    assert volta(g(0, alvo=4.8, custo=300, conv=14), corte()).novo == 5.52
    assert volta(g(0, alvo=4.8, custo=8, conv=1), corte(), outro=g(1, **BOM)).novo == 5.52
    assert volta(g(0, alvo=4.8, custo=5, conv=1), corte(), outro=g(1, **RUIM)).novo == 6.0
    assert volta(g(0, alvo=4.8, custo=0, conv=0), corte()).novo == 6.0
    assert volta(g(0, alvo=4.8, custo=200, conv=20), corte()).novo == 5.52    # CPA 10, acima de R$ 9


def test_volta_reconhece_corte_que_parou_no_piso():
    assert volta(g(0, alvo=4.0, **BOM), corte(antes=4.8, depois=4.0), outro=g(1, **RUIM)).novo == 4.8
    assert volta(g(0, alvo=4.0, **RUIM), corte(antes=4.2, depois=4.0), outro=g(1, **BOM)).acao == "manter"


def test_volta_nao_desfaz_mexida_de_gente_nem_repete():
    grupo = g(0, alvo=4.8, **BOM)
    assert volta(grupo).acao == "manter"
    assert volta(g(0, alvo=5.5, **BOM), corte(depois=5.5)).acao == "manter"                       # corte manual de 8%
    assert volta(grupo, corte(quando=em(18, dia=29))).acao == "manter"                            # fora da noite
    assert volta(grupo, corte(), corte(antes=4.8, depois=5.0, quando=em(7))).acao == "manter"     # mexeram depois
    assert volta(g(0, alvo=6.0, **BOM), corte(), corte(antes=4.8, depois=6.0, quando=em(8))).acao == "manter"
    assert volta(grupo, corte(), rc.Mudanca(em(7), "x", "cpa", "c1")).acao == "manter"            # na campanha


def test_volta_desfaz_o_corte_da_rodada_das_23h():
    for quando in (em(23, 0, dia=29), em(23, 0, dia=29) - dt.timedelta(seconds=2), em(23, 30, dia=29)):
        assert volta(g(0, alvo=4.8, **BOM), corte(quando=quando), outro=g(1, **RUIM)).novo == 6.0


def test_ajuste_em_um_grupo_nao_prende_os_outros_no_corte():
    ds, _ = rc.decidir("manha", [g(0, alvo=5.0, **BOM), g(1, alvo=4.8, **BOM)],
                       [corte(0), corte(1), corte(0, 4.8, 5.0, em(7))], em(8))
    assert [d.acao for d in ds] == ["manter", "voltar"]


def test_corte_e_volta_nao_acumulam():
    alvo = 6.0
    for _ in range(5):
        cortado = um("madrugada", [g(alvo=alvo)])[0].novo
        alvo = volta(g(0, alvo=cortado, **BOM), corte(antes=alvo, depois=cortado), outro=g(1, **RUIM)).novo
    assert alvo == 6.0


def test_nao_sobe_grupo_do_pi_acima_de_9():
    d, _ = um("noite", [g(0, custo=400, conv=40), g(1, custo=600, conv=40)])
    assert d.acao == "manter" and "R$ 9,00" in d.motivo
    pes = CAMP.replace("PI-JAN-27", "PES-JAN-27")
    assert um("noite", [g(0, alvo=12, custo=400, conv=40, camp=pes), g(1, custo=600, conv=40, camp=pes)])[0].acao == "subir"


class GoogleFalso(Google):
    """Conta com 2 grupos (15 e 7,5 de CPA). `mutar` grava no dicionário, como a API."""
    def __init__(self, mexida=None, falha=None):
        self.alvos, self.chamadas, self.mexida, self.falha = {"10": 6.0, "11": 6.0}, [], mexida, falha

    def buscar(self, conta, gaql):
        if conta != "6482320788":
            return []
        camp = {"id": "c1", "name": CAMP}
        if "FROM change_event" in gaql:
            return [{"campaign": {"id": "c1"}, "changeEvent": {
                "changeDateTime": self.mexida, "userEmail": "a@b.c", "changedFields": "targetCpaMicros"}}] if self.mexida else []
        if "metrics" in gaql:
            return [{"adGroup": {"id": i}, "campaign": camp, "segments": {"date": "2026-12-30", "hour": h},
                     "metrics": {"costMicros": str(c * 10**6), "conversions": n}}
                    for i, h, c, n in (("10", 15, 600, 40), ("11", 15, 600, 80), ("10", 18, 999, 0), ("10", 3, 999, 0))]
        return [{"campaign": camp, "adGroup": {"id": i, "name": "Grupo", "effectiveTargetCpaMicros": str(round(v * 1e6))}}
                for i, v in self.alvos.items()]

    def mutar(self, conta, recurso, operacoes, validar=False):
        self.chamadas.append((recurso, validar, operacoes))
        if validar:
            return []
        if self.falha != "recusou":
            for o in operacoes:
                self.alvos[o["update"]["resourceName"].split("/")[-1]] = int(o["update"]["targetCpaMicros"]) / 1e6
        if self.falha:
            raise ConnectionError(self.falha)
        return []


def test_grava_simula_antes_rele_e_so_toca_no_cpa(monkeypatch):
    monkeypatch.setenv("GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA", "x")
    api, enviados = GoogleFalso(), []
    rc.rodar("noite", em(19, 10), api, enviados.append)
    assert api.alvos == {"10": 5.52, "11": 6.42}
    assert [(r, v) for r, v, _ in api.chamadas] == [("adGroups", True), ("adGroups", False)]
    assert all(set(o["update"]) == {"resourceName", "targetCpaMicros"} and o["updateMask"] == "target_cpa_micros"
               for _, _, ops in api.chamadas for o in ops)
    assert len(enviados) == 1 and "2 grupo(s) alterado(s)" in enviados[0]


def test_historico_do_google_traz_antes_e_depois():
    def buscar(conta, gaql):
        return [{"campaign": {"id": "c1"}, "changeEvent": {
            "changeDateTime": "2026-12-29 23:40:09.5", "userEmail": "trafego4@x", "changedFields": "targetCpaMicros",
            "adGroup": "customers/1/adGroups/0", "oldResource": {"adGroup": {"targetCpaMicros": "6000000"}},
            "newResource": {"adGroup": {"targetCpaMicros": "4800000"}}}}]
    m, = rc.ler_mudancas(buscar, "1", em(8))
    assert (m.grupo_id, m.antes, m.depois) == ("0", 6.0, 4.8)


def test_segunda_rodada_na_mesma_janela_nao_grava():
    api, enviados = GoogleFalso(mexida="2026-12-30 19:10:20.1"), []
    rc.rodar("noite", em(19, 12), api, enviados.append, aplicar=True)
    assert not api.chamadas and "já feita por a" in enviados[0]


@pytest.mark.parametrize("rodada,var,valor", [
    ("noite", "GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA", ""), ("noite", "ROBO_CPA_MODO", "sugestao"), ("manha", "ROBO_CPA_MODO", "sugestao")])
def test_quando_nao_pode_gravar(monkeypatch, rodada, var, valor):
    monkeypatch.setenv("GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA", "x")
    monkeypatch.setenv(var, valor)
    api, enviados = GoogleFalso(), []
    rc.rodar(rodada, em(*HORA[rodada]), api, enviados.append)
    assert not api.chamadas and "nada foi alterado" in enviados[0]


def test_desligado(monkeypatch):
    monkeypatch.setenv("ROBO_CPA_DESLIGADO", "1")
    assert rc.rodar("noite", em(19, 10), object(), print) == []


def test_alvo_mudou_no_meio_nao_grava():
    api = GoogleFalso()
    with pytest.raises(RuntimeError, match="nada foi gravado"):
        api.definir_cpa_grupos("6482320788", {"10": 5.0}, {"10": 6.5})
    assert not api.chamadas


def test_conexao_caiu_mas_gravou_nao_e_erro():
    api = GoogleFalso(falha="caiu")
    api.definir_cpa_grupos("6482320788", {"10": 5.0}, {"10": 6.0})
    assert api.alvos["10"] == 5.0


def test_nao_gravou_vira_erro():
    with pytest.raises(RuntimeError, match="não confirmado"):
        GoogleFalso(falha="recusou").definir_cpa_grupos("6482320788", {"10": 5.0}, {"10": 6.0})


def test_mensagem_longa_e_dividida():
    ps = rc.partes("\n".join("x" * 100 for _ in range(100)))
    assert len(ps) > 1 and all(len(p) <= rc.MAX_CHAT for p in ps)


class Resposta:
    def __init__(self, status, corpo=None):
        self.status_code, self.corpo = status, corpo

    def json(self):
        return self.corpo


class GitHubFalso:
    """Um diário só. `puts` = o que cada gravação faz: status HTTP, "caiu" ou "gravou e caiu"."""
    def __init__(self, texto="# Diário\n\núltima entrada ã\n", puts=(200,), get=200):
        self.texto, self.puts, self.status, self.urls = texto, list(puts), get, []

    def get(self, url, **_):
        self.urls.append(url)
        return Resposta(self.status, {"sha": "s", "content": base64.b64encode(self.texto.encode()).decode()})

    def put(self, url, json, **_):
        efeito = self.puts.pop(0)
        assert json["sha"] == "s" and json["branch"] == "main"
        if efeito in (200, "gravou e caiu"):
            self.texto = base64.b64decode(json["content"]).decode()
        if isinstance(efeito, str):
            raise ConnectionError("segredo na mensagem")
        return Resposta(efeito)


def resultado():
    ds, _ = rc.decidir("noite", [g(0, **CARO), g(1, **BARATO)], [], em(18, 30))
    return rc.Resultado("noite", "6482320788", ds, aplicado=True)


@pytest.mark.parametrize("puts", [(200,), (409, 409, 200), ("caiu", 200), ("gravou e caiu",)])
def test_diario_acrescenta_no_fim_uma_vez(monkeypatch, puts):
    monkeypatch.setenv("BRAIN_GITHUB_TOKEN", "t")
    api = GitHubFalso(puts=puts)
    assert rc.registrar_diario(resultado(), em(18, 30), api) == "Registrado no diário da captação."
    assert api.texto.startswith("# Diário\n\núltima entrada ã\n\n### (30/12/26 18h30) ") and api.texto.count("### (") == 1
    assert "R$ 6,00 → R$ 5,52" in api.texto and "R$ 6,00 → R$ 6,42" in api.texto and "12h às 17h" in api.texto
    assert api.urls[0].endswith("performance/lancamentos/PI-JAN-27/diario/DIARIO_PI-JAN-27_2-CAPTACAO.md")


@pytest.mark.parametrize("api", [GitHubFalso(get=401), GitHubFalso(puts=(403,)), GitHubFalso(puts=(409,) * 4),
                                 GitHubFalso(texto=""), GitHubFalso(puts=("caiu",) * 4)])
def test_diario_que_falha_avisa_no_chat_e_nao_derruba_a_rodada(monkeypatch, api):
    monkeypatch.setenv("BRAIN_GITHUB_TOKEN", "t")
    antes, frase = api.texto, rc.registrar_diario(resultado(), em(18, 30), api)
    assert "registrar à mão" in frase and "segredo" not in frase and api.texto == antes


def test_diario_so_recebe_rodada_que_gravou(monkeypatch):
    chamadas, enviados = [], []
    registrar = lambda res, agora: chamadas.append(res.rodada) or "Registrado no diário da captação."  # noqa: E731
    rc.rodar("noite", em(18, 30), GoogleFalso(), enviados.append, aplicar=False, registrar=registrar)
    assert chamadas == []
    rc.rodar("noite", em(18, 30), GoogleFalso(), enviados.append, aplicar=True, registrar=registrar)
    assert chamadas == ["noite"] and "Registrado no diário" in enviados[-1]
    rc.rodar("noite", em(18, 30), GoogleFalso(), enviados.append, aplicar=True)     # sem token
    assert "registrar à mão" in enviados[-1]
