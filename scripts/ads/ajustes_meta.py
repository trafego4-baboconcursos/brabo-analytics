"""Ajustes por ID e público de site. Prévia de leitura por padrão."""
from datetime import datetime
import json
import re

from scripts.ads.meta import regra_site_por_url
from scripts.ads.publicacao import BR, EXPERTS, P, assinatura, exigir, horario, identificador


def _objeto(api, p, chave, campos):
    obj = api.get(identificador(chave), fields="id,name,status,account_id," + campos)
    exigir(obj["id"] == chave and "act_" + obj["account_id"] == p["conta"]
           and obj["status"] in ("ACTIVE", "PAUSED"), "Confira ID, conta e status")
    return obj


def _base(api, p, pixel):
    if p["acao"] == "publico_site":
        dias, urls = p["dias"], p["url_contem"]
        exigir(type(dias) is int and 1 <= dias <= 180, "Retenção inválida")
        exigir(isinstance(urls, list) and urls and all(isinstance(u, str) and u.strip()
               and u == u.strip() and u not in ("/", "*") for u in urls), "Filtro de URL inválido")
        exigir(p["nome"].strip() and p["lancamento"] in p["nome"], "Identifique o lançamento no público")
        existentes = api.listar(p["conta"] + "/customaudiences", fields="id,name")
        exigir(not any(x["name"].strip().casefold() == p["nome"].strip().casefold()
                       for x in existentes), "Público já existe. Reconcilie o ID")
        return regra_site_por_url([pixel], urls, dias)
    cid = p["campanha_id"]
    c = _objeto(api, p, cid, "objective")
    exigir(f'[{p["lancamento"]}]' in c["name"], "Campanha fora do lançamento")
    if p["acao"] == "definir_fim" and "conjunto_id" not in p:
        exigir(p["nome"] == c["name"], "Nome de campanha divergente")
        grupos = sorted(api.adsets(cid, campos="id,name,status,account_id,campaign_id,start_time,end_time"),
                        key=lambda g: g["id"])
        exigir(grupos and len({g["id"] for g in grupos}) == len(grupos), "Confira os conjuntos da campanha")
        for g in grupos:
            identificador(g["id"])
            exigir(g["campaign_id"] == cid and "act_" + g["account_id"] == p["conta"]
                   and g["status"] in ("ACTIVE", "PAUSED")
                   and horario(p["fim"]) > max(datetime.now(BR), horario(g["start_time"])),
                   "Confira os conjuntos e a nova data de fim")
        return c, grupos
    sid = p["conjunto_id"]
    g = _objeto(api, p, sid, "campaign_id,start_time,end_time")
    exigir(g["campaign_id"] == cid, "Conjunto de outra campanha")
    if p["acao"] == "definir_fim":
        exigir(g["name"] == p["nome"] and horario(p["fim"]) > max(datetime.now(BR), horario(g["start_time"])),
               "Confira conjunto e nova data de fim")
        return c, g
    a = _objeto(api, p, p["id"], "campaign_id,adset_id,tracking_specs")
    exigir(a["name"] == p["nome"] and a["campaign_id"] == cid and a["adset_id"] == sid,
           "Anúncio fora do plano")
    for t in a.get("tracking_specs", []):
        if t.get("fb_pixel"):
            exigir(set(map(str, t["fb_pixel"])) == {pixel} and "offsite_conversion" in t.get("action.type", []),
                   "Pixel diferente ou rastreamento incompleto. Confira antes de alterar")
    return c, g, a


def executar_ajuste(api, p, confirmar=None):
    acao = p["acao"]
    codigo = p["lancamento"]
    exigir(re.fullmatch(r"(PI|PES|PBB|PBC)-[A-Z]{3}-[0-9]{2}", codigo), "Lançamento inválido")
    expert = P.META_EXPERTS[EXPERTS[codigo.split("-")[0]]]
    pixel = expert["pixel_id"]
    exigir(p["conta"] == expert["conta"] and p.get("pixel_id", pixel) == pixel, "Conta ou pixel divergente")
    if acao == "garantir_pixel":
        exigir(p.get("tipo", "anuncio") == "anuncio", "Informe o anúncio do pixel")
    if acao == "definir_fim":
        exigir(p.get("tipo") == ("conjunto" if "conjunto_id" in p else "campanha"),
               "Informe tipo conjunto com conjunto_id ou campanha para todos os conjuntos")
    base = _base(api, p, pixel)
    if acao == "garantir_pixel":
        if any(t.get("fb_pixel") for t in base[2].get("tracking_specs", [])):
            print("Pixel já presente", p["id"])
            return
        print("Adicionar pixel", pixel, p["id"], p["nome"])
    elif acao == "definir_fim":
        grupos = base[1] if isinstance(base[1], list) else [base[1]]
        pendentes = [g for g in grupos if not g.get("end_time") or horario(g["end_time"]) != horario(p["fim"])]
        if not pendentes:
            print("Fim já configurado")
            return
        for g in pendentes:
            print("Fim do conjunto", g["id"], g["name"], g.get("end_time"), "para", p["fim"])
    else:
        print("Criar público", p["conta"], p["nome"], base)
    plano = {k: v for k, v in p.items() if k not in ("autorizacao", "acao_autorizada")}
    chave = assinatura([plano, base, pixel])
    if confirmar is None:
        print("Prévia sem escrita. Após autorização específica use --confirmar", chave)
        return
    exigir(chave == confirmar and p.get("acao_autorizada") == acao and p.get("autorizacao", "").strip(),
           "Confira autorização e prévia")
    exigir(_base(api, p, pixel) == base, "Base alterada")
    if acao == "publico_site":
        aid = identificador(api.post(p["conta"] + "/customaudiences", name=p["nome"], rule=base)["id"])
        print("Público", aid, flush=True)
        obj = api.get(aid, fields="id,name,account_id,rule")
        regra = obj["rule"]
        exigir(obj["id"] == aid and obj["name"] == p["nome"] and "act_" + obj["account_id"] == p["conta"]
               and (json.loads(regra) if isinstance(regra, str) else regra) == base, "Confira a regra criada por ID")
        return aid
    if acao == "definir_fim":
        for g in pendentes:
            item = dict(p, tipo="conjunto", conjunto_id=g["id"], nome=g["name"])
            exigir(_base(api, item, pixel) == (base[0], g), "Conjunto mudou durante o lote")
            api.post(g["id"], end_time=p["fim"])
            c, atual = _base(api, item, pixel)
            exigir(c == base[0] and horario(atual["end_time"]) == horario(p["fim"])
                   and atual["status"] == g["status"], "Confira data ou status")
            print("Fim conferido", g["id"], flush=True)
        if p["tipo"] == "campanha":
            _, finais = _base(api, p, pixel)
            exigir([g["id"] for g in finais] == [g["id"] for g in grupos]
                   and all(horario(g["end_time"]) == horario(p["fim"]) for g in finais),
                   "Inventário mudou. Reconcilie os conjuntos")
    else:
        api.garantir_pixel(p["id"], pixel)
        c, g, a = _base(api, p, pixel)
        exigir((c, g) == base[:2] and a["status"] == base[2]["status"]
               and any(t.get("fb_pixel") for t in a["tracking_specs"]), "Confira o pixel e os vínculos")
    print("Conferido por ID", acao)
