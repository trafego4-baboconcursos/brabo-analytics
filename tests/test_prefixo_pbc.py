"""PBC (Projeto Bancário, Caixa + BB) é o código do lançamento do BB desde o PBC-JAN-27.

É o mesmo produto do PBB: mesmo acesso, mesmas contas, mesmo histórico. Estes testes
garantem que um código PBC é reconhecido em todo lugar que antes só aceitava PBB.
"""
import re
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "etl"))

from src.constants import PRODUCT_BY_PREFIX, ac_keywords, prefixo_produto, prefixos_do_produto  # noqa: E402


@pytest.mark.parametrize("codigo, esperado", [
    ("PBC-JAN-27", "PBB"), ("pbc-jan-27", "PBB"), ("PBB-AGO-26", "PBB"),
    ("PI-NOV-26", "PI"), ("PES-SET-26", "PES"), ("BV-26", "BV"), ("", ""), (None, ""),
])
def test_prefixo_produto(codigo, esperado):
    assert prefixo_produto(codigo) == esperado


def test_prefixos_do_produto():
    assert prefixos_do_produto("PBB") == ["PBB", "PBC"]
    assert prefixos_do_produto("PBC") == ["PBB", "PBC"]
    assert prefixos_do_produto("PI") == ["PI"]


def test_produto_e_palavras_do_ac_iguais_ao_bb():
    assert PRODUCT_BY_PREFIX["PBC"] == PRODUCT_BY_PREFIX["PBB"]
    assert ac_keywords("PBC-JAN-27") == ac_keywords("PBB-AGO-26")


NOMES = [
    ("[MA][cadastro][captação][quente][principal][PBC-JAN-27][04.01.27]", "PBC-JAN-27"),
    ("[GA][pré-qualificação][frio][PBC-JAN-27][21.12.26]", "PBC-JAN-27"),
    ("[GA][captação][quente][principal][PBB-AGO-26][03.08.26]", "PBB-AGO-26"),
]


@pytest.mark.parametrize("modulo", ["etl_meta_ads", "etl_google_ads", "etl_active_campaign"])
@pytest.mark.parametrize("nome, esperado", NOMES)
def test_etls_extraem_codigo_pbc(modulo, nome, esperado):
    mod = __import__(modulo)
    assert mod.extract_launch_code(nome) == esperado


@pytest.mark.parametrize("nome, esperado", NOMES)
def test_launch_resolver(nome, esperado):
    import launch_resolver as lr
    assert lr.extract_code_from_text(nome) == esperado
    assert lr.extract_prefix(nome) == "PBB"   # janela por produto: PBB e PBC juntos


@pytest.mark.parametrize("nome, esperado", NOMES)
def test_regex_do_trigger_aceita_pbc(nome, esperado):
    import historico_utm_trigger as ht
    regex_py = ht.REGEX_CODIGO.replace(r"\y", r"\b")
    m = re.search(regex_py, nome, re.IGNORECASE)
    assert m and m.group(0).upper() == esperado


def test_usuario_do_bb_ve_o_pbc():
    from frontend.auth import _filter_launches_for_user
    lancs = [SimpleNamespace(code=c) for c in ("PBC-JAN-27", "PBB-AGO-26", "PI-NOV-26")]
    vistos = _filter_launches_for_user(lancs, {"products": ["PBB"]})
    assert [l.code for l in vistos] == ["PBC-JAN-27", "PBB-AGO-26"]


def test_comercial_classifica_pbc_como_bb():
    from frontend.services.comercial.regras import janela_reativa
    j = janela_reativa("PBC-JAN-27", date(2027, 1, 18), ["6857021"], ["29396"])
    assert j.projeto == "BB"


def test_scripts_de_ads_reconhecem_pbc():
    from scripts.ads.meta import expert_do_nome
    from scripts.ads.publicos import produto_do_nome
    nome = "[MA][cadastro][captação][quente][PBC-JAN-27][04.01.27]"
    assert expert_do_nome(nome) == "felipe"
    assert produto_do_nome(nome) == "PBB"
