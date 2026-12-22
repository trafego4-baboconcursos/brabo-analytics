"""Consulta em lote por código AD. Somente leitura, sem carregar criativos."""
import argparse
from os.path import commonprefix
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import re
import unicodedata
from zoneinfo import ZoneInfo

from scripts.ads.conferir import CONTAS_META, Google, Meta, P
from scripts.ads.publicos import lancamento_do_nome

ETAPAS = {"pre-quali": ("pre-qualificacao", "pre-quali"), "captacao": ("captacao", "cadastro"),
          "remarketing": ("remarketing", "lembrete", "depoimento", "aula", "replay"),
          "carrinho": ("carrinho", "matriculas", "compra")}
BR = ZoneInfo("America/Sao_Paulo")


def etapa_ok(nome, etapa):
    texto = unicodedata.normalize("NFD", nome.casefold()).encode("ascii", "ignore").decode()
    return not etapa or any("[" + termo in texto for termo in ETAPAS[etapa])


def codigo(nome):
    m = re.search(r"(?<![a-z0-9])AD(\d+)(?![a-z0-9])", nome or "", re.I)
    return "AD" + m[1].zfill(3) if m else ""


def meta(conta, lanc, etapa, ads):
    api = Meta()
    ids = [c["id"] for c in api.campanhas(conta, lanc, campos="id,name")
           if lancamento_do_nome(c["name"]) == lanc and etapa_ok(c["name"], etapa)]
    if not ids:
        return []
    filtros = [{"field": "campaign.id", "operator": "IN", "value": ids}]
    prefixo = commonprefix(ads)
    # AD8, AD08 e AD008 são o mesmo código. O filtro remoto não normaliza zeros.
    if len(prefixo) > 2 and not any(ad.startswith("AD0") for ad in ads):
        filtros.append({"field": "name", "operator": "CONTAIN", "value": prefixo})
    campos = ("id,name,status,effective_status,campaign{id,name,effective_status},"
              "adset{id,name,effective_status,start_time,end_time},insights.date_preset(today){impressions}")
    saida = []
    for a in api.listar(conta + "/ads", fields=campos, filtering=filtros, limit=100):
        ad = codigo(a["name"])
        if ad not in ads:
            continue
        c, g = a["campaign"], a["adset"]
        if c["id"] not in ids:
            continue
        imp = sum(int(i["impressions"]) for i in a.get("insights", {}).get("data", []))
        saida.append((ad, "Meta", c, g, a, imp, g.get("start_time"), g.get("end_time"), BR))
    return saida


def google(conta, lanc, etapa, ads):
    linhas = Google().buscar(conta, f"""SELECT campaign.id, campaign.name, campaign.status,
        campaign.start_date_time, campaign.end_date_time, customer.time_zone,
        ad_group.id, ad_group.name, ad_group.status, ad_group_ad.ad.id, ad_group_ad.ad.name,
        ad_group_ad.status, ad_group_ad.primary_status, metrics.impressions
        FROM ad_group_ad WHERE campaign.name LIKE '%{lanc}%' AND segments.date DURING TODAY
        AND campaign.status != 'REMOVED' AND ad_group.status != 'REMOVED' AND ad_group_ad.status != 'REMOVED'""")
    saida = []
    for r in linhas:
        c, g, item = r["campaign"], r["adGroup"], r["adGroupAd"]
        a = dict(item["ad"], status=item["status"], effective_status=item.get("primaryStatus", "UNKNOWN"))
        ad = codigo(a.get("name"))
        if ad in ads and lancamento_do_nome(c["name"]) == lanc and etapa_ok(c["name"], etapa):
            saida.append((ad, "Google", c, g, a, int(r.get("metrics", {}).get("impressions", 0)),
                          c.get("startDateTime"), c.get("endDateTime"), ZoneInfo(r["customer"]["timeZone"])))
    return saida


def situacao(linha, agora):
    _, canal, c, g, a, _, inicio, fim, tz = linha
    def data(valor):
        dt = datetime.fromisoformat(valor)
        return dt if dt.tzinfo else dt.replace(tzinfo=tz)
    if fim and data(fim) <= agora:
        return "encerrado"
    if inicio and data(inicio) > agora:
        return "agendado"
    for nivel, obj in (("campanha", c), ("grupo", g), ("anúncio", a)):
        status = obj.get("status", obj.get("effective_status"))
        if status not in ("ACTIVE", "ENABLED"):
            return f"{nivel} {status}"
    efetivo = a["effective_status"]
    if efetivo not in ("ACTIVE", "ELIGIBLE"):
        return f"ligado, {efetivo}"
    return "ligado"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("lancamento", type=lambda s: s.upper().replace("_", "-"))
    ap.add_argument("ads", nargs="+", type=str.upper)
    ap.add_argument("--etapa", choices=ETAPAS)
    ap.add_argument("--canal", choices=["meta", "google"])
    p = ap.parse_args()
    if not re.fullmatch(r"(?:(?:PI|PES|PBC|PBB)-[A-Z]{3}|BV)-\d{2}", p.lancamento):
        ap.error("Confira o lançamento")
    if not all(re.fullmatch(r"AD\d+", ad) for ad in p.ads):
        ap.error("Use códigos AD, por exemplo AD009 AD008")
    ads = list(dict.fromkeys(map(codigo, p.ads)))
    fontes = [("meta", meta, CONTAS_META), ("google", google, P.GOOGLE_CONTAS.values())]
    resultados, falhas = [], []
    with ThreadPoolExecutor(max_workers=6) as pool:
        tarefas = {pool.submit(fn, conta, p.lancamento, p.etapa, ads): (nome, i)
                   for nome, fn, contas in fontes if p.canal in (None, nome)
                   for i, conta in enumerate(dict.fromkeys(contas), 1)}
        for tarefa in as_completed(tarefas):
            nome, i = tarefas[tarefa]
            try:
                linhas = tarefa.result()
                for linha in linhas:
                    ad, canal, c, g, a, imp, *_ = linha
                    estado = situacao(linha, datetime.now(BR))
                    resultados.append((ad, f"{canal} | {estado} | {imp} impressões hoje | "
                                        f"{c['name']} | {g['name']} | ID {a['id']}"))
            except Exception as exc:
                falhas.append(f"{nome} conta {i} ({type(exc).__name__})")
    print(p.lancamento, p.etapa or "todas as etapas", datetime.now(BR).strftime("%d/%m %H:%M BRT"))
    if falhas:
        print("Parcial. Falha em", ", ".join(sorted(falhas)))
    for ad in ads:
        itens = sorted(s for k, s in resultados if k == ad)
        if not itens:
            print(ad, "não localizado" if not falhas else "inconclusivo")
        for item in itens:
            print(ad, item)
    print("Impressões do dia da conta não comprovam entrega neste instante.")
    return 2 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
