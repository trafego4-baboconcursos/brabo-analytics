"""Manutenção por ID de objetos pausados na Meta. Prévia por padrão."""
import argparse
from datetime import datetime, timedelta
from decimal import Decimal
import json
from pathlib import Path
import re

from scripts.ads.publicacao import BR, Meta, P, EXPERTS, identificador, exigir, assinatura, ler_lote

CAMPOS = {"campanha": "objective", "conjunto": "campaign_id,optimization_goal",
          "anuncio": "adset_id,campaign_id,creative{id}"}
STATUS = {"arquivar": "ARCHIVED", "excluir": "DELETED", "substituir": "ARCHIVED"}


def ler(api, p):
    tipo, acao = p["tipo"], p["acao"]
    chave = identificador(p["id"])
    codigo = p["lancamento"]
    expert = EXPERTS[codigo.split("-")[0]]
    exigir(p["conta"] == P.META_EXPERTS[expert]["conta"], "Conta divergente")
    obj = api.get(chave, fields="id,name,status,account_id," + CAMPOS[tipo])
    exigir(obj["id"] == chave and "act_"+obj["account_id"] == p["conta"] and obj["name"] == p["nome"]
           and (acao == "historico" or obj["status"] == "PAUSED"), "Objeto divergente ou não pausado")
    campanha = obj
    if tipo != "campanha":
        cid = identificador(p["campanha_id"])
        exigir(obj["campaign_id"] == cid, "Campanha divergente")
        campanha = api.get(cid, fields="id,name,account_id,status")
        exigir(campanha["id"] == cid and "act_"+campanha["account_id"] == p["conta"], "Outra campanha")
    exigir(f"[{codigo}]" in campanha["name"], "Lançamento divergente")
    if tipo == "anuncio":
        exigir(obj["adset_id"] == identificador(p["conjunto_id"]), "Conjunto divergente")
    substituta = None
    if acao == "historico":
        dias = p.get("dias", 7)
        exigir(type(dias) is int and 1 <= dias <= 30, "Use 1 a 30 dias")
        agora = datetime.now(BR)
        eventos = api.listar(p["conta"]+"/activities", fields="event_time,event_type,object_id",
                             since=int((agora-timedelta(days=dias)).timestamp()), until=int(agora.timestamp()))
        return [evento for evento in eventos if str(evento.get("object_id")) == chave]
    if acao == "renomear":
        nome = p["novo_nome"]
        exigir(nome.strip() and nome != obj["name"], "Nome inválido")
        if tipo == "campanha":
            exigir(f"[{codigo}]" in nome and "[cbo]" not in nome.casefold(), "Nome fora do padrão")
            pares = api.campanhas(p["conta"], codigo)
        elif tipo == "conjunto":
            pares = api.adsets(p["campanha_id"], campos="id,name")
        else:
            ad = re.match(r"^AD[0-9]+\b", obj["name"])
            exigir(ad and re.match(r"^"+ad[0]+r"\b", nome), "Preserve o código do anúncio")
            pares = api.anuncios(p["conjunto_id"], campos="id,name")
        exigir(not any(x["id"] != chave and x["name"].strip().casefold() == nome.strip().casefold()
                       for x in pares), "Nome já utilizado")
        mudanca = {"name": nome}
    else:
        exigir(acao in STATUS, "Operação inválida")
        mudanca = {"status": STATUS[acao]}
        if acao == "excluir":
            gasto = api.get(chave+"/insights", fields="spend", date_preset="maximum")
            exigir(isinstance(gasto.get("data"), list) and not gasto.get("paging", {}).get("next")
                   and all(Decimal(str(row["spend"])) == 0 for row in gasto["data"]),
                   "Gasto detectado ou histórico incompleto. Preserve o objeto")
        if acao == "substituir":
            plano = p["substituta"]
            exigir(tipo == "campanha" and plano["conta"] == p["conta"] and plano["lancamento"] == codigo
                   and len(plano["campanhas"]) == 1 and plano["campanhas"][0]["campanha_id"] != chave,
                   "Confira a substituta")
            substituta, pendentes, _ = ler_lote(api, plano)
            exigir(not pendentes, "Substituta em revisão")
    return obj, campanha, mudanca, substituta


def executar(api, p, confirmar=None):
    if p["acao"] == "historico":
        exigir(confirmar is None, "Histórico é somente leitura")
        eventos = ler(api, p)
        print(p["id"], len(eventos), "eventos encontrados")
        for evento in eventos:
            print(evento["event_time"], evento["event_type"])
        return
    base = ler(api, p)
    obj, campanha, mudanca, _ = base
    escopo = {k: v for k, v in p.items() if k not in ("autorizacao", "acao_autorizada")}
    chave = assinatura(["manutencao", escopo, base])
    print(p["acao"], p["conta"], campanha["name"], campanha["id"], obj["id"], obj["name"], mudanca)
    if p["acao"] == "substituir":
        print("Preservar substituta pausada", p["substituta"]["campanhas"][0]["campanha_id"])
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação específica use --confirmar", chave)
        return
    exigir(chave == confirmar and p.get("autorizacao", "").strip()
           and p.get("acao_autorizada") == p["acao"], "Prévia alterada ou falta autorização específica")
    exigir(ler(api, p) == base, "Objeto alterado")
    api._enviar(obj["id"], **mudanca)
    atual = api.get(obj["id"], fields="id,name,status,effective_status")
    exigir(atual["id"] == obj["id"] and all(atual.get(k) == v or
           (k == "status" and atual.get("effective_status") == v) for k, v in mudanca.items()),
           "Resultado incerto. Confira o ID antes de continuar")
    print("Conferido", obj["id"], mudanca)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plano", type=Path)
    parser.add_argument("--confirmar")
    args = parser.parse_args()
    try:
        executar(Meta(), json.loads(args.plano.read_text(encoding="utf-8-sig")), args.confirmar)
    except Exception as exc:
        print("Interrompido. Reconcilie por ID.", str(exc) if type(exc) is ValueError else type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
