"""Vendas da conta Hotmart Brabo Editora no comercial (30/11/26): a venda HP3169195746 (Black Vitalícia,
vendida pela Editora) não aparecia para reivindicar porque o comercial só lia a `hotmart_oficial`.
Sem banco: conexão falsa que responde pelas declarações exatas do módulo."""
import os

os.environ.setdefault("SUPABASE_DB_URL", "postgresql://smoke:smoke@127.0.0.1:1/smoke")
os.environ.setdefault("SUPABASE_USERS_URL", "postgresql://smoke:smoke@127.0.0.1:1/smoke")

from datetime import date, datetime  # noqa: E402

import frontend.db_readers.comercial as com  # noqa: E402


def _n(sql) -> str:
    return " ".join(str(sql).split())


def _hm(tid, preco_nome, produto="Black Vitalícia 2026", quando="1795826805000"):  # 27/11/26 21:46 SP
    d = {"codigo_da_transacao": tid, "status_da_transacao": "APPROVED", "data_da_transacao": quando,
         "codigo_do_produto": "9017912", "produto": produto, "codigo_do_preco": "p1",
         "nome_deste_preco": preco_nome, "tipo_de_cobranca": None, "metodo_de_pagamento": "CREDIT_CARD",
         "quantidade_de_cobrancas": 1, "valor_de_compra_sem_impostos": 1558.01, "taxa_de_processamento": None,
         "faturamento_liquido": None, "valor_de_compra_com_impostos": 1898.64,
         "quantidade_total_de_parcelas": 12, "ultimo_evento_em": None}
    return tuple(d[k] for k in com._CHAVES_HM)


class _Res:
    def __init__(self, rows):
        self._rows = list(rows)

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def mappings(self):
        return self


class _Conn:
    def __init__(self, respostas):
        self.respostas = {_n(k): v for k, v in respostas.items()}
        self.params: dict[str, dict] = {}

    def execute(self, stmt, params=None):
        s = _n(stmt)
        if s.startswith("SET LOCAL"):
            return _Res([])
        assert s in self.respostas, f"SQL fora do esperado: {s[:100]}"
        self.params[s] = params or {}
        r = self.respostas[s]
        return _Res(r(params or {}) if callable(r) else r)

    def connect(self):
        return self

    begin = connect

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_venda_da_editora_entra_e_repetida_nao_duplica(monkeypatch):
    conn = _Conn({
        com._SQL_HOTMART_PERIODO: [_hm("HP-PRINCIPAL", "Aluno Cartão 12x - COM. LEAD - AT4")],
        com._SQL_EDITORA_PERIODO: [_hm("HP3169195746", "Aluno Cartão 12x"),
                                   _hm("HP-EDI-AT9", "Aluno Cartão 12x - COM. LEAD - AT9"),
                                   _hm("HP-PRINCIPAL", "cópia na Editora")],  # nunca conta duas vezes
        com._SQL_TMB: [],
    })
    monkeypatch.setattr(com, "_get_users_engine", lambda: conn)
    vendas = {v.transacao: v for v in com.ler_vendas(date(2026, 11, 1), date(2026, 11, 30))}
    assert set(vendas) == {"HP-PRINCIPAL", "HP3169195746", "HP-EDI-AT9"}
    assert vendas["HP-PRINCIPAL"].oferta.endswith("AT4")  # a da principal vence
    v = vendas["HP3169195746"]
    assert (v.plataforma, v.codigo_at, v.pago, v.data) == ("hotmart", None, True, datetime(2026, 11, 27, 21, 46, 45))
    assert vendas["HP-EDI-AT9"].codigo_at == "AT9"
    # só o produtor Brabo Editora (a tabela já trouxe linhas da Aprovasim, que estão na principal)
    assert conn.params[_n(com._SQL_EDITORA_PERIODO)]["produtor_editora"] == "Brabo Editora Ltda"


def test_data_e_telefone_procuram_tambem_na_editora():
    for sql in (com.SQL_DATA_DA_VENDA_HOTMART, com.SQL_FONES_HOTMART):
        assert "FROM hotmart_oficial" in sql and "FROM hotmart_editora_oficial" in sql
    assert "produtor_a = :produtor_editora" in com._SQL_EDITORA_PERIODO
    assert "hotmart_editora_oficial" in com._SQL_NOMES
