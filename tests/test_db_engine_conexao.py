"""Custo por consulta (26/11/26): limite de tempo como SET LOCAL na 1ª consulta da transação e
teste de vida só na conexão parada. Sem banco: cursores e conexões falsos."""
import pytest

from src import db_engine as dbe


class _Dbapi:
    def __init__(self, autocommit=False):
        self.autocommit = autocommit
        self.executados = []
        self.rollbacks = 0
        self.falha = None

    def cursor(self):
        return _Cursor(self)

    def rollback(self):
        self.rollbacks += 1


class _Cursor:
    def __init__(self, conn, name=None):
        self.connection = conn
        self.name = name

    def execute(self, sql):
        if self.connection.falha:
            raise self.connection.falha
        self.connection.executados.append(sql)

    def close(self):
        pass


def test_primeira_consulta_da_transacao_leva_o_limite_e_as_seguintes_nao():
    info, cur = {"timeout_pendente": True}, _Cursor(_Dbapi())
    assert dbe._antes_de_executar(info, cur, "SELECT 1", False, 30000, False) == (
        "SET LOCAL statement_timeout = 30000; SELECT 1")
    assert dbe._antes_de_executar(info, cur, "SELECT 2", False, 30000, False) == "SELECT 2"


def test_autocommit_nao_recebe_prefixo():
    """REFRESH ... CONCURRENTLY / VACUUM não aceitam outro comando na mesma mensagem."""
    info = {"timeout_pendente": True}
    sql = "REFRESH MATERIALIZED VIEW CONCURRENTLY mv_x"
    assert dbe._antes_de_executar(info, _Cursor(_Dbapi(autocommit=True)), sql, False, 30000, False) == sql
    assert "timeout_pendente" not in info


def test_executemany_e_cursor_nomeado_recebem_o_limite_separado():
    for executemany, nome in ((True, None), (False, "cur_servidor")):
        conn = _Dbapi()
        sql = "INSERT INTO t VALUES (%(x)s)"
        out = dbe._antes_de_executar({"timeout_pendente": True}, _Cursor(conn, nome), sql, executemany, 30000, False)
        assert out == sql
        assert conn.executados == ["SET LOCAL statement_timeout = 30000"]


def test_guarda_de_escrita_olha_o_sql_original():
    info = {"timeout_pendente": True}
    with pytest.raises(PermissionError):
        dbe._antes_de_executar(info, _Cursor(_Dbapi()), "DELETE FROM hotmart_clean_oficial", False, 30000, True)
    assert dbe._antes_de_executar({}, _Cursor(_Dbapi()), "SELECT * FROM hotmart_clean_oficial", False, 30000, True)


def test_conexao_usada_ha_pouco_nao_e_testada():
    conn = _Dbapi()
    dbe._testar_conexao_parada(conn, {"usada_em": 100.0}, 100.0 + dbe._PING_SE_PARADA_S - 1)
    dbe._testar_conexao_parada(conn, {}, 999.0)  # conexão nova: acabou de abrir
    assert conn.executados == [] and conn.rollbacks == 0


def test_conexao_parada_e_testada_e_a_morta_e_trocada():
    from sqlalchemy import exc as sa_exc
    conn = _Dbapi()
    dbe._testar_conexao_parada(conn, {"usada_em": 0.0}, dbe._PING_SE_PARADA_S + 1)
    assert conn.executados == ["SELECT 1"] and conn.rollbacks == 1
    morta = _Dbapi()
    morta.falha = OSError("server closed the connection")
    with pytest.raises(sa_exc.DisconnectionError):
        dbe._testar_conexao_parada(morta, {"usada_em": 0.0}, dbe._PING_SE_PARADA_S + 1)


def test_limite_do_processo():
    assert dbe._sql_timeout(30000) == "SET LOCAL statement_timeout = 30000"
