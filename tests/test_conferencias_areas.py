from datetime import date
import sys
from types import SimpleNamespace

import pytest
from openpyxl import Workbook
from PIL import Image

from scripts import conferir_etiquetas as etiquetas, conferir_pecas as pecas
from scripts.ads import listas_cadastrados as listas


def test_etiquetas(tmp_path, monkeypatch, capsys):
    arquivo = tmp_path / "teste.xlsx"
    livro = Workbook()
    aba = livro.active
    aba.title = "Reenvios"
    aba.append(etiquetas.COLUNAS)
    aba.append([None, "Ficticio", "000.000.000-00", "Rua", "1", None, "Centro", "Cidade",
                "SP", "00000-000", "PAC", "kit", 1, date.today(), date.today(),
                "(00) 00000-0000", "teste@example.org", "HP001", None])
    for col in ("N2", "O2"):
        aba[col].number_format = "dd/mm/yyyy"
    livro.save(arquivo)
    assert etiquetas.conferir(arquivo) == (1, {})
    aba["C2"] = 1234
    aba["N2"] = "ontem"
    aba["M2"] = "=1+1"
    livro.save(arquivo)
    antes = arquivo.read_bytes()
    monkeypatch.setattr(sys, "argv", ["teste", str(arquivo)])
    assert etiquetas.main() == 2
    saida = capsys.readouterr().out
    assert all(x in saida for x in ("Linha 2", "CPF", "QUANTIDADE", "DATA DE COMPRA"))
    assert not any(x in saida for x in ("Ficticio", "1234", "example.org"))
    assert arquivo.read_bytes() == antes
    aba["T1"] = "extra"
    livro.save(arquivo)
    assert etiquetas.main() == 1
    aba.title = "Outra"
    livro.save(arquivo)
    assert etiquetas.main() == 1


def test_pecas(tmp_path):
    img = Image.new("RGB", (1080, 1350))
    for card in (1, 2):
        img.save(tmp_path / f"AD001 - PQ - Card {card} - PI-JAN-27 (Feed).png")
    assert pecas.conferir(tmp_path, "PI-JAN-27") == (2, {})
    img.save(tmp_path / "AD001 - PQ - Card 01 - PI-JAN-27 (Feed).jpg")
    img.save(tmp_path / "AD002 - PQ - Curso - PBB-JAN-27 (Story).png")
    img.save(tmp_path / "errado.png")
    total, erros = pecas.conferir(tmp_path, "PI-JAN-27")
    assert total == 5 and len(erros) == 3
    assert "mesmo AD" in str(erros) and "formato esperado Feed" in str(erros)
    assert "lançamento divergente" in str(pecas.conferir(tmp_path, "PBC-JAN-27"))


def test_rotacao_video(tmp_path, monkeypatch):
    monkeypatch.setattr(pecas.shutil, "which", lambda _: "ffprobe")
    info = '{"streams":[{"width":1920,"height":1080,"side_data_list":[{"rotation":90}]}]}'
    monkeypatch.setattr(pecas.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout=info))
    assert pecas.dimensoes(tmp_path / "teste.mp4") == (1080, 1920)


def test_conferencia_local(monkeypatch):
    for nome in ("atualizar", "criar", "pessoas_do_lancamento"):
        monkeypatch.setattr(listas, nome, lambda *a, **kw: pytest.fail("acesso externo"))
    cfg = dict(ate="2099-01-01", meta="a", google=("b", "c"))
    monkeypatch.setattr(listas.P, "LISTAS_CADASTRADOS", {"PI-JAN-27": cfg})
    args = ["teste", "--conferir", "PI-JAN-27"]
    monkeypatch.setattr(sys, "argv", args)
    assert listas.main() == 0
    cfg["google_criada"] = date.today().isoformat()
    assert listas.main() == 2
    cfg.pop("google_criada")
    cfg["google"] = ("somente_conta",)
    assert listas.main() == 2
    cfg["ate"] = "data inválida"
    assert listas.main() == 2
    for opt in (["--criar"], ["--ativos"], ["--status", "abc"]):
        monkeypatch.setattr(sys, "argv", args + opt)
        with pytest.raises(SystemExit):
            listas.main()
