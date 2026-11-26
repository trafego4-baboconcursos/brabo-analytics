"""
src/db_engine.py — Fábrica compartilhada de engines SQLAlchemy para os dois bancos Supabase.

Usado por etl/db.py (leitura+escrita) e frontend/db.py (leitura, com guard de
escrita nas tabelas somente-leitura). Centraliza pool tuning e statement_timeout
para não divergir entre ETL e frontend.
"""
from __future__ import annotations

import os
from sqlalchemy import create_engine

READONLY_TABLES = {"tmb_clean_oficial", "hotmart_clean_oficial"}

# Analytics DB: pool maior para suportar gather() paralelo (6+ threads simultâneas).
# Operacional: menor pois Supabase hobby tem limite de conexões.
_POOL_CONFIG = {
    "SUPABASE_DB_URL":    {"pool_size": 10, "max_overflow": 5},
    "SUPABASE_USERS_URL": {"pool_size": 3,  "max_overflow": 2},
}


def _limite_statement_timeout_ms() -> int:
    """30 s por padrão. `DB_STATEMENT_TIMEOUT_MS` sobe o teto SÓ no processo que a define — para scripts locais que refazem o
    debriefing de um lançamento grande com cache frio (blocos que levam 30–90 s). Produção não define e segue em 30 s."""
    try:
        v = int(os.environ.get("DB_STATEMENT_TIMEOUT_MS", "30000"))
    except ValueError:
        return 30000
    return v if 1000 <= v <= 600000 else 30000


# ---------------------------------------------------------------- custo por consulta (26/11/26)
# Os dois bancos passam pelo pooler do Supabase em modo transação (porta 6543), a ~0,2 s de ida e
# volta. Antes, cada uso de conexão custava 5 idas e voltas (~1 s): pre-ping (SELECT 1), BEGIN,
# SET statement_timeout no checkout, a consulta e o ROLLBACK da devolução. Agora:
#  - o limite vai como `SET LOCAL statement_timeout` colado na PRIMEIRA consulta de cada
#    transação (mesma ida e volta). LOCAL = só vale naquela transação, que é o que o modo
#    transação do pooler exige (cada transação pode cair num backend diferente);
#  - o teste de vida (SELECT 1) só roda em conexão parada há mais de `_PING_SE_PARADA_S`;
#    a que falha no teste é descartada e o pool abre outra (DisconnectionError).
# Fora do prefixo: conexão em autocommit (REFRESH ... CONCURRENTLY, VACUUM e afins não podem
# ir numa mensagem com outro comando) e cursor nomeado (o DECLARE não aceita dois comandos);
# executemany recebe o SET LOCAL numa execução separada. Conexão bruta (`raw_connection()`)
# não passa pelos eventos de cursor: script que a usa define o próprio limite.
_PING_SE_PARADA_S = 60
_SQL_ESCRITA = ("INSERT", "UPDATE", "DELETE", "TRUNCATE", "DROP", "ALTER")


def _sql_timeout(limite_ms: int) -> str:
    return f"SET LOCAL statement_timeout = {int(limite_ms)}"


def _bloquear_escrita_somente_leitura(statement: str) -> None:
    stmt_upper = statement.strip().upper()
    if stmt_upper.startswith(_SQL_ESCRITA):
        for table in READONLY_TABLES:
            if table.upper() in stmt_upper:
                raise PermissionError(f"Escrita bloqueada: tabela '{table}' é somente leitura.")


def _antes_de_executar(info: dict, cursor, statement: str, executemany: bool,
                       limite_ms: int, readonly_guard: bool) -> str:
    """Guarda de escrita (no SQL original) e o limite de tempo na 1ª consulta da transação.
    Devolve o SQL a executar."""
    if readonly_guard:
        _bloquear_escrita_somente_leitura(statement)
    if not info.pop("timeout_pendente", False):
        return statement
    dbapi = getattr(cursor, "connection", None)
    if getattr(dbapi, "autocommit", False):
        return statement  # sem transação: SET LOCAL não teria efeito e o prefixo quebraria VACUUM/REFRESH
    if executemany or getattr(cursor, "name", None):
        aux = dbapi.cursor() if dbapi is not None else cursor
        aux.execute(_sql_timeout(limite_ms))
        if aux is not cursor:
            aux.close()
        return statement
    return f"{_sql_timeout(limite_ms)}; {statement}"


def _testar_conexao_parada(dbapi_conn, info: dict, agora: float) -> None:
    """Checkout: só testa a conexão que ficou parada; a morta é trocada pelo pool."""
    from sqlalchemy import exc as sa_exc
    usada = info.get("usada_em")
    if usada is None or agora - usada < _PING_SE_PARADA_S:
        return
    try:
        cur = dbapi_conn.cursor()
        cur.execute("SELECT 1")
        cur.close()
        dbapi_conn.rollback()
    except Exception as exc:  # noqa: BLE001 — qualquer falha aqui = conexão inútil
        raise sa_exc.DisconnectionError(f"conexão parada não respondeu: {exc}") from exc


def make_engine(env_var: str, readonly_guard: bool = False):
    """Cria uma engine SQLAlchemy configurada a partir da URL em `env_var`.

    `readonly_guard=True` bloqueia INSERT/UPDATE/DELETE/TRUNCATE/DROP/ALTER
    contra as tabelas em READONLY_TABLES (usado pelo frontend, que só lê essas
    tabelas — quem escreve nelas é o ETL, com readonly_guard=False).
    """
    import time
    from sqlalchemy import event
    from sqlalchemy.engine import URL as SA_URL
    from urllib.parse import urlparse, unquote

    raw = os.environ[env_var]
    p = urlparse(raw)
    pool = _POOL_CONFIG.get(env_var, {"pool_size": 5, "max_overflow": 5})
    os.environ.setdefault("PGCLIENTENCODING", "UTF8")
    eng = create_engine(
        SA_URL.create(
            "postgresql+psycopg2",
            username=unquote(p.username or ""),
            password=unquote(p.password or ""),
            host=p.hostname,
            port=p.port or 5432,
            database=(p.path or "/postgres").lstrip("/"),
        ),
        pool_size=pool["pool_size"], max_overflow=pool["max_overflow"],
        pool_timeout=60, pool_recycle=1800, pool_pre_ping=False,  # teste só da parada (abaixo)
    )

    _LIMITE_MS = _limite_statement_timeout_ms()

    @event.listens_for(eng, "checkin")
    def _marcar_uso(dbapi_conn, connection_record):
        connection_record.info["usada_em"] = time.monotonic()

    @event.listens_for(eng, "checkout")
    def _checkout(dbapi_conn, connection_record, connection_proxy):
        _testar_conexao_parada(dbapi_conn, connection_record.info, time.monotonic())

    @event.listens_for(eng, "begin")
    def _nova_transacao(conn):
        conn.info["timeout_pendente"] = True

    @event.listens_for(eng, "before_cursor_execute", retval=True)
    def _antes(conn, cursor, statement, parameters, context, executemany):
        return _antes_de_executar(conn.info, cursor, statement, executemany,
                                  _LIMITE_MS, readonly_guard), parameters
    return eng
