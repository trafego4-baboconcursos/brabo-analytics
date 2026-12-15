"""
ETL: Active Campaign → Supabase (tabela: leads)

Dois modos de operação:

  1. CSV (recomendado para cargas históricas — rápido, sem limite de API):
       python etl/etl_active_campaign.py --from-csv "analises/[PBB-ABR-26]/Active Campaign/active-campaign-pbb-abr-26.csv"

  2. API (para sincronização incremental, funciona melhor em listas pequenas):
       python etl/etl_active_campaign.py --api --since 2026-04-01 --until 2026-04-30
       python etl/etl_active_campaign.py --api --discover-fields   # lista IDs dos campos UTM
"""
import os
import sys
import argparse
import re
import pandas as pd
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import logging
from psycopg2.extras import execute_values
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type, before_sleep_log
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent))
from db import get_engine
from logger import get_logger
from http_retry import http_get
from validation import validate_dataframe

load_dotenv()

logger = get_logger("etl.ac")

# ── Função auxiliar de extração do código de lançamento ─────────────────────
def extract_launch_code(campaign_name: str) -> str | None:
    if pd.isna(campaign_name) or not campaign_name:
        return None
    # BV (Black) é código de 2 partes (BV-26), sem mês — diferente do PREFIXO-MÊS-AA
    # dos lançamentos normais. Mesmo regex já usado em etl_meta_ads/etl_google_ads;
    # os dois ETLs do AC tinham ficado com o padrão antigo, o que deixava os leads
    # da Black sem lancamento_codigo (achado 28/09/26, item 84 do MUDANCAS_BV-26).
    match = re.search(r'\b(?:(?:PBB|PBC|PES|PI)-\w{3}|BV)-\d{2}\b', str(campaign_name), re.IGNORECASE)
    if match:
        return match.group(0).upper()
    return None

def extract_launch_code_from_path(filepath: str) -> str | None:
    match = re.search(r'\[(PBB|PBC|PES|PI)-\w{3}-\d{2}\]', str(filepath), re.IGNORECASE)
    if match:
        return match.group(0).strip("[]").upper()
    match = re.search(r'(PBB|PBC|PES|PI)-\w{3}-\d{2}', str(filepath), re.IGNORECASE)
    if match:
        return match.group(0).upper()
    return None

# ── Mapeamento das colunas do export CSV do Active Campaign ──────────────────
# Colunas identificadas no export real da Brabo Concursos
CSV_COLUMN_MAP = {
    "ID":             "id",
    "Email":          "email",
    "Nome":           "nome",
    "Sobrenome":      "sobrenome",
    "Número de telefone": "phone",
    "Numero de telefone": "phone",   # fallback para encoding alternativo
    "Data da criação": "created_at",
    "Data da criacão": "created_at",   # fallback para encoding alternativo
    "*Utm_campaign":  "utm_campaign",
    "*Utm_source":    "utm_source",
    "*Utm_medium":    "utm_medium",
    "*Utm_content":   "utm_content",
    "*Utm_term":      "utm_term",
}

# ── IDs dos campos customizados de UTM (modo API) ───────────────────────────
# Execute com --discover-fields para ver os IDs e preencha o .env
UTM_FIELD_IDS = {
    "utm_campaign": int(os.getenv("AC_FIELD_UTM_CAMPAIGN") or "0"),
    "utm_source":   int(os.getenv("AC_FIELD_UTM_SOURCE") or "0"),
    "utm_medium":   int(os.getenv("AC_FIELD_UTM_MEDIUM") or "0"),
    "utm_content":  int(os.getenv("AC_FIELD_UTM_CONTENT") or "0"),
    "utm_term":     int(os.getenv("AC_FIELD_UTM_TERM") or "0"),
    # Click IDs (campos criados na conta em ago/26; IDs via --discover-fields)
    "gclid":        int(os.getenv("AC_FIELD_GCLID") or "24"),
    "fbclid":       int(os.getenv("AC_FIELD_FBCLID") or "25"),
    "ttclid":       int(os.getenv("AC_FIELD_TTCLID") or "26"),
    # IDs reais de anúncio/plataforma vindos da UTM padrão (vk_source/vk_ad_id)
    "vk_source":    int(os.getenv("AC_FIELD_VK_SOURCE") or "9"),
    "vk_ad_id":     int(os.getenv("AC_FIELD_VK_AD_ID") or "10"),
}

TABLE = "leads"
_PAGINA = 100     # máximo que a API do AC devolve por chamada em /contacts
_PARALELO = 5     # páginas em voo ao mesmo tempo (ver load_from_api)


# ─────────────────────────────────────────────────────────────────────────────
# Modo CSV
# ─────────────────────────────────────────────────────────────────────────────

def load_from_csv(filepath: str, launch_code: str | None = None) -> pd.DataFrame:
    """Lê o export CSV do Active Campaign e retorna DataFrame normalizado."""
    df = pd.read_csv(filepath, dtype=str, low_memory=False)

    # Seleciona e renomeia apenas as colunas que existem no CSV
    present = {k: v for k, v in CSV_COLUMN_MAP.items() if k in df.columns}
    df = df[list(present.keys())].rename(columns=present)

    df["email"] = df["email"].str.lower().str.strip()
    df["id"]    = df["id"].astype(str)

    # Converte data de criação para ISO — o export do Active Campaign (conta
    # hospedada em api-us1.com) já vem em "YYYY-MM-DD HH:MM:SS" (formato
    # fechado, sem ambiguidade). dayfirst=True quebrava isso: o pandas troca
    # mês e dia mesmo em datas ISO quando o dia é <=12 (ex.: "2026-05-12" virava
    # 2026-12-05), e descarta a linha inteira (NaT) quando o dia é >12 (o "mês"
    # resultante fica inválido) — achado em 02/09/26 no PI-AGO-26: ~108 mil
    # leads com created_at nulo e outros milhares com data errada por causa
    # disso. Formato explícito é mais rápido e não tem essa ambiguidade.
    if "created_at" in df.columns:
        df["created_at"] = pd.to_datetime(df["created_at"], format="%Y-%m-%d %H:%M:%S", errors="coerce")

    # Adiciona colunas ausentes como nulo para compatibilidade com o schema
    for col in ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "gclid", "fbclid", "ttclid", "vk_source", "vk_ad_id", "nome", "sobrenome", "phone"]:
        if col not in df.columns:
            df[col] = None

    df["nome"] = df["nome"].str.strip() if df["nome"].notna().any() else df["nome"]
    df["sobrenome"] = df["sobrenome"].str.strip() if df["sobrenome"].notna().any() else df["sobrenome"]
    # Normaliza telefone: mantém só dígitos (remove DDI/formatação) para facilitar match
    df["phone"] = df["phone"].fillna("").astype(str).str.replace(r"\D", "", regex=True)
    df["phone"] = df["phone"].apply(lambda v: v[-11:] if len(v) >= 10 else None)

    # Extrai o código do lançamento
    df["lancamento_codigo"] = df["utm_campaign"].apply(extract_launch_code)
    fallback_code = extract_launch_code_from_path(filepath)
    if fallback_code:
        df["lancamento_codigo"] = df["lancamento_codigo"].fillna(fallback_code)
    if launch_code:
        df = df[df["lancamento_codigo"] == launch_code.upper()].copy()

    df["updated_at"] = datetime.now(timezone.utc).isoformat()

    # Mantém registros com utm_content OU utm_term preenchido
    # (UTMs antigas: ad name em utm_content; UTMs novas pbb-abr-26+: ad name em utm_term)
    has_content = df["utm_content"].notna() & (df["utm_content"] != "")
    has_term    = df["utm_term"].notna()    & (df["utm_term"]    != "")
    df = df[has_content | has_term].copy()
    return df


# ─────────────────────────────────────────────────────────────────────────────
# Modo API
# ─────────────────────────────────────────────────────────────────────────────

def _ac_headers() -> dict:
    return {"Api-Token": os.environ["AC_API_KEY"]}


def _ac_get(path: str, **params) -> dict:
    base_url = os.environ["AC_API_URL"].rstrip("/")
    if "/api/3" not in base_url:
        base_url += "/api/3"
    url = base_url + "/" + path
    r = http_get(url, headers=_ac_headers(), params=params)
    return r.json()


def discover_fields():
    """Imprime todos os custom fields para identificar os IDs de UTM."""
    data = _ac_get("fields", limit=100)
    print(f"\n{'ID':>6}  {'Título'}")
    print("─" * 40)
    for f in data.get("fields", []):
        print(f"  {f['id']:>4}  {f['title']}")


# Tags de lançamento do AC: "[PRODUTO] [LANÇAMENTO] [CÓDIGO]"
# (ex: "[INSS] [LANÇAMENTO] [PI-AGO-26]"). São cumulativas — o contato nunca
# perde a tag do lançamento anterior — então elas são o histórico que a tabela
# `leads` não guarda (lá o lancamento_codigo é sobrescrito a cada recadastro).
# Conferido contra as 1.932 tags da conta: 31 casam, uma por código, indo até
# abr/2024. O marcador [LANÇAMENTO] é o que separa essas de tags que só citam
# o código sem ser cadastro (ex: "[INSS][PDF][PI-AGO-26]").
_LAUNCH_TAG_RE = re.compile(
    r"\[LAN[CÇ]AMENTO\]\s*\[([A-Z]{2,4}-[A-Z]{3}-\d{2})\]", re.IGNORECASE
)

# A Black (BV) tem DUAS grafias de tag, as duas -> BV-YY (conferido na conta em
# 28/09/26): o cadastro do lançamento é "[BLACK] [LANÇAMENTO] [VITALICIA-2026]"
# (261 contatos; VITALICIA-2025 = 26.242) e o evento é "[BASE-FORTE-BV-26]"
# (308 contatos; BV-25 = 2.307). Nenhuma casa no _LAUNCH_TAG_RE: a primeira usa
# o ano cheio (VITALICIA-2026), a segunda é código de 2 partes (BV-26).
_BLACK_TAG_RE = re.compile(r"\[BASE-FORTE-(BV-\d{2})\]", re.IGNORECASE)
_VITALICIA_TAG_RE = re.compile(r"\[VITALICIA-\d{2}(\d{2})\]", re.IGNORECASE)


def _launch_code_from_tag(tag_name: str) -> str | None:
    t = tag_name or ""
    m = _LAUNCH_TAG_RE.search(t)
    if m:
        return m.group(1).upper()
    m = _BLACK_TAG_RE.search(t)
    if m:
        return m.group(1).upper()
    m = _VITALICIA_TAG_RE.search(t)  # VITALICIA-2026 -> BV-26 (2 últimos dígitos do ano)
    if m:
        return f"BV-{m.group(1)}"
    return None


@retry(
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=2, min=2, max=30),
    retry=retry_if_exception_type(OperationalError),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def _exec_chunk(engine, sql: str, chunk: list[tuple]) -> None:
    """Um INSERT multi-linha por bloco (`sql` tem um único %s no lugar do VALUES).

    Antes era conn.execute(text, lista) = executemany = uma ida ao banco POR
    LINHA. Em 03/11/26 a captação do PI-NOV-26/PES-NOV-26 (formulário + fluxo
    de e-mail entrando 50 mil contatos num domingo) fez a janela de 3 dias virar
    84 mil contatos (~235 mil pares contato×lançamento): ~15 ms por ida deu
    mais de 1 h só de escrita e o ciclo passou a estourar o timeout de 30 min.
    Com um statement por bloco de 1000 linhas o mesmo volume grava em segundos.
    Os triggers de leads são FOR EACH STATEMENT com tabela de transição, então
    veem as mesmas linhas de qualquer jeito."""
    with engine.begin() as conn:
        execute_values(conn.connection.cursor(), sql, chunk, page_size=len(chunk) or 1)


def _upsert_lead_lancamentos(lanc_por_contato: dict[tuple[str, str], str]) -> None:
    """Grava o histórico contato × lançamento vindo das tags do AC."""
    if not lanc_por_contato:
        return
    engine = get_engine()
    linhas = [(cid, code, cdate) for (cid, code), cdate in lanc_por_contato.items()]
    sql = """
        INSERT INTO lead_lancamentos (contact_id, lancamento_codigo, tagged_at)
        VALUES %s
        ON CONFLICT (contact_id, lancamento_codigo) DO UPDATE
            SET tagged_at = COALESCE(EXCLUDED.tagged_at, lead_lancamentos.tagged_at)
    """
    # Mesmo problema de conexão derrubada em cargas grandes documentado em
    # _upsert_batch (achado 02/09/26); cada bloco de 1000 é atômico, então
    # re-tentar só o bloco que falhou é seguro.
    for i in range(0, len(linhas), 1000):
        _exec_chunk(engine, sql, linhas[i:i + 1000])
    logger.info("lead_lancamentos: %d pares contato×lançamento gravados.", len(linhas))


def load_from_api(since: str, until: str) -> pd.DataFrame:
    """Busca contatos atualizados no período via API com seus campos UTM.

    Usa updated_after/updated_before para capturar contatos que se
    cadastraram em lançamentos anteriores mas atualizaram seus UTMs no
    período — o que created_after perdia.

    Os field values vêm embutidos na resposta de contatos via include=fieldValues,
    evitando o custo de paginar toda a tabela fieldValues da conta.
    """
    missing = [k for k, v in UTM_FIELD_IDS.items() if v == 0]
    if missing:
        logger.warning("Campos UTM não configurados no .env: %s", missing)
        logger.warning("Execute: python etl/etl_active_campaign.py --api --discover-fields")

    # ID numérico → nome UTM para lookup rápido
    field_id_to_utm = {str(v): k for k, v in UTM_FIELD_IDS.items() if v != 0}

    fv_by_contact: dict[str, dict[str, str]] = {}
    # (contact_id, lancamento_codigo) -> tagged_at, pra lead_lancamentos.
    # Coletado aqui dentro do laço porque o filtro de UTM lá embaixo descarta
    # contatos sem utm_content/utm_term — mas a tag de lançamento deles vale
    # igual pro histórico.
    tags_por_id: dict[str, str] = {}
    lanc_por_contato: dict[tuple[str, str], str] = {}
    contacts: list = []

    def _pagina(offset: int) -> dict:
        return _ac_get(
            "contacts",
            limit=_PAGINA,
            offset=offset,
            # contactTags.tag vem de carona na mesma paginação: pedir as tags
            # por /contacts?tagid=N seria uma varredura separada de centenas de
            # milhares de contatos por lançamento.
            include="fieldValues,contactTags.tag",
            **{
                "filters[updated_after]":  f"{since}T00:00:00",
                "filters[updated_before]": f"{until}T23:59:59",
            },
        )

    def _absorver(data: dict) -> None:
        # Sempre no thread principal, na ordem das páginas: os dicts não são
        # protegidos por lock e a ordem decide quem ganha em chave repetida.
        contacts.extend(data.get("contacts", []))
        for fv in data.get("fieldValues", []):
            cid  = fv.get("contact")
            fid  = str(fv.get("field"))
            val  = fv.get("value", "")
            name = field_id_to_utm.get(fid)
            if name and cid:
                fv_by_contact.setdefault(cid, {})[name] = val
        for t in data.get("tags", []):
            code = _launch_code_from_tag(t.get("tag", ""))
            if code:
                tags_por_id[str(t.get("id"))] = code
        for ct in data.get("contactTags", []):
            code = tags_por_id.get(str(ct.get("tag")))
            cid = ct.get("contact")
            if code and cid:
                lanc_por_contato[(str(cid), code)] = ct.get("cdate")

    # Paginação em paralelo. Numa captação a janela de 3 dias passa de 150 mil
    # contatos (03/11/26: 159 mil "updated" num dia só, porque toda campanha
    # enviada atualiza o contato), e a API responde cada página em 1-2 s:
    # sequencial dava 50 min, acima do timeout do ciclo. O total vem no `meta`
    # da primeira página; as demais são pedidas por offset em _PARALELO threads,
    # bem abaixo do rate limit da conta (500 req/min). Offset sobre uma lista
    # que muda durante a leitura pode repetir ou pular contato nas bordas das
    # páginas — repetição o upsert resolve (drop_duplicates + ON CONFLICT), e o
    # que escapar entra na rodada seguinte, igual já era na leitura sequencial.
    primeira = _pagina(0)
    _absorver(primeira)
    total = int(primeira.get("meta", {}).get("total", 0))
    offsets = list(range(_PAGINA, total, _PAGINA))
    if offsets:
        with ThreadPoolExecutor(max_workers=_PARALELO) as pool:
            for data in pool.map(_pagina, offsets):
                _absorver(data)
    logger.info("Paginação concluída: %d contatos em %d páginas (total informado pela API: %d).",
                len(contacts), 1 + len(offsets), total)

    _upsert_lead_lancamentos(lanc_por_contato)

    if not contacts:
        return pd.DataFrame()

    logger.info("%d contatos atualizados no período.", len(contacts))

    records = []
    for c in contacts:
        cid          = c["id"]
        utms         = fv_by_contact.get(cid, {})
        utm_campaign = utms.get("utm_campaign")
        utm_content  = utms.get("utm_content")
        utm_term     = utms.get("utm_term")
        phone = re.sub(r"\D", "", c.get("phone") or "")
        records.append({
            "id":                cid,
            "email":             c.get("email", "").lower().strip(),
            "nome":              (c.get("firstName") or "").strip() or None,
            "sobrenome":         (c.get("lastName") or "").strip() or None,
            "phone":             phone[-11:] if len(phone) >= 10 else None,
            "created_at":        c.get("cdate"),
            "utm_campaign":      utm_campaign,
            "lancamento_codigo": extract_launch_code(utm_campaign) if utm_campaign else None,
            "utm_source":        utms.get("utm_source"),
            "utm_medium":        utms.get("utm_medium"),
            "utm_content":       utm_content,
            "utm_term":          utm_term,
            "gclid":             utms.get("gclid") or None,
            "fbclid":            utms.get("fbclid") or None,
            "ttclid":            utms.get("ttclid") or None,
            "vk_source":         utms.get("vk_source") or None,
            "vk_ad_id":          utms.get("vk_ad_id") or None,
            "updated_at":        datetime.now(timezone.utc).isoformat(),
        })

    df = pd.DataFrame(records)
    # Mantém registros com utm_content OU utm_term preenchido
    # (PBB-JUN-26 em diante usa utm_term para o código AD)
    has_content = df["utm_content"].notna() & (df["utm_content"] != "")
    has_term    = df["utm_term"].notna()    & (df["utm_term"]    != "")
    df = df[has_content | has_term].copy()
    # Um contato pode mudar de página na paginação por offset se for atualizado
    # entre uma chamada e outra (updated_after/before), aparecendo duas vezes.
    df = df.drop_duplicates(subset="id", keep="last")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# Upsert no Supabase
# ─────────────────────────────────────────────────────────────────────────────

_AC_REQUIRED_COLS = ["id", "email", "created_at", "lancamento_codigo"]

# Cargas grandes (200k+ leads, ex.: reload de lançamento inteiro via CSV) têm
# derrubado a conexão com o Supabase no meio do processo (server closed the
# connection unexpectedly) — achado em 02/09/26 reprocessando o PI-AGO-26.
# Cada lote é uma transação só, então um retry simples no lote que falhou é
# seguro: o ON CONFLICT torna o INSERT idempotente — não duplica nem perde linha.
@retry(
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=2, min=2, max=30),
    retry=retry_if_exception_type(OperationalError),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def _upsert_batch(engine, chunk: list[tuple], col_list: str, update_set: str) -> None:
    # Um statement multi-linha por bloco (ver _exec_chunk): era uma ida ao
    # banco por lead, e 84 mil leads não cabiam no timeout do ciclo (03/11/26).
    _exec_chunk(
        engine,
        f"INSERT INTO {TABLE} ({col_list}) VALUES %s ON CONFLICT (id) DO UPDATE SET {update_set}",
        chunk,
    )


def upsert(df: pd.DataFrame, label: str = ""):
    """INSERT ... ON CONFLICT (id) DO UPDATE, um lote por transação.

    Só escreve as colunas do DataFrame. Coluna que existe na tabela e não vem
    no DataFrame fica INTACTA — antes isto era DELETE+INSERT, que a devolvia
    pro default (NULL) em toda linha tocada, apagando em silêncio dado que
    este ETL nem sabe que existe (`ativo`, `status_listas`). Perda silenciosa
    porque o INSERT não reclama de coluna ausente: só grava NULL.

    `updated_at` é forçado no SET porque o DEFAULT NOW() da coluna só vale no
    INSERT; sem isto ele congelaria no valor antigo a cada atualização."""
    if not validate_dataframe(df, _AC_REQUIRED_COLS, "leads", logger):
        return
    df = df.drop_duplicates(subset="id", keep="last")
    # O histórico da UTM NÃO é gravado aqui. Desde 08/10/26 um trigger na própria
    # `leads` (etl/historico_utm_trigger.py) registra a troca na mesma gravação, de
    # qualquer escritor, sem requisição a mais. O passo antigo gravava o estado
    # ANTES da `leads`, e por isso escondia do trigger a troca de UTM vinda do ETL.
    df = df.astype(object).where(df.notna(), None)
    engine = get_engine()
    cols = list(df.columns)
    col_list = ", ".join(cols)
    # `id` é a chave do conflito, não se auto-atribui.
    update_set = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols if c != "id")
    if "updated_at" not in cols:
        update_set += ", updated_at = NOW()"
    records = [tuple(r) for r in df[cols].itertuples(index=False, name=None)]
    batch_size = 1000
    for i in range(0, len(records), batch_size):
        _upsert_batch(engine, records[i:i + batch_size], col_list, update_set)
    logger.info("Upsert concluído: %d leads gravados em '%s'%s", len(df), TABLE, label)


def main():
    parser = argparse.ArgumentParser(description="ETL Active Campaign - Supabase")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--from-csv", metavar="FILE", help="Caminho para o CSV exportado do Active Campaign")
    group.add_argument("--api", action="store_true", help="Busca via API (requer credenciais no .env)")
    parser.add_argument("--since", default="2026-01-01", help="Data inicial (modo --api)")
    parser.add_argument("--until", default=datetime.now().strftime("%Y-%m-%d"), help="Data final (modo --api)")
    parser.add_argument("--launch-code", metavar="CODE", help="Filtra a carga para um lancamento especifico")
    parser.add_argument("--discover-fields", action="store_true", help="Lista IDs dos custom fields (modo --api)")
    args = parser.parse_args()

    if args.api and args.discover_fields:
        logger.info("Listando custom fields da conta Active Campaign...")
        discover_fields()
        return

    if args.from_csv:
        logger.info("[AC] %s <- CSV: %s", TABLE, args.from_csv)
        df = load_from_csv(args.from_csv, args.launch_code)
        logger.info("%d leads com utm_content ou utm_term preenchido", len(df))
        upsert(df)
    else:
        logger.info("[AC] %s  [%s -> %s]  (API)", TABLE, args.since, args.until)
        df = load_from_api(args.since, args.until)
        upsert(df, f"  [{args.since} -> {args.until}]")


if __name__ == "__main__":
    main()
