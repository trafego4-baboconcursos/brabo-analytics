"""Piloto Meta pausado: vídeo ThruPlay (padrão) ou imagem em tráfego (formato imagem_trafego).
Prévia por padrão, uma campanha pausada por vez."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from scripts.ads import padroes as P
from scripts.ads.meta import Meta, targeting_padrao, links_do_criativo
from scripts.ads.verba import assinatura, centavos

BR = timezone(timedelta(hours=-3))
EXPERTS = {"PI": "mateus", "PES": "ivan", "PBB": "felipe"}
FORMATOS = ("video", "imagem_trafego")
CAMPOS = "id,account_id,name,status,objective,daily_budget"
CONJUNTO = ("id,account_id,campaign_id,name,status,start_time,end_time,optimization_goal,"
            "billing_event,destination_type,promoted_object,targeting,daily_budget")
ANUNCIO = "id,account_id,adset_id,name,status,effective_status,tracking_specs,creative{id}"
CRIATIVO = "id,account_id,object_story_spec,asset_feed_spec,url_tags,effective_object_story_id"


def exigir(condicao, motivo):
    if not condicao:
        raise ValueError(motivo)


def identificador(valor):
    exigir(isinstance(valor, str) and re.fullmatch("[0-9]+", valor), "ID ausente ou inválido")
    return valor


def horario(valor):
    instante = datetime.fromisoformat(valor)
    exigir(instante.utcoffset() is not None, "Informe o fuso horário")
    return instante.astimezone(BR)


def montar(p):
    codigo = p["lancamento"]
    exigir(re.fullmatch(r"(PI|PES|PBB)-(JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ)-[0-9]{2}", codigo),
           "Lançamento inválido")
    expert = EXPERTS[codigo.split("-")[0]]
    e = P.META_EXPERTS[expert]
    exigir(p["conta"] == e["conta"], "Conta fora do padrão deste piloto")
    inicio, fim = horario(p["inicio"]), horario(p["fim"])
    exigir(inicio < fim, "Janela inválida")
    nome = p["campanha"]
    exigir(nome.startswith("[MA][pré-qualificação]") and f"[{codigo}]" in nome
           and nome.endswith(inicio.strftime("[%d.%m.%y]")), "Etapa, lançamento ou data do nome divergente")
    exigir(re.match(r"^AD\d+\b", p["anuncio"]) and p["conjunto"].strip(), "Identifique anúncio e conjunto")
    exigir(p.get("categoria_especial") == "nenhuma", "Categoria especial exige configuração própria")
    exigir(p["orcamento_ref"].strip() and p["publico_ref"].strip(), "Informe orçamento e público aprovados")
    verba = centavos(p["diaria"])
    exigir(verba == centavos(p["diaria_plano"]), "Diária diverge do orçamento")
    inc, exc = p["incluir"], p["excluir"]
    exigir(isinstance(inc, list) and inc and isinstance(exc, list) and exc, "Confira públicos e exclusões")
    exigir(len({identificador(i) for i in inc+exc}) == len(inc+exc), "Sobreposição de públicos")
    exigir(p["posicionamento"] in ("reels", "feed"), "Posicionamento inválido")
    formato = p.get("formato", "video")
    exigir(formato in FORMATOS, "Formato inválido")
    trafego = formato == "imagem_trafego"
    if trafego:
        exigir(p["posicionamento"] == "feed" and "[tráfego]" in nome.lower() and "[reels]" not in nome.lower(),
               "Imagem em tráfego exige posicionamento feed e a tag [tráfego] no nome")
        exigir(urlsplit(p.get("url") or "").scheme == "https", "Imagem em tráfego exige a URL aprovada da LP")
    else:
        exigir("[tráfego]" not in nome.lower(), "Tag [tráfego] só no formato imagem_trafego")
    reels = p["posicionamento"] == "reels"
    exigir(reels == ("[reels]" in nome.lower()), "Posicionamento diverge do nome")
    alvo = targeting_padrao(inc, exc, sao_paulo=expert == "ivan", reels=reels)
    if not reels:
        alvo.update(P.POSICOES_FEED)
    campanha = dict(name=nome, status="PAUSED", objective="OUTCOME_TRAFFIC" if trafego else "OUTCOME_ENGAGEMENT",
                    special_ad_categories=[], buying_type="AUCTION", is_adset_budget_sharing_enabled=False)
    meta_conjunto = (dict(optimization_goal="LANDING_PAGE_VIEWS", destination_type="WEBSITE") if trafego else
                     dict(optimization_goal="THRUPLAY", destination_type="ON_VIDEO", promoted_object={"page_id": e["page_id"]}))
    conjunto = dict(name=p["conjunto"], status="PAUSED", billing_event="IMPRESSIONS", **meta_conjunto,
                    targeting=alvo, start_time=inicio.isoformat(), end_time=fim.isoformat(),
                    daily_budget=str(verba), bid_strategy="LOWEST_COST_WITHOUT_CAP", **P.REGULACAO_BR)
    return expert, campanha, conjunto


def validar_criativo(p, cr, expert, *, existente=False):
    exigir(cr["id"] == identificador(p["creative_id"]) and "act_"+cr["account_id"] == p["conta"],
           "Criativo de outra conta ou ID")
    oss = cr.get("object_story_spec") or {}
    if existente:
        e = P.META_EXPERTS[expert]
        exigir(oss.get("page_id") == e["page_id"] and not cr.get("asset_feed_spec")
               and oss.get("instagram_user_id", e["instagram_user_id"]) == e["instagram_user_id"],
               "Página, Instagram ou formato dinâmico incompatível")
        link = oss.get("link_data") or {}
        cards = link.get("child_attachments") or []
        exigir(bool(link) != bool((oss.get("video_data") or {}).get("video_id")), "Mídia ambígua ou ausente")
        if link:
            exigir(p.get("url") and link.get("link") and (link.get("image_hash") or cards), "Imagem ou LP ausente")
            if cards:
                exigir(len(cards) >= 2 and all(c.get("link") and (c.get("image_hash") or c.get("video_id"))
                                               for c in cards), "Carrossel incompleto")
        for item in [link, *cards]:
            destino = ((item.get("call_to_action") or {}).get("value") or {}).get("link")
            exigir(not destino or destino == p.get("url"), "CTA divergente")
    elif p.get("formato") == "imagem_trafego":
        link_data = oss.get("link_data") or {}
        exigir(not cr.get("asset_feed_spec") and not oss.get("video_data") and not link_data.get("child_attachments")
               and oss.get("page_id") == P.META_EXPERTS[expert]["page_id"] and link_data.get("image_hash"),
               "Este piloto requer uma única imagem da Página")
        exigir(p.get("url") and p.get("usa_comentarios") is False, "Imagem em tráfego usa LP, sem fluxo de comentários")
    else:
        exigir(not cr.get("asset_feed_spec"), "Este piloto requer um único vídeo")
        exigir(oss.get("page_id") == P.META_EXPERTS[expert]["page_id"] and (oss.get("video_data") or {}).get("video_id"),
               "Página ou vídeo divergente")
    exigir(p["revisao_criativo"].strip() and p["reprovacao_resolvida"] is True,
           "Revisar copy, histórico de reprovação e autorização da Página")
    links = links_do_criativo(cr)
    if p.get("url"):
        url = urlsplit(p["url"])
        exigir(url.scheme == "https" and url.hostname and not url.username and not url.password
               and "utm_" not in url.query.lower() and set(links) == {p["url"]}, "Destino não confirmado")
        exigir(cr.get("url_tags") == P.UTM_META, "UTM obrigatória divergente")
    if not p.get("url") or p.get("usa_comentarios") is True:
        exigir((p.get("url") or not links) and cr.get("effective_object_story_id") and
               cr["effective_object_story_id"] == p.get("post_testado") and p.get("teste_entrega", "").strip(),
               "Sem LP, valide a entrega da automação no mesmo post")
    exigir(isinstance(p.get("usa_comentarios"), bool) and (p.get("url") or p["usa_comentarios"]),
           "Confirme o fluxo de comentários")
    exigir(p["cta_validado"] is True, "CTA não validado")


def conferir_alvo(real, esperado):
    for campo in ("custom_audiences", "excluded_custom_audiences"):
        exigir(sorted(a["id"] for a in real.get(campo, [])) == sorted(a["id"] for a in esperado[campo]),
               "Audiências divergentes")
    for campo in ("age_min", "age_max", "targeting_automation", "geo_locations",
                  "publisher_platforms", "facebook_positions", "instagram_positions"):
        a, b = real.get(campo), esperado.get(campo)
        if isinstance(b, list):
            a, b = sorted(a or []), sorted(b)
        exigir(a == b, f"Segmentação divergente em {campo}")
    # O Meta acrescenta sozinho estes padrões (público semelhante ou público de clientes); qualquer outro valor continua bloqueado.
    padroes = ({"lookalike": 1, "custom_audience": 0}, {"lookalike": 0, "custom_audience": 1})
    extras = set(real) - set(esperado) - ({"targeting_relaxation_types"} if real.get("targeting_relaxation_types") in padroes
                                          and esperado["custom_audiences"] else set())
    exigir(not extras, "Há segmentação adicional não aprovada")


def conferir_piloto(api, p, cid, sid, ativos=()):
    expert, camp, grupo = montar(p)
    cid, sid = map(identificador, (cid, sid))
    c = api.get(cid, fields=CAMPOS)
    s = api.get(sid, fields=CONJUNTO)
    for obj, chave, nome in ((c,cid,camp["name"]), (s,sid,grupo["name"])):
        exigir(obj["id"] == chave and "act_"+obj["account_id"] == p["conta"] and obj["name"] == nome,
               "ID, conta ou nome divergente")
        exigir(obj["status"] == ("ACTIVE" if chave in ativos else "PAUSED"), "Status inesperado")
    exigir(c["objective"] == camp["objective"] and not int(c.get("daily_budget") or 0), "Objetivo ou CBO divergente")
    exigir(s["campaign_id"] == cid, "Vínculo incorreto")
    exigir([x["id"] for x in api.adsets(cid, campos="id")] == [sid], "Piloto contém outros objetos")
    conferir_alvo(s["targeting"], grupo["targeting"])
    for campo in ("start_time", "end_time"):
        exigir(horario(s[campo]) == horario(grupo[campo]), "Horário divergente")
    for campo in ("daily_budget", "optimization_goal", "billing_event", "destination_type", "promoted_object"):
        exigir(s.get(campo) == grupo.get(campo), f"Conjunto divergente em {campo}")
    return c, s


def validar_objetos(api, p, ids, ativos=()):
    cid, sid, aid = map(identificador, ids)
    conferir_piloto(api, p, cid, sid, ativos)
    exigir([x["id"] for x in api.anuncios(cid, campos="id")] == [aid], "Piloto contém outros objetos")
    return conferir_anuncio(api, p, sid, aid, EXPERTS[p["lancamento"].split("-")[0]], ativos)


def conferir_anuncio(api, p, sid, aid, expert, ativos=()):
    a = api.get(identificador(aid), fields=ANUNCIO)
    exigir(a["id"] == aid and a["adset_id"] == sid and "act_"+a["account_id"] == p["conta"]
           and a["name"] == p["anuncio"], "Vínculo incorreto")
    exigir(a["status"] == ("ACTIVE" if aid in ativos else "PAUSED"), "Status inesperado")
    exigir(a["creative"]["id"] == p["creative_id"], "Criativo trocado")
    exigir(any(P.META_EXPERTS[expert]["pixel_id"] in spec.get("fb_pixel", [])
               and "offsite_conversion" in spec.get("action.type", []) for spec in a.get("tracking_specs", [])),
           "Pixel ausente")
    exigir(a["effective_status"] in {"PAUSED", "CAMPAIGN_PAUSED", "ADSET_PAUSED", "ACTIVE", "IN_PROCESS",
                                    "PENDING_REVIEW", "PREAPPROVED"}, "Revisão do anúncio bloqueia publicação")
    return a["effective_status"]


def executar(api, p, ids=None, confirmar=None, retomar=None):
    exigir(not (ids and retomar), "Separe retomada e ativação")
    expert, camp, grupo = montar(p)
    def criativo():
        cr = api.get(identificador(p["creative_id"]), fields=CRIATIVO)
        validar_criativo(p, cr, expert)
        return cr

    cr = criativo()
    if p.get("origem"):
        origem = api.get(identificador(p["origem"]), fields=CAMPOS)
        exigir(origem["objective"] == camp["objective"] and "act_"+origem["account_id"] == p["conta"]
               and origem["name"] == p["nome_origem"], "Modelo de duplicação divergente")
    def incompleto():
        base = conferir_piloto(api, p, *retomar)
        exigir(not api.anuncios(retomar[0], campos="id"), "Já existe anúncio. Confira os IDs.")
        exigir(horario(p["fim"]) > datetime.now(BR), "Piloto encerrado")
        return base

    if retomar:
        base = incompleto()
    elif ids:
        status = validar_objetos(api, p, ids)
        exigir(status in ("PAUSED", "CAMPAIGN_PAUSED", "ADSET_PAUSED", "PREAPPROVED"),
               "Aguarde a revisão antes de ativar")
        exigir(p.get("revisao_piloto", "").strip(), "Falta aceite do piloto")
        exigir(horario(p["fim"]) > datetime.now(BR), "Piloto encerrado")
    else:
        exigir(horario(p["inicio"]) > datetime.now(BR), "Agende o piloto antes do início")
        exigir(not any(x["name"] == camp["name"] for x in api.campanhas(p["conta"], p["lancamento"])),
               "Nome já existente. Reconcilie os IDs antes de criar")
    chave = assinatura([p, ids, camp, grupo, cr, retomar, base if retomar else None])
    print("Ativar" if ids else "Retomar pausado" if retomar else "Criar piloto pausado", p["conta"], camp["name"], grupo["name"],
          p["anuncio"], p["diaria"], p["inicio"], p["fim"], p.get("url") or p["post_testado"])
    print("Públicos", p["incluir"], "Exclusões", p["excluir"], "Criativo", p["creative_id"],
          "Origem", p.get("origem"), "Orçamento", p["orcamento_ref"], "IDs", ids or retomar)
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação explícita use --confirmar", chave)
        return
    exigir(confirmar == chave, "Prévia alterada")
    if retomar:
        cid, sid = retomar
        exigir(criativo() == cr and incompleto() == base, "Prévia alterada")
        aid = api._criar_anuncio_pausado(p["conta"], sid, p["anuncio"], p["creative_id"], expert)
        print("Anúncio pausado", aid)
        validar_objetos(api, p, [cid, sid, aid])
    elif ids:
        ativos = []
        for obj in reversed(ids):  # campanha por último
            exigir(criativo() == cr, "Criativo mudou")
            status = validar_objetos(api, p, ids, ativos)
            exigir(status not in ("PENDING_REVIEW", "IN_PROCESS"), "Revisão pendente")
            api._enviar(obj, status="ACTIVE")
            ativos.append(obj)
            print("Solicitada ativação", obj)
        validar_objetos(api, p, ids, ativos)
        print("Status configurado nos três níveis. Confira entrega e revisão na plataforma.")
    else:
        conta = p["conta"]
        cid = identificador(api._enviar(conta+"/campaigns", **camp)["id"])
        print("Campanha", cid)
        criada = api.get(cid, fields=CAMPOS)
        exigir(criada["status"] == "PAUSED" and criada["name"] == camp["name"]
               and "act_"+criada["account_id"] == conta, "Campanha piloto divergente")
        sid = identificador(api._enviar(conta+"/adsets", campaign_id=cid, **grupo)["id"])
        print("Conjunto", sid)
        criado = api.get(sid, fields=CONJUNTO)
        exigir(criado["campaign_id"] == cid and criado["status"] == "PAUSED"
               and criado["daily_budget"] == grupo["daily_budget"]
               and horario(criado["start_time"]) == horario(p["inicio"]), "Conjunto piloto divergente")
        conferir_alvo(criado["targeting"], grupo["targeting"])
        exigir(criativo() == cr, "Criativo mudou")
        aid = api._criar_anuncio_pausado(conta, sid, p["anuncio"], p["creative_id"], expert)
        print("Anúncio", aid)
        validar_objetos(api, p, [cid, sid, aid])
        print("Piloto conferido. Aguarde revisão humana antes de replicar ou ativar.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plano", type=Path)
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--retomar", nargs=2, metavar=("CAMPANHA", "CONJUNTO"))
    modo.add_argument("--ativar", nargs=3, metavar=("CAMPANHA","CONJUNTO","ANUNCIO"))
    parser.add_argument("--confirmar")
    args = parser.parse_args()
    try:
        executar(Meta(), json.loads(args.plano.read_text(encoding="utf-8-sig")), args.ativar, args.confirmar, args.retomar)
    except Exception as e:
        print("Interrompido. Confira os IDs antes de retomar.", str(e) if type(e) is ValueError else type(e).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
