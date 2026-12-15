"""
ETL: Active Campaign — quem abriu e quem clicou cada campanha → Supabase
(tabela: ac_campaign_engajamento)

A tabela `ac_campaigns` só guarda o agregado (envios, aberturas, cliques), o que
impede cruzar e-mail com venda. Aqui a coleta desce ao contato: para cada
campanha do lançamento, /campaigns/{id}/links devolve os links, e
/linkData?filters[linkid]= devolve quem tocou em cada um.

O link cuja URL é literalmente "open" não é link: é o pixel de abertura. Sem
separar os dois, a contagem de "clique" fica 10-30x inflada — a campanha
"Agenda de Mentoria" de 01/09/26 tem 0 cliques reais e 2.232 aberturas.

O contact_id casa 1:1 com leads.id (é o mesmo id do AC), e o e-mail é resolvido
AQUI, não na página: `leads` tem 3,97 milhões de linhas e um lookup por PK custa
~4 ms com cache frio, então cruzar os 36 mil contatos do PI-AGO-26 a cada
carregamento daria ~150 s e estourava o statement timeout. Gravando o e-mail na
própria linha, a página lê uma tabela só (106 mil linhas) e nunca toca em `leads`.

Uso:
  python etl/etl_ac_engajamento.py --api                          # lançamentos recentes
  python etl/etl_ac_engajamento.py --api --launch-code PES-SET-26
  python etl/etl_ac_engajamento.py --api --launch-code PI-AGO-26 --tudo   # recoleta o antigo
"""
import argparse
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent))
from constants import ac_keywords
from db import get_engine
from http_retry import http_get
from logger import get_logger

load_dotenv()

logger = get_logger("etl.ac_engajamento")

TABLE = "ac_campaign_engajamento"
# Cliques e aberturas continuam pingando depois que o carrinho fecha.
DIAS_APOS_FIM = 45
# Campanha enviada há mais de tanto tempo só é coletada uma vez: abertura e
# clique já pararam de se mover, e recoletar tudo não cabe no timeout do
# run_all.py (ver campanhas_do_lancamento).
JANELA_RECOLETA_DIAS = 14


def _ac_get(path: str, **params) -> dict:
    base_url = os.environ["AC_API_URL"].rstrip("/")
    if "/api/3" not in base_url:
        base_url += "/api/3"
    r = http_get(base_url + "/" + path, headers={"Api-Token": os.environ["AC_API_KEY"]}, params=params)
    return r.json()


def _paginate(path: str, key: str, **params) -> list[dict]:
    out, offset = [], 0
    while True:
        batch = _ac_get(path, limit=100, offset=offset, **params).get(key, [])
        out.extend(batch)
        if len(batch) < 100:
            break
        offset += 100
    return out


def launches_to_process(launch_code: str | None) -> list[str]:
    if launch_code:
        return [launch_code.upper()]
    engine = get_engine()
    limite = date.today() - timedelta(days=DIAS_APOS_FIM)
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT codigo FROM dim_lancamentos WHERE data_fim >= :lim AND data_inicio <= CURRENT_DATE ORDER BY data_inicio"),
            {"lim": limite},
        ).fetchall()
    return [r[0] for r in rows if re.match(r"^(PBB|PBC|PES|PI)-", str(r[0] or ""), re.IGNORECASE)]


def campanhas_do_lancamento(code: str, tudo: bool = False) -> list[tuple[str, str]]:
    """[(campaign_id, nome)] a coletar — janela do lançamento + produto no nome.

    Por padrão só volta em campanha **recente ou ainda não coletada**. Um
    lançamento fica na janela por 45 dias depois de fechar (clique tardio existe),
    mas recoletar tudo de hora em hora custa 24 min só no PI-AGO-26 — acima do
    timeout de 900 s do run_all.py, ou seja, o scheduler mataria a fonte no meio
    e ela nunca terminaria. Abertura em e-mail de 30 dias atrás não se move mais;
    `--tudo` força a recoleta completa quando for preciso.
    """
    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.execute(
            text("""
                SELECT c.id, c.nome_campanha, DATE(c.data_envio) AS envio
                FROM ac_campaigns c
                JOIN dim_lancamentos l ON l.codigo = :code
                WHERE DATE(c.data_envio) BETWEEN l.data_inicio AND l.data_fim
                ORDER BY c.data_envio DESC
            """),
            {"code": code},
        ).fetchall()
        try:
            ja_tem = {
                str(r[0]) for r in conn.execute(
                    text("SELECT DISTINCT campaign_id FROM ac_campaign_engajamento WHERE lancamento_codigo = :c AND email IS NOT NULL"),
                    {"c": code},
                )
            }
        except Exception:
            # Primeira execução: a tabela ainda não existe. Cair pra "coletar
            # tudo" é o lado seguro do erro — custa tempo, não perde dado.
            logger.debug("%s: sem coleta anterior em %s", code, TABLE)
            ja_tem = set()

    kws = ac_keywords(code)
    corte = date.today() - timedelta(days=JANELA_RECOLETA_DIAS)
    alvo, pulados = [], 0
    for cid, nome, envio in rows:
        if not any(k in (nome or "").lower() for k in kws):
            continue
        recente = envio is not None and envio >= corte
        if tudo or recente or str(cid) not in ja_tem:
            alvo.append((str(cid), nome or ""))
        else:
            pulados += 1
    if pulados:
        logger.info("%s: %d campanhas já coletadas e com mais de %d dias — mantidas como estão.",
                    code, pulados, JANELA_RECOLETA_DIAS)
    return alvo


# Lookup por PK em `leads` (3,97 M linhas) custa ~4 ms com cache quente e muito
# mais em página fria — contato antigo, que é a maioria aqui. Lotes de 500 com o
# statement_timeout elevado: os 30 s padrão de src/db_engine.py são o limite certo
# pra uma página web, não pra um job de fundo que ninguém está esperando.
LOTE_EMAIL = 500
TIMEOUT_LOTE_MS = 300_000


def emails_dos_contatos(contact_ids: set[str]) -> dict[str, str]:
    """contact_id → e-mail normalizado, resolvido em lotes contra `leads`.

    Estoura em vez de devolver mapa parcial: linha sem e-mail some do cruzamento
    com venda sem avisar ninguém, e o número apareceria menor na página sem
    nenhum sinal de que faltou dado.
    """
    engine = get_engine()
    # Ordem numérica, não lexicográfica ('12567' < '1000107' como texto): ids
    # próximos caem em páginas próximas do índice, o que torna a varredura bem
    # menos aleatória.
    ids = sorted(contact_ids, key=lambda x: (len(x), x))
    out: dict[str, str] = {}
    with engine.connect() as conn:
        conn.execute(text(f"SET statement_timeout = {TIMEOUT_LOTE_MS}"))
        for i in range(0, len(ids), LOTE_EMAIL):
            lote = ids[i:i + LOTE_EMAIL]
            for cid, email in conn.execute(
                text("SELECT id, LOWER(TRIM(email)) FROM leads WHERE id = ANY(:ids)"),
                {"ids": lote},
            ):
                if email:
                    out[str(cid)] = email
    logger.info("e-mail resolvido para %d de %d contatos", len(out), len(ids))
    return out


def engajamento(code: str, campanhas: list[tuple[str, str]]) -> pd.DataFrame:
    registros: dict[tuple[str, str], dict] = {}
    now = datetime.now(timezone.utc).isoformat()
    for camp_id, nome in campanhas:
        n_ab = n_cl = 0
        for lk in _ac_get(f"campaigns/{camp_id}/links").get("links", []):
            abertura = str(lk.get("link") or "").strip().lower() == "open"
            for r in _paginate("linkData", "linkData", **{"filters[linkid]": str(lk["id"])}):
                cid = r.get("contact")
                if not cid:
                    continue
                reg = registros.setdefault((camp_id, str(cid)), {
                    "lancamento_codigo": code,
                    "campaign_id": camp_id,
                    "campaign_name": nome,
                    "contact_id": str(cid),
                    "email": None,
                    "abriu": False,
                    "clicou": False,
                    "updated_at": now,
                })
                if abertura:
                    if not reg["abriu"]:
                        n_ab += 1
                    reg["abriu"] = True
                else:
                    if not reg["clicou"]:
                        n_cl += 1
                    reg["clicou"] = True
        logger.info("%s: campanha %s — %d abriram, %d clicaram (%s)", code, camp_id, n_ab, n_cl, nome[:40])
    if not registros:
        return pd.DataFrame()
    mapa = emails_dos_contatos({cid for _, cid in registros})
    for (_, cid), reg in registros.items():
        reg["email"] = mapa.get(cid)
    return pd.DataFrame(list(registros.values()))


def upsert(code: str, df: pd.DataFrame) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text(f"""
            CREATE TABLE IF NOT EXISTS {TABLE} (
                lancamento_codigo TEXT NOT NULL,
                campaign_id       TEXT NOT NULL,
                campaign_name     TEXT,
                contact_id        TEXT NOT NULL,
                email             TEXT,
                abriu             BOOLEAN NOT NULL DEFAULT FALSE,
                clicou            BOOLEAN NOT NULL DEFAULT FALSE,
                updated_at        TIMESTAMPTZ DEFAULT NOW(),
                PRIMARY KEY (lancamento_codigo, campaign_id, contact_id)
            )
        """))
        conn.execute(text(f"ALTER TABLE {TABLE} ADD COLUMN IF NOT EXISTS email TEXT"))
        conn.execute(text(f"CREATE INDEX IF NOT EXISTS idx_{TABLE}_lanc ON {TABLE} (lancamento_codigo)"))
        # A página filtra por e-mail de comprador direto aqui, sem passar por `leads`.
        conn.execute(text(f"CREATE INDEX IF NOT EXISTS idx_{TABLE}_email ON {TABLE} (email)"))
        if df.empty:
            logger.warning("%s: nenhum engajamento encontrado — tabela mantida como está.", code)
            return
        # Apaga só as campanhas que estão sendo regravadas. Um DELETE do
        # lançamento inteiro levaria junto as campanhas antigas que
        # campanhas_do_lancamento() decidiu não recoletar.
        conn.execute(
            text(f"DELETE FROM {TABLE} WHERE lancamento_codigo = :c AND campaign_id = ANY(:ids)"),
            {"c": code, "ids": sorted(df["campaign_id"].astype(str).unique().tolist())},
        )
    df.to_sql(TABLE, engine, if_exists="append", index=False, method="multi", chunksize=1000)
    logger.info("%s: %d linhas gravadas em '%s' (%d abriram, %d clicaram)",
                code, len(df), TABLE, int(df["abriu"].sum()), int(df["clicou"].sum()))


def main():
    parser = argparse.ArgumentParser(description="ETL Active Campaign — abertura/clique por contato")
    parser.add_argument("--api", action="store_true", required=True)
    parser.add_argument("--launch-code", metavar="CODE")
    parser.add_argument("--dry-run", action="store_true", help="coleta e relata, não grava")
    parser.add_argument("--tudo", action="store_true",
                        help="recoleta todas as campanhas do lançamento, inclusive as antigas já gravadas")
    args = parser.parse_args()

    codes = launches_to_process(args.launch_code)
    if not codes:
        logger.info("Nenhum lançamento ativo/recente pra processar.")
        return
    for code in codes:
        campanhas = campanhas_do_lancamento(code, tudo=args.tudo)
        if not campanhas:
            logger.info("%s: nada novo pra coletar — pulando.", code)
            continue
        logger.info("%s: %d campanhas", code, len(campanhas))
        df = engajamento(code, campanhas)
        if args.dry_run:
            logger.info("%s (dry-run): %d linhas, %d aberturas, %d cliques — nada gravado.",
                        code, len(df), int(df["abriu"].sum()) if not df.empty else 0,
                        int(df["clicou"].sum()) if not df.empty else 0)
            continue
        upsert(code, df)


if __name__ == "__main__":
    main()
