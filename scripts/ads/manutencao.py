"""Manutenção por ID de objetos na Meta. Prévia por padrão."""
import argparse
from datetime import datetime, timedelta
from decimal import Decimal
import json
from pathlib import Path
import re

from scripts.ads import publicacao as pub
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
           and (acao == "historico" or obj["status"] == "PAUSED"
                or (acao == "renomear" and obj["status"] == "ACTIVE")), "Objeto ou status divergente")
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
            exigir(not plano["campanhas"][0].get("campanha_ativa"), "Substituta precisa estar pausada")
            substituta, pendentes, _ = ler_lote(api, plano)
            exigir(not pendentes, "Substituta em revisão")
    return obj, campanha, mudanca, substituta


def ler_ativacao(api, p):
    exigir(p["tipo"] == "anuncio", "Ativação individual exige anúncio")
    aid, sid, cid = (identificador(p[k]) for k in ("id", "conjunto_id", "campanha_id"))
    codigo = p["lancamento"]
    expert = EXPERTS[codigo.split("-")[0]]
    exigir(p["conta"] == P.META_EXPERTS[expert]["conta"], "Conta divergente")
    c = api.get(cid, fields=pub.CAMPOS + ",lifetime_budget")
    g = api.get(sid, fields=pub.CONJUNTO + ",lifetime_budget")
    a = api.get(aid, fields=pub.CAMPOS_REVISAO + ",campaign_id")
    for objeto, chave, nome in ((c, cid, p["campanha"]), (g, sid, p["conjunto"]), (a, aid, p["nome"])):
        exigir(objeto["id"] == chave and objeto["name"] == nome and "act_"+objeto["account_id"] == p["conta"],
               "ID, nome ou conta divergente")
    exigir(c["status"] == g["status"] == "ACTIVE", "Campanha e conjunto precisam estar ativos")
    exigir(g["campaign_id"] == a["campaign_id"] == cid and a["adset_id"] == sid, "Vínculo divergente")
    exigir(f"[{codigo}]" in c["name"], "Lançamento divergente")
    objetivo = (c["objective"], g["destination_type"], g["optimization_goal"])
    trafego = objetivo == ("OUTCOME_TRAFFIC", "WEBSITE", "LANDING_PAGE_VIEWS")
    captacao = objetivo == ("OUTCOME_LEADS", "WEBSITE", "OFFSITE_CONVERSIONS")
    video = objetivo == ("OUTCOME_ENGAGEMENT", "ON_VIDEO", "THRUPLAY")
    replay = objetivo == ("OUTCOME_TRAFFIC", "WEBSITE", "LINK_CLICKS")
    live = objetivo == ("OUTCOME_TRAFFIC", "INSTAGRAM_LIVE", "LINK_CLICKS")
    exigir((trafego and "[tráfego]" in c["name"].lower()) or captacao or video or replay or live,
           "Objetivo, destino ou otimização incompatível")
    promovido = g.get("promoted_object") or {}
    config = P.META_EXPERTS[expert]
    if captacao:
        exigir(promovido.get("pixel_id") == config["pixel_id"] and promovido.get("custom_event_type") == "LEAD",
               "Pixel ou evento de cadastro divergente")
    if video or live:
        exigir(promovido.get("page_id") == config["page_id"], "Página do conjunto divergente")
    exigir(live == (p.get("formato") == "live_instagram"), "Destino de live divergente")
    exigir(pub.horario(g["end_time"]) > datetime.now(BR), "Conjunto encerrado")
    exigir(a["status"] in ("PAUSED", "ACTIVE"), "Status do anúncio incompatível")
    exigir(a["creative"]["id"] == identificador(p["creative_id"]), "Criativo trocado")
    spec = a["creative"].get("object_story_spec") or {}
    if (trafego and not a["creative"].get("asset_feed_spec") and not spec.get("video_data")
            and not (spec.get("link_data") or {}).get("child_attachments")):
        erros, pendente = pub.evidencia(a, expert)
    else:
        from scripts.ads.versoes import validar_peca, pub_estavel
        cr = api.get(p["creative_id"], fields=pub.CRIATIVO)
        exigir(p.get("url") and p.get("usa_comentarios") is False, "Confira o destino aprovado")
        validar_peca(p, cr, expert, thruplay=video, api=api)
        if video:
            exigir(cr["object_story_spec"].get("video_data") or "video_posicionamentos" in p, "Vídeo obrigatório")
        exigir(not a.get("ad_review_feedback") and a["effective_status"] in pub.LIVRE | pub.EM_REVISAO | {"ACTIVE"},
               "Revisão da Meta bloqueia a ativação")
        exigir(any(config["pixel_id"] in t.get("fb_pixel", []) and "offsite_conversion" in t.get("action.type", [])
                   for t in a.get("tracking_specs", [])), "Pixel ausente")
        a = dict(a, creative=pub_estavel(cr))
        erros, pendente = [], a["effective_status"] in pub.EM_REVISAO
    exigir(not erros, "Anúncio bloqueado por " + ", ".join(erros))
    exigir(not (pendente and p.get("aguardar_todos") is True), "Aguardar revisão conforme plano")
    exigir(set(pub.links_do_criativo(a["creative"])) == {p["url"]}, "Destino divergente")
    return c, g, a


def ativar_anuncio(api, p, confirmar=None):
    c, g, a = ler_ativacao(api, p)
    print(p["conta"], c["id"], c["name"], g["id"], g["name"], a["id"], a["name"],
          a["creative"]["id"], p["url"], a["status"], a["effective_status"])
    if a["status"] == "ACTIVE":
        print("Já configurado como ACTIVE. Sem escrita. Confira a entrega na Meta.")
        return
    escopo = {k: v for k, v in p.items() if k not in ("autorizacao", "acao_autorizada", "revisao_humana",
                                                      "rotulos_conferidos")}

    def chave(campanha, conjunto, anuncio):
        fixo = {k: v for k, v in anuncio.items() if k != "effective_status"}
        return assinatura(["ativar-anuncio-v1", escopo, campanha, conjunto, fixo])

    previa = chave(c, g, a)
    print("Solicitar ACTIVE só para este anúncio. Sem alterar verba. Entrega sujeita à Meta e à programação.")
    if confirmar is None:
        print("Prévia sem escrita. Após autorização específica use --confirmar", previa)
        return
    exigir(confirmar == previa, "Prévia alterada")
    exigir(p.get("acao_autorizada") == "ativar" and p.get("autorizacao", "").strip()
           and p.get("revisao_humana", "").strip() and p.get("rotulos_conferidos") is True,
           "Confira autorização da ativação, revisão humana e rótulos")
    exigir(chave(*ler_ativacao(api, p)) == previa, "Base alterada")
    api._enviar(a["id"], status="ACTIVE")
    _, _, atual = ler_ativacao(api, p)
    exigir(atual["status"] == "ACTIVE", "Resultado incerto. Reconcilie o ID antes de repetir")
    print("ACTIVE conferido", atual["id"], "Status efetivo", atual["effective_status"])


def executar(api, p, confirmar=None):
    if p["acao"] in ("garantir_pixel", "definir_fim", "publico_site"):
        from scripts.ads.ajustes_meta import executar_ajuste
        return executar_ajuste(api, p, confirmar)
    if p["acao"] == "ativar":
        return ativar_anuncio(api, p, confirmar)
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
