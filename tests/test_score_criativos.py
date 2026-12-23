from frontend.services import score_criativos as sc


def test_nota_nos_pontos_da_regua():
    m = 76.67
    assert sc.nota_custo_lead_a(m, m) == 50
    assert sc.nota_custo_lead_a(1.5 * m, m) == 25
    assert sc.nota_custo_lead_a(m / 1.5, m) == 75


def test_nota_bate_com_o_pes_nov_26():          # números do mockup aprovado
    m = 76.67
    assert sc.nota_custo_lead_a(188.26, m) == 0   # AD385, limitado em 0
    assert sc.nota_custo_lead_a(36.44, m) == 96   # AD210
    assert sc.nota_custo_lead_a(37.26, m) == 94   # AD393
    assert sc.nota_custo_lead_a(1.0, m) == 100    # limitado em 100


def test_notas_por_anuncio_mediana_so_com_30_leads_a():
    r = sc.notas_por_anuncio(
        {"AD1": 3000.0, "AD2": 6000.0, "AD3": 9000.0, "AD4": 500.0, "AD5": 800.0, "AD6": 0.0},
        {"AD1": 100, "AD2": 100, "AD3": 100, "AD4": 29, "AD6": 50},
    )
    assert r["mediana"] == 60.0
    a = r["anuncios"]
    assert a["AD2"]["nota"] == 50 and a["AD2"]["custo_a"] == 60.0 and a["AD2"]["motivo"] is None
    assert a["AD4"] == {"nota": None, "leads_a": 29, "custo_a": 500.0 / 29, "motivo": "poucos_leads_a"}
    assert a["AD5"]["nota"] is None and a["AD5"]["motivo"] == "sem_leads" and a["AD5"]["leads_a"] == 0
    assert a["AD6"]["nota"] is None and a["AD6"]["motivo"] == "sem_gasto"


def test_notas_sem_nenhum_anuncio_com_30_leads_a():
    r = sc.notas_por_anuncio({"AD1": 1000.0}, {"AD1": 10})
    assert r["mediana"] is None
    assert r["anuncios"]["AD1"]["nota"] is None and r["anuncios"]["AD1"]["motivo"] == "poucos_leads_a"


def test_notas_por_plataforma_compara_cada_plataforma_com_ela_mesma():
    """O lead A do Google compra 2–2,4× mais que o da Meta e a pesquisa não vê: comparar as duas na mesma mediana
    pintava o Google inteiro de vermelho (PI-NOV-26). Cada plataforma tem a própria mediana."""
    gasto = {"AD1": 3000.0, "AD2": 6000.0, "AD3": 7500.0, "AD4": 15000.0}
    leads = {"AD1": 60, "AD2": 40, "AD3": 50, "AD4": 50}
    plat = {"AD1": "meta", "AD2": "meta", "AD3": "google", "AD4": "google"}
    r = sc.notas_por_plataforma(gasto, leads, plat)
    assert r["medianas"] == {"meta": 100.0, "google": 225.0}
    a = r["anuncios"]
    assert (a["AD1"]["nota"], a["AD2"]["nota"], a["AD3"]["nota"], a["AD4"]["nota"]) == (93, 25, 75, 32)
    assert a["AD3"]["mediana"] == 225.0 and a["AD3"]["plataforma"] == "google"


def test_notas_do_ranking_separa_o_anuncio_que_rodou_nas_duas_plataformas():
    """AD1 roda nas duas: cada tabela usa o gasto e os leads A do seu canal. AD2/AD3 (um canal só) usam a contagem
    por código inteira, inclusive o lead cuja UTM não identifica o canal."""
    contagem = {"por_ad": {"AD1": 150, "AD2": 50, "AD3": 40}, "por_canal_ad": {"meta:AD1": 100, "google:AD1": 40, "meta:AD2": 45}}
    r = sc.notas_do_ranking({"AD1": 1000.0, "AD2": 1000.0}, {"AD1": 800.0, "AD3": 400.0}, contagem)
    assert r["por_plataforma"]["meta"]["AD1"]["leads_a"] == 100 and r["por_plataforma"]["meta"]["AD1"]["custo_a"] == 10.0
    assert r["por_plataforma"]["google"]["AD1"]["leads_a"] == 40 and r["por_plataforma"]["google"]["AD1"]["custo_a"] == 20.0
    assert r["por_plataforma"]["meta"]["AD2"]["leads_a"] == 50
    assert r["por_plataforma"]["google"]["AD3"]["leads_a"] == 40
    assert r["medianas"] == {"meta": 15.0, "google": 15.0}


# ── Tarefa 2: leads A por anúncio e compradores num lugar só ──────────────────────────────────────────────────
import pandas as pd


def _modelo_teste() -> dict:
    # coef: respondeu, idade=a, idade=b, preocup "medo"
    return {"perguntas": ["idade"], "vocab": {"idade": ["a", "b"]}, "multi": {"preocup": ["medo"]},
            "intercepto": -3.0, "coef": [0.5, 0.4, -0.4, 0.2]}


def test_leads_a_dos_respondentes_usa_so_quem_esta_na_base():
    resp = pd.DataFrame({"email": ["x", "y", "z", "fora"], "idade": ["a", "b", "a", "a"],
                         "preocup": ["medo", "", "", "medo"]})
    # na base: x (a + medo), y (b), z (a). Mediana = z; acima dela só x. "fora" não entra no corte nem no resultado.
    assert sc.leads_a_dos_respondentes(resp, {"x", "y", "z"}, _modelo_teste()) == {"x"}


def _utms(linhas):
    """[(email, ad)] → DataFrame no formato de `_utms_dos_respondentes` (UTM de Meta captação, conjunto "G1")."""
    return pd.DataFrame([(e, "fb", "paid", "[MA][captação] X", "G1", ad) for e, ad in linhas],
                        columns=["email", "source", "medium", "campaign", "content", "ad"])


def _sem_grupos(monkeypatch):
    from frontend.services import vendas_por_grupo
    monkeypatch.setattr(vendas_por_grupo, "_grupos_do_lancamento", lambda code: [("meta", "[MA][captação] X", "G1", "7")])


def test_leads_a_none_sem_pesquisa_ou_sem_respondente_na_base(monkeypatch):
    from frontend.services import lead_score as ls
    _sem_grupos(monkeypatch)
    monkeypatch.setattr(ls, "_carregar_modelo", lambda: _modelo_teste())
    monkeypatch.setattr(ls, "_respostas_df", lambda code, m: None)
    assert sc._contagem_leads_a_sem_cache("X") is None
    monkeypatch.setattr(ls, "_respostas_df", lambda code, m: pd.DataFrame(
        {"email": ["x"], "idade": ["a"], "preocup": [""]}))
    monkeypatch.setattr(sc, "_utms_dos_respondentes", lambda code, emails: _utms([])[0:0])
    assert sc._contagem_leads_a_sem_cache("X") is None


def test_criativos_conta_leads_a_sem_montar_a_base_inteira(monkeypatch):
    """A /criativos não pode chamar o score por lead da base inteira (pesado e com cache compartilhado com a /leads)."""
    from frontend.services import lead_score as ls

    def proibido(*a, **k):
        raise AssertionError("não pode montar a base inteira de leads")

    _sem_grupos(monkeypatch)
    monkeypatch.setattr(ls, "obter_leads", proibido)
    monkeypatch.setattr(ls, "obter_leads_do_lancamento", proibido)
    monkeypatch.setattr(ls, "_carregar_modelo", lambda: _modelo_teste())
    monkeypatch.setattr(ls, "_respostas_df", lambda code, m: pd.DataFrame(
        {"email": ["x", "y", "z", "w"], "idade": ["a", "b", "a", "b"], "preocup": ["medo", "", "", ""]}))
    # w está na base mas sem código de anúncio no UTM: entra no corte (puxa a mediana para baixo e põe z na faixa A),
    # mas não na contagem por anúncio. Se w ficasse fora do corte, a mediana seria z e o resultado, só {"AD1": 1}.
    monkeypatch.setattr(sc, "_utms_dos_respondentes",
                        lambda code, emails: _utms([("x", "AD1"), ("y", "AD1"), ("z", "AD2"), ("w", None)]))
    c = sc._contagem_leads_a_sem_cache("X")
    assert c["por_ad"] == {"AD1": 1, "AD2": 1}
    assert c["por_grupo"] == {"meta:7": 2} and c["por_par"] == {"meta:7|AD1": 1, "meta:7|AD2": 1}
    assert c["total_canal"] == 2
    assert c["por_canal_ad"] == {"meta:AD1": 1, "meta:AD2": 1}


def test_criativos_e_conjuntos_leem_a_pesquisa_uma_vez(monkeypatch):
    """As duas rotas abrem juntas na /criativos: a leitura dos respondentes tem de ser uma só por lançamento."""
    from frontend.services import lead_score as ls, score_conjuntos as scj

    _sem_grupos(monkeypatch)
    leituras = []
    monkeypatch.setattr(ls, "_carregar_modelo", lambda: _modelo_teste())
    monkeypatch.setattr(ls, "_respostas_df", lambda code, m: leituras.append(code) or pd.DataFrame(
        {"email": ["x", "y"], "idade": ["a", "b"], "preocup": ["medo", ""]}))
    monkeypatch.setattr(sc, "_utms_dos_respondentes", lambda code, emails: _utms([("x", "AD1"), ("y", "AD2")]))
    monkeypatch.setattr(scj, "_gasto_captacao", lambda code: pd.DataFrame(
        [{"chave": "meta:7", "plataforma": "meta", "campanha": "[MA][captação] X", "nome": "G1", "ad": "AD1", "gasto": 10.0}]))
    monkeypatch.setattr(scj, "_publicos_dos_grupos", lambda code: {})
    monkeypatch.setattr(scj, "_segmentos_google", lambda code, casar: {})
    code = "TESTE-LEITURA-UNICA"
    assert sc.contagem_leads_a(code)["por_ad"] == {"AD1": 1}
    assert scj.score_conjuntos(code)["conjuntos"]["meta:7"]["leads_a"] == 1
    assert leituras == [code]


def test_ttl_maior_no_lancamento_encerrado():
    from datetime import date, timedelta
    from types import SimpleNamespace
    assert sc.ttl_do_lancamento(SimpleNamespace(code="A", data_fim=None)) == 1800
    assert sc.ttl_do_lancamento(SimpleNamespace(code="A", data_fim=date.today() - timedelta(days=30))) == 6 * 3600


def test_leads_passa_hotmart_e_tmb_como_compradores(monkeypatch):
    """A /leads segue montando o score por lead com os compradores hotmart | tmb."""
    from types import SimpleNamespace
    from frontend.db_readers import sales
    from frontend.routes import leads as rl
    from frontend.services import lead_score as ls

    monkeypatch.setattr(sales, "read_vendas", lambda code: SimpleNamespace(emails_hotmart={"h@x"}, emails_tmb={"t@x"}))
    recebidos = []
    monkeypatch.setattr(ls, "obter_leads", lambda code, emails_compradores: recebidos.append(set(emails_compradores)))
    rl._score_leads_df("X")
    assert recebidos == [{"h@x", "t@x"}]


# ── Tarefa 3: rota JSON /criativos/score ──────────────────────────────────────────────────────────────────────
import pytest
from types import SimpleNamespace


@pytest.fixture(scope="module")
def client_trafego():
    from fastapi.testclient import TestClient

    from frontend.app import app
    from frontend.auth import _sign_session

    with TestClient(app, follow_redirects=False) as c:
        c.cookies.set("session_token", _sign_session("u-teste", "trafego", ["PES"], "t@teste.local"))
        yield c


def _fakes_da_rota(monkeypatch, leads_a, lancamento=True):
    from frontend.routes import media

    async def _dados(launch, **k):
        return {"meta": None, "google": None, "vendas": None}

    monkeypatch.setattr(media, "get_launches", lambda: [])
    monkeypatch.setattr(media, "resolve_launch",
                        lambda code, launches: SimpleNamespace(code="PES-NOV-26") if lancamento else None)
    monkeypatch.setattr(media, "_fetch_all_data", _dados)
    monkeypatch.setattr(media, "_creative_overview",
                        lambda *a, **k: {"meta_rows": [{"ad_code": "AD1", "gasto": 3000.0}], "google_rows": [], "rows": [
                            {"ad_code": "AD1", "gasto": 3000.0}, {"ad_code": "AD9", "gasto": 10.0, "sem_ad_na_plataforma": True}]})
    monkeypatch.setattr(sc, "contagem_leads_a",
                        lambda code, ttl=None: None if leads_a is None else {"por_ad": leads_a, "por_canal_ad": {}})


def test_rota_score_devolve_notas(client_trafego, monkeypatch):
    _fakes_da_rota(monkeypatch, {"AD1": 50})
    r = client_trafego.get("/criativos/score?launch_code=PES-NOV-26")
    assert r.status_code == 200
    j = r.json()
    assert j["pontuavel"] is True and j["por_plataforma"]["meta"]["AD1"]["mediana"] == 60.0 and j["por_plataforma"]["meta"]["AD1"]["nota"] == 50
    assert "AD9" in j["por_plataforma"]["google"]   # gasto do Google casado só pela UTM fica na tabela do Google


def test_rota_score_sem_pesquisa_pontuavel(client_trafego, monkeypatch):
    _fakes_da_rota(monkeypatch, None)
    assert client_trafego.get("/criativos/score?launch_code=PI-JAN-26").json() == {"pontuavel": False}


def test_rota_score_lancamento_inexistente(client_trafego, monkeypatch):
    _fakes_da_rota(monkeypatch, {"AD1": 50}, lancamento=False)
    r = client_trafego.get("/criativos/score?launch_code=XXX")
    assert r.status_code == 200 and r.json() == {"pontuavel": False}


def test_rota_score_falha_devolve_500(client_trafego, monkeypatch):
    _fakes_da_rota(monkeypatch, {"AD1": 50})

    def _boom(code, ttl=None):
        raise RuntimeError("x")

    monkeypatch.setattr(sc, "contagem_leads_a", _boom)
    r = client_trafego.get("/criativos/score?launch_code=PES-NOV-26")
    assert r.status_code == 500 and r.json() == {"erro": "falha ao calcular"}


def test_rota_score_black_codigo_legado(client_trafego, monkeypatch):
    from frontend.routes import media
    _fakes_da_rota(monkeypatch, {"AD1": 50})
    monkeypatch.setattr(media, "resolve_launch", lambda code, launches: SimpleNamespace(code="BV-25"))

    def _nao_deve_chamar(code, ttl=None):
        raise AssertionError("chamada pesada antes do retorno antecipado")

    monkeypatch.setattr(sc, "contagem_leads_a", _nao_deve_chamar)
    r = client_trafego.get("/criativos/score?launch_code=BV-25")
    assert r.status_code == 200 and r.json() == {"pontuavel": False, "motivo": "codigo_legado"}


def test_rota_score_erro_de_leitura_da_plataforma_devolve_500(client_trafego, monkeypatch):
    from frontend.routes import media
    _fakes_da_rota(monkeypatch, {"AD1": 50})

    async def _dados(launch, **k):
        return {"meta": None, "google": None, "vendas": None, "_errors": ["Meta Ads"]}

    monkeypatch.setattr(media, "_fetch_all_data", _dados)
    r = client_trafego.get("/criativos/score?launch_code=PES-NOV-26")
    assert r.status_code == 500 and r.json() == {"erro": "falha ao calcular"}


def test_rota_score_ignora_erro_de_fonte_que_nao_e_gasto(client_trafego, monkeypatch):
    from frontend.routes import media
    _fakes_da_rota(monkeypatch, {"AD1": 50})

    async def _dados(launch, **k):
        return {"meta": None, "google": None, "vendas": None, "_errors": ["TikTok Ads", "Hotmart", "Campanhas de e-mail"]}

    monkeypatch.setattr(media, "_fetch_all_data", _dados)
    r = client_trafego.get("/criativos/score?launch_code=PES-NOV-26")
    assert r.status_code == 200 and r.json()["por_plataforma"]["meta"]["AD1"]["nota"] == 50


def test_rota_score_tem_permissao_de_midia():
    from frontend.auth import ROUTE_PERMISSIONS, _MEDIA
    assert ROUTE_PERMISSIONS["/criativos/score"] == _MEDIA
