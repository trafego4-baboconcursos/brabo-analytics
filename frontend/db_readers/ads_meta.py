"""
frontend/db_readers/ads_meta.py — Leitor de dados do Meta Ads (banco analytics).
"""
from __future__ import annotations

import re
import time
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import text

from logger import get_logger
from frontend.utils import _extract_launch_code, _normalize_ad_code
from src.ad_codes import extract_ad_code, limpar_nome_ad, uses_legacy_ad_codes
from frontend.db import _get_engine
from frontend.db_readers.nomenclatura import categorizar_campanha_meta
from src.nomenclatura import trilha_black
from frontend.db_readers.classificacao import (
    CLASSIFICACAO_META as _CLASSIFICACAO_META,
    aplicar_classificacao as _aplicar_classificacao,
    com_classificacao as _com_classificacao,
)
from frontend.db_readers.sales import read_vendas
from frontend.models import MetaCriativo, MetaSummary
from src.constants import etapa_prequali, etapas_ordem, prefixo_produto, prefixos_do_produto

logger = get_logger("db")


# O histórico de códigos/nomes só muda quando um lançamento anterior ganha anúncio novo (ETL), mas era relido do banco
# (DISTINCT ad_name nas duas tabelas de anúncios, ~300 ms cada) a CADA leitura de Meta, Google e criativos: 42.543 chamadas
# no pg_stat_statements em 27/10/26. Cache por processo; só guarda leitura que deu certo.
# 09/11/26: era a query mais cara do banco (~12,5 h de CPU desde 21/09). O ILIKE forçava seq scan —
# agora é faixa de texto (usa índice, 613 → 130 ms) e o TTL subiu para 6 h: o que entra aqui são
# lançamentos ANTERIORES, que quase nunca ganham anúncio novo.
_HISTORICO_TTL = 6 * 3600
_historico_codes_cache: dict[str, tuple[float, frozenset]] = {}
_historico_nomes_cache: dict[str, tuple[float, dict]] = {}
# Nomes crus, compartilhados pelas duas funções: com o cache frio, a Black pedia a MESMA leitura duas vezes.
_nomes_anteriores_cache: dict[str, tuple[float, tuple[str, ...]]] = {}


def reset_historico_cache() -> None:
    """Esquece o histórico — chamado depois que o ETL de Meta/Google grava (prewarm.warm_active).
    Sem isso, um anúncio novo num lançamento anterior levava até 6 h para aparecer."""
    _historico_codes_cache.clear()
    _historico_nomes_cache.clear()
    _nomes_anteriores_cache.clear()


def _nomes_anteriores(code: str) -> list[str] | None:
    """`_ler_nomes_anteriores` com cache; falha não é cacheada."""
    c = _nomes_anteriores_cache.get(code)
    if c and time.time() - c[0] < _HISTORICO_TTL:
        return list(c[1])
    nomes = _ler_nomes_anteriores(code)
    if nomes is not None:
        _nomes_anteriores_cache[code] = (time.time(), tuple(nomes))
    return nomes


def _ler_nomes_anteriores(code: str) -> list[str] | None:
    """ad_name distintos de lançamentos do MESMO produto exceto `code`, nas duas plataformas.

    `lancamento_codigo` é sempre maiúsculo, então o prefixo vira faixa: 'PI-' <= x < 'PI.'
    ('.' é o caractere seguinte a '-' em ASCII). Equivale a ILIKE 'PI-%', mas usa índice.
    [] = sem produto; None = a leitura falhou."""
    produto_prefix = prefixo_produto(code) if code else ""
    if not produto_prefix:
        return []
    nomes: list[str] = []
    try:
        with _get_engine().connect() as conn:
            for tabela in ("meta_ads_daily", "google_ads_daily"):
                # PBB e PBC (Projeto Bancário) são o mesmo produto: uma faixa por prefixo
                for pref in prefixos_do_produto(produto_prefix):
                    rows = conn.execute(
                        text(f"SELECT DISTINCT ad_name FROM {tabela} "
                             "WHERE lancamento_codigo >= :ini AND lancamento_codigo < :fim "
                             "AND lancamento_codigo <> :code"),
                        {"code": code, "ini": f"{pref}-", "fim": f"{pref}."},
                    ).fetchall()
                    nomes.extend(str(r[0] or "") for r in rows)
    except Exception:
        logger.exception("Falha ao buscar nomes de anúncios de lançamentos anteriores")
        return None
    return nomes


def get_historico_ad_codes(code: str) -> set[str]:
    """Retorna todos os AD\\d+ já usados em lançamentos ANTERIORES do mesmo produto (cache de 6 h)."""
    c = _historico_codes_cache.get(code)
    if c and time.time() - c[0] < _HISTORICO_TTL:
        return set(c[1])
    vistos = _ler_historico_ad_codes(code)
    if vistos is not None:
        _historico_codes_cache[code] = (time.time(), frozenset(vistos))
        return vistos
    return set(c[1]) if c else set()      # falha de banco: serve o último bom, se houver


def _ler_historico_ad_codes(code: str) -> set[str] | None:
    """None = a leitura falhou (não confundir com "nenhum anúncio anterior")."""
    nomes = _nomes_anteriores(code)
    if nomes is None:
        return None
    vistos: set[str] = set()
    for nome in nomes:
        m = re.search(r"\bAD\d+\b", nome, flags=re.IGNORECASE)
        if m:
            vistos.add(_normalize_ad_code(m.group(0)))
    return vistos


def get_historico_ad_nomes(code: str) -> dict[str, set[str]]:
    """Black: código (AD-FE02) -> nomes normalizados que ele teve em lançamentos
    ANTERIORES do mesmo produto. O número do código é reaproveitado com outro
    vídeo (AD-IV09 era "caixinha de pergunta" na BV-25 e virou "Tudo em 1 min"),
    então só o código não prova que o criativo já rodou. Cache de 6 h, como o de códigos."""
    from src.nomenclatura import REGEX_CODIGO_BLACK, normalizar_nome_criativo  # noqa: PLC0415

    c = _historico_nomes_cache.get(code)
    if c and time.time() - c[0] < _HISTORICO_TTL:
        return {k: set(v) for k, v in c[1].items()}
    nomes = _nomes_anteriores(code)
    if nomes is None:                     # falha de banco: serve o último bom, se houver
        return {k: set(v) for k, v in c[1].items()} if c else {}
    historico: dict[str, set[str]] = {}
    for ad_name in nomes:
        m = re.search(REGEX_CODIGO_BLACK, ad_name, flags=re.IGNORECASE)
        if m:
            historico.setdefault(m.group(0).upper(), set()).add(normalizar_nome_criativo(ad_name))
    _historico_nomes_cache[code] = (time.time(), {k: frozenset(v) for k, v in historico.items()})
    return historico


def find_ad_code_real_launches(ad_codes: set[str], code: str) -> dict[str, list[dict]]:
    """Para cada AD code em `ad_codes`, procura em QUAIS lançamentos do MESMO
    produto (mesmo prefixo de `code`, ex.: PI-%) ele teve investimento real
    registrado (Meta ou Google) — usado quando o UTM de uma venda aponta pro
    lançamento atual mas o anúncio nunca rodou aqui de fato (ex.: cópia
    duplicada de outro lançamento que nunca foi ativada)."""
    if not ad_codes:
        return {}
    produto_prefix = prefixo_produto(code) if code else ""
    if not produto_prefix:
        return {}
    engine = _get_engine()
    # ad_code -> lancamento -> {"gasto": soma Meta+Google, "canais": set}
    by_launch: dict[str, dict[str, dict]] = {}
    _TABELAS = (("meta_ads_daily", "spend", "Meta"), ("google_ads_daily", "cost", "Google"))
    try:
        with engine.connect() as conn:
            for tabela, spend_col, canal in _TABELAS:
                assert tabela in {"meta_ads_daily", "google_ads_daily"}
                rows = conn.execute(
                    text(f"""
                        SELECT lancamento_codigo, ad_name, SUM({spend_col}) as gasto
                        FROM {tabela}
                        WHERE lancamento_codigo != :code
                          AND lancamento_codigo ILIKE ANY(:prefixos)
                        GROUP BY lancamento_codigo, ad_name
                        HAVING SUM({spend_col}) > 0
                    """),
                    {"code": code, "prefixos": [f"{p}-%" for p in prefixos_do_produto(produto_prefix)]},
                ).fetchall()
                for lancamento, ad_name, gasto in rows:
                    m = re.search(r"\bAD\d+\b", str(ad_name or ""), flags=re.IGNORECASE)
                    if not m:
                        continue
                    ad_code = m.group(0).upper()
                    if ad_code not in ad_codes:
                        continue
                    launches = by_launch.setdefault(ad_code, {})
                    entry = launches.setdefault(lancamento, {"launch": lancamento, "gasto": 0.0, "canais": set()})
                    entry["gasto"] += float(gasto or 0)
                    entry["canais"].add(canal)
    except Exception:
        logger.exception("Falha ao buscar lançamentos reais dos AD codes; retornando vazio")
    result: dict[str, list[dict]] = {}
    for ad_code, launches in by_launch.items():
        entries = list(launches.values())
        for entry in entries:
            entry["canal"] = " + ".join(sorted(entry.pop("canais")))
        entries.sort(key=lambda e: e["gasto"], reverse=True)
        result[ad_code] = entries
    return result


_PUBLICO_ORDEM = [
    "Cadastrados", "Envolvimento", "Vídeo", "Lista", "Semelhante",
    "Pág. de Captura", "Pág. de Vendas", "Advantage+", "Interesses", "Outros",
]


def _categorize_publico(adset: Any) -> str:
    """Classifica o adset numa categoria de público (base do cascateamento 00-06).

    Envolvimento retorna com a janela ("Envolvimento 30D") quando o nome traz
    o sufixo de dias; as demais categorias são agregadas sem sub-janela.
    Quando nada bate, devolve o nome do conjunto de anúncios em vez de um
    "Outros" genérico — pra nenhum público ficar escondido no relatório.
    """
    original = str(adset or "").strip() or "Sem Nome"
    a = original.lower()
    dias = re.search(r"(\d+)\s*d\b", a)
    janela = f" {dias.group(1)}D" if dias else ""
    if "cadastrad" in a:
        return "Cadastrados"
    if "envolvimento" in a or "engajamento" in a:
        return f"Envolvimento{janela}"
    if re.search(r"viu\s|v[íi]deo|\d+\s*%", a):
        return "Vídeo"
    if "lista" in a or "e-mail" in a or "email" in a or "[m]" in a or "checkout" in a:
        return "Lista"
    if "semelhante" in a or "lookalike" in a or "look alike" in a:
        return "Semelhante"
    if "captura" in a:
        return "Pág. de Captura"
    if "vendas" in a or "[site]" in a:
        return "Pág. de Vendas"
    if "advantage" in a:
        return "Advantage+"
    if "interesse" in a or "education" in a or "higher" in a:
        return "Interesses"
    return original


def read_meta(launch_folder_or_code: Any, start_date=None, end_date=None) -> MetaSummary | None:
    code = _extract_launch_code(launch_folder_or_code)
    engine = _get_engine()

    _COLS = ("date, ad_id, ad_name, adset_name, campaign_name, account_id, impressions, "
             "clicks, spend, leads, video_thruplays, video_views_25, video_views_50, reach, video_views_3s, video_views_30s, "
             "video_avg_time_watched, post_reactions, post_comments, post_shares, post_saves")
    _COLS = _com_classificacao(_COLS, "meta_ads_daily", _CLASSIFICACAO_META)
    if start_date and end_date:
        df = pd.read_sql(
            text(f"SELECT {_COLS} FROM meta_ads_daily WHERE lancamento_codigo = :code AND date BETWEEN :start AND :end"),
            engine,
            params={"code": code, "start": start_date, "end": end_date}
        )
    else:
        df = pd.read_sql(
            text(f"SELECT {_COLS} FROM meta_ads_daily WHERE lancamento_codigo = :code"),
            engine,
            params={"code": code}
        )
    if df.empty:
        return None

    summary = MetaSummary()
    summary.data_inicio = df["date"].min().strftime("%Y-%m-%d")
    summary.data_fim = df["date"].max().strftime("%Y-%m-%d")
    summary.total_gasto = float(df["spend"].sum())
    summary.total_leads = int(df["leads"].sum())
    summary.total_cliques = int(df["clicks"].sum())
    summary.total_impressoes = int(df["impressions"].sum())
    summary.total_thruplays = int(df["video_thruplays"].sum())

    summary.cpl_medio = summary.total_gasto / summary.total_leads if summary.total_leads > 0 else 0.0
    summary.ctr_medio = summary.total_cliques / summary.total_impressoes * 100 if summary.total_impressoes > 0 else 0.0
    summary.cpm_medio = summary.total_gasto / summary.total_impressoes * 1000 if summary.total_impressoes > 0 else 0.0

    _legacy = uses_legacy_ad_codes(code)
    df = _aplicar_classificacao(
        df, _CLASSIFICACAO_META,
        lambda nome: categorizar_campanha_meta(nome, legacy=_legacy),
    )

    # Agrupamentos
    # Alcance: coluna NULL nos dias anteriores à coleta (23/10/26). O % de "viu 50%" usa só as linhas COM alcance
    # (viu 50% ÷ alcance, como na planilha de controle) — senão o percentual despencaria nos dias sem coleta.
    df["views_50_c_alcance"] = df["video_views_50"].where(df["reach"].notna(), 0)
    # Retenção e engajamento (coleta desde 22/10/26): impressões só dos dias com alcance (frequência) e o tempo médio
    # ponderado pelas visualizações de 3s — média simples de médias diárias seria enganosa.
    df["imp_c_alcance"] = df["impressions"].where(df["reach"].notna(), 0)
    _tem_tempo = df["video_avg_time_watched"].fillna(0) > 0
    df["tempo_x_views"] = (df["video_avg_time_watched"].fillna(0) * df["video_views_3s"].fillna(0)).where(_tem_tempo, 0)
    df["views_3s_c_tempo"] = df["video_views_3s"].fillna(0).where(_tem_tempo, 0)
    etapa_grouped = df.groupby("etapa").agg(
        custo=("spend", "sum"),
        leads=("leads", "sum"),
        thruplays=("video_thruplays", "sum"),
        impressoes=("impressions", "sum"),
        views_25=("video_views_25", "sum"),
        views_50=("video_views_50", "sum"),
        views_50_c_alcance=("views_50_c_alcance", "sum"),
        alcance=("reach", "sum"),
        imp_c_alcance=("imp_c_alcance", "sum"),
        views_30s=("video_views_30s", "sum"),
        tempo_x_views=("tempo_x_views", "sum"), views_3s_c_tempo=("views_3s_c_tempo", "sum"),
        reacoes=("post_reactions", "sum"), comentarios=("post_comments", "sum"),
        compartilhamentos=("post_shares", "sum"), salvamentos=("post_saves", "sum"),
        num_campanhas=("campaign_name", "nunique"),
    ).reset_index()
    etapa_data_inicio = df[df["spend"] > 0].groupby("etapa")["date"].min()
    total_spend_etapas = etapa_grouped["custo"].sum() or 1
    etapa_data_raw: dict[str, dict] = {}
    for _, r in etapa_grouped.iterrows():
        etapa_data_raw[r["etapa"]] = {
            "etapa": r["etapa"],
            "custo": float(r["custo"]),
            "gasto": float(r["custo"]),
            "leads": int(r["leads"]),
            "thruplays": int(r["thruplays"]),
            "impressoes": int(r["impressoes"]),
            "views_25": int(r["views_25"]),
            "views_50": int(r["views_50"]),
            "alcance": int(r["alcance"]),
            "frequencia": float(r["imp_c_alcance"] / r["alcance"]) if r["alcance"] > 0 else 0.0,
            "views_30s": int(r["views_30s"]),
            "tempo_medio": float(r["tempo_x_views"] / r["views_3s_c_tempo"]) if r["views_3s_c_tempo"] > 0 else 0.0,
            "reacoes": int(r["reacoes"]), "comentarios": int(r["comentarios"]),
            "compartilhamentos": int(r["compartilhamentos"]), "salvamentos": int(r["salvamentos"]),
            "pct_views_50": float(r["views_50_c_alcance"] / r["alcance"] * 100) if r["alcance"] > 0 else 0.0,
            "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
            "custo_thruplay": float(r["custo"] / r["thruplays"]) if r["thruplays"] > 0 else 0.0,
            "pct": float(r["custo"] / total_spend_etapas * 100),
            "num_campanhas": int(r["num_campanhas"]),
            "data_inicio": (
                etapa_data_inicio[r["etapa"]].strftime("%Y-%m-%d")
                if r["etapa"] in etapa_data_inicio.index and pd.notna(etapa_data_inicio[r["etapa"]])
                else ""
            ),
        }
    zero_meta = {"custo": 0.0, "gasto": 0.0, "leads": 0, "thruplays": 0, "impressoes": 0, "views_25": 0, "views_50": 0, "alcance": 0, "frequencia": 0.0, "views_30s": 0, "tempo_medio": 0.0,
                 "reacoes": 0, "comentarios": 0, "compartilhamentos": 0, "salvamentos": 0, "pct_views_50": 0.0, "cpl": 0.0, "custo_thruplay": 0.0, "pct": 0.0, "num_campanhas": 0}
    for etapa in etapas_ordem(code):
        summary.por_etapa[etapa] = etapa_data_raw.get(etapa, {"etapa": etapa, **zero_meta})
    for etapa, data in etapa_data_raw.items():
        if etapa not in summary.por_etapa:
            summary.por_etapa[etapa] = data

    temp_grouped = df.groupby("temperatura").agg(custo=("spend", "sum"), leads=("leads", "sum")).reset_index()
    total_spend_temperaturas = temp_grouped["custo"].sum() or 1
    for _, r in temp_grouped.iterrows():
        summary.por_temperatura[r["temperatura"]] = {
            "temperatura": r["temperatura"],
            "custo": float(r["custo"]),
            "gasto": float(r["custo"]),
            "leads": int(r["leads"]),
            "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
            "pct": float(r["custo"] / total_spend_temperaturas * 100)
        }

    df_cap = df[df["etapa"] == "Captação"]
    cap_grouped = df_cap.groupby("temperatura").agg(custo=("spend", "sum"), leads=("leads", "sum")).reset_index()
    total_spend_cap = cap_grouped["custo"].sum() or 1
    for _, r in cap_grouped.iterrows():
        summary.por_temperatura_captacao[r["temperatura"]] = {
            "temperatura": r["temperatura"],
            "custo": float(r["custo"]),
            "gasto": float(r["custo"]),
            "leads": int(r["leads"]),
            "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
            "pct": float(r["custo"] / total_spend_cap * 100)
        }

    # Trilha da Captação — só na Black. Base Forte (evento gratuito) e Black
    # Vitalícia (o lançamento) são ofertas diferentes, com CPL e CPA que não se
    # comparam; somadas numa linha só, escondem uma à outra. Dict vazio em
    # lançamento normal é o sinal de que a página não deve dividir nada.
    df_cap = df_cap.assign(trilha=[trilha_black(n, code, "Captação") for n in df_cap["campaign_name"]])
    for trilha, bloco in df_cap.dropna(subset=["trilha"]).groupby("trilha"):
        custo = float(bloco["spend"].sum())
        leads = int(bloco["leads"].sum())
        summary.por_trilha_captacao[trilha] = {
            "trilha": trilha, "custo": custo, "gasto": custo, "leads": leads,
            "cpl": custo / leads if leads > 0 else 0.0,
            "pct": custo / total_spend_cap * 100 if total_spend_cap else 0.0,
        }

    # Temperatura DENTRO de cada trilha. A tabela de público some as duas
    # trilhas num "Aluno" só, e como a Base Forte gasta mais e converte a
    # R$ 10 contra R$ 52 da Vitalícia, o CPL da linha vira o da Base Forte.
    for trilha, bloco in df_cap.dropna(subset=["trilha"]).groupby("trilha"):
        total_trilha = float(bloco["spend"].sum()) or 1.0
        por_temp: dict[str, dict] = {}
        for temp, sub in bloco.groupby("temperatura"):
            custo_t = float(sub["spend"].sum())
            leads_t = int(sub["leads"].sum())
            por_temp[str(temp)] = {
                "temperatura": str(temp),
                "custo": custo_t, "gasto": custo_t, "leads": leads_t,
                "cpl": custo_t / leads_t if leads_t > 0 else 0.0,
                "pct": custo_t / total_trilha * 100,
            }
        summary.por_temperatura_por_trilha[trilha] = por_temp

    # Gasto por conta de anúncio — numa Black cada expert tem conta e verba
    # próprias, e o nome da campanha não identifica o dono de forma confiável.
    if "account_id" in df.columns:
        for escopo, origem in (("por_conta", df), ("por_conta_captacao", df_cap)):
            agrupado = origem.dropna(subset=["account_id"]).groupby("account_id").agg(
                custo=("spend", "sum"), leads=("leads", "sum")
            ).reset_index()
            destino = getattr(summary, escopo)
            for _, r in agrupado.iterrows():
                destino[str(r["account_id"])] = {
                    "conta": str(r["account_id"]),
                    "custo": float(r["custo"]),
                    "gasto": float(r["custo"]),
                    "leads": int(r["leads"]),
                    "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
                }

    df_preq = df[df["etapa"] == etapa_prequali(code)]
    preq_grouped = df_preq.groupby("temperatura").agg(
        custo=("spend", "sum"), leads=("leads", "sum"),
        thruplays=("video_thruplays", "sum"), views_50=("video_views_50", "sum"),
    ).reset_index()
    total_spend_preq = preq_grouped["custo"].sum() or 1
    for _, r in preq_grouped.iterrows():
        thruplays = int(r["thruplays"])
        summary.por_temperatura_prequali[r["temperatura"]] = {
            "temperatura": r["temperatura"],
            "custo": float(r["custo"]),
            "gasto": float(r["custo"]),
            "leads": int(r["leads"]),
            "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
            "pct": float(r["custo"] / total_spend_preq * 100),
            "thruplays": thruplays,
            "custo_thruplay": float(r["custo"] / thruplays) if thruplays > 0 else 0.0,
            "views_50": int(r["views_50"]),
        }

    bucket_grouped = df.groupby("bucket").agg(custo=("spend", "sum"), leads=("leads", "sum")).reset_index()
    total_spend_buckets = bucket_grouped["custo"].sum() or 1
    for _, r in bucket_grouped.iterrows():
        summary.por_bucket[r["bucket"]] = {
            "bucket": r["bucket"],
            "custo": float(r["custo"]),
            "gasto": float(r["custo"]),
            "leads": int(r["leads"]),
            "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
            "pct": float(r["custo"] / total_spend_buckets * 100)
        }

    # Segmento — apenas campanhas de Captação
    df_cap = df[df["etapa"] == "Captação"]
    if not df_cap.empty:
        # Mesma janela usada pela query principal deste reader — evita duplicar a
        # consulta inteira de Hotmart+TMB com uma cache-key diferente (start=None).
        # NÃO trocar pela mv_atribuicao_publicos: as tabelas de vendas do banco
        # analytics que a alimentam estão desatualizadas; a fonte correta é o
        # read_vendas (banco operacional + IDs de produto do launch_config).
        vendas = read_vendas(code, start_date=start_date, end_date=end_date)
        buyers = (vendas.emails_hotmart | vendas.emails_tmb) if vendas else set()
        sales_by_content = {}
        if buyers:
            # Só os leads que VIRARAM COMPRA entram no resultado, então o filtro
            # por comprador vai no SQL: sem ele, essa consulta baixava a lista de
            # leads inteira do lançamento (269 mil linhas no PI-AGO-26) pra
            # descartar 99% em memória — era uma das maiores fontes de egress do
            # banco (ver ARQUITETURA.md, 14/09/26).
            df_leads = pd.read_sql(
                text("SELECT utm_content, email FROM lead_utm_lancamento WHERE lancamento_codigo = :code AND (utm_source ILIKE '%facebook%' OR utm_source ILIKE '%ig%' OR utm_source ILIKE '%meta%') AND email = ANY(:buyers)"),
                engine,
                params={"code": code, "buyers": [b.lower().strip() for b in buyers]}
            )
            if not df_leads.empty:
                df_leads = df_leads.drop_duplicates(subset="email")
                df_leads["receita"] = df_leads["email"].map(lambda e: vendas.receita_por_email.get(e, 0.0))
                sales_by_content = df_leads.groupby("utm_content").agg(
                    sales=("email", "count"),
                    receita=("receita", "sum")
                ).to_dict("index")

        seg_grouped = df_cap.groupby("segmento").agg(
            custo=("spend", "sum"), leads=("leads", "sum"),
            num_campanhas=("campaign_name", "nunique"),
        ).reset_index()
        total_seg = seg_grouped["custo"].sum() or 1
        for _, r in seg_grouped.iterrows():
            summary.por_segmento[r["segmento"]] = {
                "gasto": float(r["custo"]),
                "leads": int(r["leads"]),
                "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
                "pct": float(r["custo"] / total_seg * 100),
                "num_campanhas": int(r["num_campanhas"]),
            }

        # Públicos - agrupamento por adset_name
        adset_grouped = df_cap.groupby("adset_name").agg(
            custo=("spend", "sum"),
            leads=("leads", "sum"),
            cliques=("clicks", "sum"),
            impressions=("impressions", "sum"),
            campaign_name=("campaign_name", "first")
        ).reset_index().sort_values(by="custo", ascending=False)
        for _, r in adset_grouped.iterrows():
            cost = float(r["custo"] or 0)
            leads = int(r["leads"] or 0)
            clicks = int(r["cliques"] or 0)
            impr = int(r["impressions"] or 0)

            adset = r["adset_name"] or "Sem Nome"
            agg_data = sales_by_content.get(adset, {"sales": 0, "receita": 0.0})
            vendas_cruzadas = int(agg_data["sales"])
            receita_cruzada = float(agg_data["receita"])

            summary.publicos.append({
                "segmento": adset,
                "campanha": str(r["campaign_name"]),
                "custo": cost,
                "cliques": clicks,
                "conversoes": leads,
                "cpl": cost / leads if leads > 0 else 0.0,
                "vendas": vendas_cruzadas,
                "receita": receita_cruzada,
                "cpa_vendas": cost / vendas_cruzadas if vendas_cruzadas > 0 else 0.0,
                "cpc": cost / clicks if clicks > 0 else 0.0,
                "ctr": clicks / impr * 100 if impr > 0 else 0.0
            })

    # Público por clima — só Captação (pauta debriefing: "Detalhamento dos
    # públicos"). Um por conjunto de anúncios (grupo de anúncios do Meta) —
    # antes agrupava por categoria detectada no nome (_categorize_publico),
    # o que escondia qual público específico gerou o resultado quando 2+
    # conjuntos caíam na mesma categoria.
    if not df_cap.empty:
        df_pub = df_cap.copy()
        df_pub["publico"] = df_pub["adset_name"]
        pub_grouped = df_pub.groupby(["temperatura", "publico"]).agg(
            custo=("spend", "sum"), leads=("leads", "sum"),
            num_adsets=("adset_name", "nunique"),
        ).reset_index()
        # Vendas/receita por (temperatura, público) — soma sales_by_content (por
        # adset_name, já calculado acima) sobre os adsets únicos de cada grupo.
        # Precisa ser por adset único, não por linha diária: sales_by_content
        # já é um total por adset, então somar direto nas linhas de df_pub
        # (uma por dia) contaria a mesma venda várias vezes.
        adsets_by_group = df_pub.groupby(["temperatura", "publico"])["adset_name"].unique()
        for temp in pub_grouped["temperatura"].unique():
            sub = pub_grouped[pub_grouped["temperatura"] == temp].sort_values("custo", ascending=False)
            total_temp = sub["custo"].sum() or 1
            rows = []
            for _, r in sub.iterrows():
                adset_names = adsets_by_group.get((temp, r["publico"]), [])
                vendas_pub = sum(int(sales_by_content.get(a, {}).get("sales", 0) or 0) for a in adset_names)
                receita_pub = sum(float(sales_by_content.get(a, {}).get("receita", 0.0) or 0.0) for a in adset_names)
                custo = float(r["custo"])
                rows.append({
                    "publico": r["publico"],
                    "gasto": custo,
                    "leads": int(r["leads"]),
                    "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
                    "pct": float(r["custo"] / total_temp * 100),
                    "num_adsets": int(r["num_adsets"]),
                    "vendas": vendas_pub,
                    "receita": receita_pub,
                    "roas": (receita_pub / custo) if custo > 0 else 0.0,
                })
            summary.por_publico_captacao[temp] = rows

    # Por dia e etapa
    dia_grouped = df.groupby(["date", "etapa"]).agg(
        custo=("spend", "sum"), leads=("leads", "sum"),
        cliques=("clicks", "sum"), impressions=("impressions", "sum"),
        thruplays=("video_thruplays", "sum")
    ).reset_index()
    dias: dict[str, dict] = {}
    for _, r in dia_grouped.iterrows():
        dia = r["date"].strftime("%Y-%m-%d")
        etapa = r["etapa"]
        if dia not in dias:
            dias[dia] = {
                "data": dia,
                "dia": dia,
                "custo": 0.0,
                "gasto": 0.0,
                "leads": 0,
                "cliques": 0,
                "impressoes": 0,
                "thruplays": 0,
                "cpl": 0.0,
                "por_etapa": {},
            }
        etapa_data = {
            "etapa": etapa,
            "custo": float(r["custo"]),
            "gasto": float(r["custo"]),
            "leads": int(r["leads"]),
            "cliques": int(r["cliques"]),
            "impressoes": int(r["impressions"]),
            "thruplays": int(r["thruplays"]),
            "cpl": float(r["custo"] / r["leads"]) if r["leads"] > 0 else 0.0,
        }
        dias[dia]["por_etapa"][etapa] = etapa_data
        dias[dia]["custo"] += etapa_data["custo"]
        dias[dia]["gasto"] += etapa_data["gasto"]
        dias[dia]["leads"] += etapa_data["leads"]
        dias[dia]["cliques"] += etapa_data["cliques"]
        dias[dia]["impressoes"] += etapa_data["impressoes"]
        dias[dia]["thruplays"] += etapa_data["thruplays"]
    for dia_data in dias.values():
        dia_data["cpl"] = dia_data["gasto"] / dia_data["leads"] if dia_data["leads"] > 0 else 0.0
    summary.por_dia = list(dias.values())

    # Ad codes que já apareceram em lançamentos ANTERIORES do mesmo produto
    _ad_codes_vistos_antes: set[str] = get_historico_ad_codes(code)

    # Variação autogerada pelo Google embrulha o nome do anúncio original; sem
    # normalizar antes do groupby ela vira linha separada do mesmo criativo.
    df["ad_name"] = df["ad_name"].map(limpar_nome_ad)
    ad_grouped = df.groupby("ad_name").agg(
        ad_id=("ad_id", "first"), campaign_name=("campaign_name", "first"),
        adset_name=("adset_name", "first"), etapa=("etapa", "first"),
        temperatura=("temperatura", "first"), bucket=("bucket", "first"),
        gasto=("spend", "sum"), impressoes=("impressions", "sum"),
        cliques=("clicks", "sum"), leads=("leads", "sum"),
        thruplays=("video_thruplays", "sum"), views_50=("video_views_50", "sum"),
        alcance=("reach", "sum"), views_50_c_alcance=("views_50_c_alcance", "sum"),
    ).reset_index()

    for _, r in ad_grouped.iterrows():
        name = r["ad_name"]
        ad_code = extract_ad_code(name, code)

        c = MetaCriativo(
            nome=name,
            campanha=r["campaign_name"],
            conjunto=r["adset_name"],
            etapa=r["etapa"],
            temperatura=r["temperatura"],
            bucket=r["bucket"],
            ad_code=ad_code,
            gasto=float(r["gasto"]),
            impressoes=int(r["impressoes"]),
            cliques=int(r["cliques"]),
            leads=int(r["leads"]),
            thruplays=int(r["thruplays"]),
            cpl=float(r["gasto"] / r["leads"]) if r["leads"] > 0 else 0.0,
            ctr=float(r["cliques"] / r["impressoes"] * 100) if r["impressoes"] > 0 else 0.0,
            cpc=float(r["gasto"] / r["cliques"]) if r["cliques"] > 0 else 0.0,
            cpm=float(r["gasto"] / r["impressoes"] * 1000) if r["impressoes"] > 0 else 0.0,
            custo_thruplay=float(r["gasto"] / r["thruplays"]) if r["thruplays"] > 0 else 0.0
        )

        antigo = bool(ad_code and _normalize_ad_code(ad_code) in _ad_codes_vistos_antes)
        ad_dict = {
            "ad_code": ad_code,
            "nome": c.nome,
            "gasto": c.gasto,
            "leads": c.leads,
            "cpl": c.cpl,
            "ctr": c.ctr,
            "cpm": c.cpm,
            "thruplays": c.thruplays,
            "custo_thruplay": c.custo_thruplay,
            "views_50": int(r["views_50"]),
            "alcance": int(r["alcance"]),
            "views_50_c_alcance": int(r["views_50_c_alcance"]),
            "pct_views_50": float(r["views_50_c_alcance"] / r["alcance"] * 100) if r["alcance"] > 0 else 0.0,
            "cliques": c.cliques,
            "impressoes": c.impressoes,
            "origem": "Meta Ads",
            "antigo": antigo,
            # Só na Black: separa o anúncio da Base Forte do da Black Vitalícia.
            # None em lançamento normal — quem lê usa isso pra não dividir nada.
            "trilha": trilha_black(r["campaign_name"], code, r["etapa"]),
        }

        if r["etapa"] == "Captação":
            summary.captacao_por_ad.append(ad_dict)

            if antigo:
                summary.validados.append(c)
            else:
                summary.novos.append(c)
        elif r["etapa"] == etapa_prequali(code):
            # Na Black essa etapa chama Aquecimento. Com o literal, os 25
            # criativos do BV-26 nunca entravam em preq_por_ad.
            summary.preq_por_ad.append(ad_dict)

    summary.captacao_por_ad = sorted(summary.captacao_por_ad, key=lambda x: x["leads"], reverse=True)
    summary.preq_por_ad = sorted(summary.preq_por_ad, key=lambda x: x["leads"], reverse=True)
    summary.validados = sorted(summary.validados, key=lambda x: x.leads, reverse=True)
    summary.novos = sorted(summary.novos, key=lambda x: x.leads, reverse=True)

    with_leads = [c for c in summary.validados + summary.novos if c.leads >= 10]
    summary.top_por_leads = sorted(summary.validados + summary.novos, key=lambda x: x.leads, reverse=True)[:20]
    summary.top_por_cpl = sorted(with_leads, key=lambda x: x.cpl)[:5]
    summary.piores_cpl = sorted(with_leads, key=lambda x: x.cpl, reverse=True)[:5]

    # Demographics Meta
    try:
        df_demo = pd.read_sql(
            text("SELECT age, gender, SUM(cost) as cost, SUM(clicks) as clicks, SUM(leads) as leads, SUM(impressions) as impressions FROM meta_ads_demographics_daily WHERE lancamento_codigo = :code GROUP BY age, gender"),
            engine,
            params={"code": code}
        )
        if not df_demo.empty:
            df_age = df_demo.groupby("age", as_index=False, dropna=False).agg({"cost": "sum", "clicks": "sum", "leads": "sum", "impressions": "sum"})
            df_age["cpl"] = np.where(df_age["leads"] > 0, df_age["cost"] / df_age["leads"], 0)
            df_age["ctr"] = np.where(df_age["impressions"] > 0, (df_age["clicks"] / df_age["impressions"]) * 100, 0)
            df_age = df_age.sort_values(by="cost", ascending=False).round(2)
            summary.demografia_idade = df_age.to_dict("records")

            df_gender = df_demo.groupby("gender", as_index=False, dropna=False).agg({"cost": "sum", "clicks": "sum", "leads": "sum", "impressions": "sum"})
            df_gender["cpl"] = np.where(df_gender["leads"] > 0, df_gender["cost"] / df_gender["leads"], 0)
            df_gender["ctr"] = np.where(df_gender["impressions"] > 0, (df_gender["clicks"] / df_gender["impressions"]) * 100, 0)
            df_gender = df_gender.sort_values(by="cost", ascending=False).round(2)
            summary.demografia_genero = df_gender.to_dict("records")
    except Exception:
        logger.exception("Erro ao ler demografia Meta")

    return summary
