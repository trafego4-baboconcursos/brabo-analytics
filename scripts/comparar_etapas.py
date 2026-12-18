"""Comparação por dias da etapa, com dados históricos do Analytics."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from itertools import islice
import argparse
import os
import re
from statistics import mean

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from src.constants import prefixo_produto

ETAPAS = {"pre-quali": ("pre_quali", "Pré-Qualificação"), "captacao": ("captacao", "Captação")}
FONTES = {
    "Meta": (
        "meta_ads_daily",
        "spend",
        "leads",
        "video_views_25",
        "video_views_50",
        "case when reach is not null then video_views_50 end",
        "reach",
    ),
    "Google": (
        "google_ads_daily",
        "cost",
        "conversions",
        "1.0*video_views*video_views_25/nullif(impressions,0)",
        "1.0*video_views*video_views_50/nullif(impressions,0)",
        "1.0*video_views*video_views_50/nullif(impressions,0)",
        "video_views",
    ),
}


def segmento(nome, temperatura):
    tags = re.findall(r"\[([^\]]+)\]", nome.lower())
    # Retirar apenas identificadores e datas. Preservar variações desconhecidas.
    tags = [
        t
        for t in tags
        if not re.fullmatch(r"[a-z]+-[a-zç]{3}-\d{2}|\d{1,2}[./-]\d{1,2}[./-]\d{2,4}", t)
    ]
    return (temperatura or "?", "/".join(tags) or nome)


def metricas(rows):
    gasto, imp, cliques, conv, q25, q50, vistos, base = map(sum, zip(*(r[1:] for r in rows)))

    def div(a, b):
        return a / b if b else None

    return [
        gasto,
        div(gasto * 1000, imp),
        div(gasto, cliques),
        div(100 * cliques, imp),
        div(gasto, q25),
        div(gasto, q50),
        div(100 * vistos, base),
        div(gasto, conv),
    ]


def agregado(conn, codigo, etapa, ini, fim):
    grupos = defaultdict(list)
    for plataforma, (tab, gasto, conv, q25, q50, vistos, base) in FONTES.items():
        cols = [gasto, "impressions", "clicks", conv, q25, q50, vistos, base]
        sums = ", ".join(f"coalesce(sum({x}),0)" for x in cols)
        sql = text(f"""select campaign_name, temperatura, date, {sums}
            from {tab} where lancamento_codigo=:codigo and etapa=:etapa
            and date between :ini and :fim group by campaign_name, temperatura, date""")
        for nome, temp, dia, *valores in conn.execute(
            sql, dict(codigo=codigo, etapa=etapa, ini=ini, fim=fim)
        ):
            chave = (plataforma, *segmento(nome or "", temp))
            grupos[chave].append((dia, *map(float, valores)))
    return {k: v for k, v in grupos.items() if any(r[1] > 0 for r in v)}


def completos(rows, dias):
    return len({r[0] for r in rows if r[1] > 0}) == dias


def media(series):
    return [mean(col) if None not in col else None for col in zip(*series)]


def planos(cal, codigo, acao, dia, dias, hoje):
    inicio, fim = cal[codigo]
    atual = acao or inicio + timedelta(days=dia - 1)
    ultimo = atual + timedelta(days=dias - 1)
    if atual < inicio or ultimo > fim or ultimo >= hoje:
        raise ValueError("Janela fora da etapa ou inclui dia ainda aberto. Ajuste --dias e --dia.")
    refs = []
    for cod, (i, f) in sorted(cal.items(), key=lambda x: x[1][0], reverse=True):
        if prefixo_produto(cod) != prefixo_produto(codigo) or f >= inicio:
            continue
        a, b = i + (atual - inicio), i + (ultimo - inicio)
        if b <= f:
            refs.append((cod, a, b))
    return atual, ultimo, refs


def comparar(a):
    if (
        not a.etapa
        or a.dias < 1
        or a.dia < 1
        or a.ultimos < 1
        or (a.metodo == "antes" and not a.data)
    ):
        raise ValueError("Confira etapa, dias, dia inicial e data da ação.")
    load_dotenv()
    campo, etapa = ETAPAS[a.etapa]
    with create_engine(os.environ["SUPABASE_USERS_URL"]).connect() as op:
        op.execute(text("set transaction read only"))
        rows = op.execute(
            text(
                f"select lancamento_codigo, {campo}_start_date, {campo}_end_date from launch_config"
            )
        )
        cal = {
            c: (date.fromisoformat(str(i)[:10]), date.fromisoformat(str(f)[:10]))
            for c, i, f in rows
            if i and f and prefixo_produto(c) == prefixo_produto(a.codigo)
        }
    if a.codigo not in cal:
        raise ValueError("Etapa sem calendário completo.")
    hoje = datetime.now(timezone(timedelta(hours=-3))).date()
    ini, fim, refs = planos(cal, a.codigo, a.data, a.dia, a.dias, hoje)
    primeiro = (ini - cal[a.codigo][0]).days + 1
    print(
        f"{a.codigo} {etapa} D{primeiro}–D{primeiro + a.dias - 1} ({ini} a {fim}). Histórico do ETL, sem inferência causal."
    )
    with create_engine(os.environ["SUPABASE_DB_URL"]).connect() as conn:
        conn.execute(text("set transaction read only"))
        atual = agregado(conn, a.codigo, etapa, ini, fim)
        if not atual:
            raise ValueError("Sem gasto na janela atual.")
        anterior = {}
        if a.data and a.metodo in ("auto", "antes") and primeiro > a.dias:
            anterior = agregado(
                conn, a.codigo, etapa, ini - timedelta(days=a.dias), ini - timedelta(days=1)
            )
        hist = []
        if a.metodo != "antes":
            for cod, d1, d2 in islice(refs, 1 if a.metodo == "anterior" else a.ultimos):
                hist.append((cod, agregado(conn, cod, etapa, d1, d2)))
                print(f"{cod} {d1} a {d2}")
    print(
        "R$ gasto | CPM | CPC | CTR% | CPV25 | CPV50 | Viram50% | CPA plataforma. — = indisponível."
    )

    def mostrar(label, valores):
        print(label, " | ".join("—" if x is None else f"{x:.4f}" for x in valores))

    for k, rows in sorted(atual.items()):
        print(" · ".join(k))
        mostrar("Atual", metricas(rows))
        if not completos(rows, a.dias):
            print("Gasto atual incompleto. Sem comparação.")
            continue
        antes = completos(anterior.get(k, []), a.dias)
        if antes:
            mostrar("Antes", metricas(anterior[k]))
        validos = [(c, metricas(g[k])) for c, g in hist if completos(g.get(k, []), a.dias)]
        if not antes and a.metodo in ("auto", "anterior") and validos:
            mostrar(validos[0][0], validos[0][1])
        if a.metodo == "historico" or (a.metodo == "auto" and len(validos) > 1):
            if validos:
                mostrar("Média " + ",".join(c for c, _ in validos), media([v for _, v in validos]))
        if not antes and not validos:
            print("Sem referência equivalente com gasto em todos os dias.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("codigo")
    ap.add_argument("--etapa", choices=ETAPAS, required=True)
    ap.add_argument("--metodo", choices=["antes", "auto", "anterior", "historico"], default="auto")
    ap.add_argument("--dias", type=int, default=7)
    ap.add_argument("--ultimos", type=int, default=3)
    janela = ap.add_mutually_exclusive_group()
    janela.add_argument("--data", type=date.fromisoformat)
    janela.add_argument("--dia", type=int, default=1)
    try:
        comparar(ap.parse_args())
    except ValueError as exc:
        print(
            "Janela inválida ou dados indisponíveis.",
            exc
            if str(exc).startswith(("Confira", "Sem gasto", "Etapa sem", "Janela fora"))
            else "",
        )
        raise SystemExit(2)
    except Exception as exc:
        print("Falha ao consultar calendário ou mídia:", type(exc).__name__)
        raise SystemExit(1)
