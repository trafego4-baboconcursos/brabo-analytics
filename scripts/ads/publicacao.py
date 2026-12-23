"""Piloto Meta pausado: video, imagem_trafego, imagem_alcance ou captacao_sem_anuncios (campanha e conjuntos).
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
EXPERTS = {**P.EXPERT_POR_PREFIXO, "PBC": P.EXPERT_POR_PREFIXO["PBB"]}
IMAGENS = ("imagem_trafego", "imagem_alcance")
FORMATOS = ("video", *IMAGENS)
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
    exigir(re.fullmatch(r"(PI|PES|PBB|PBC)-(JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ)-[0-9]{2}", codigo),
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
    exigir(p["posicionamento"] in ("reels", "feed", "feed_story"), "Posicionamento inválido")
    formato = p.get("formato", "video")
    exigir(formato in FORMATOS, "Formato inválido")
    trafego = formato == "imagem_trafego"
    alcance = formato == "imagem_alcance"
    if alcance:
        exigir(p["posicionamento"] == "feed" and re.fullmatch(
            r"\[MA\]\[pré-qualificação\]\[(?:frio|quente|específico)\]\[imagem\]\[" +
            re.escape(codigo) + r"\]\[\d{2}\.\d{2}\.\d{2}\]", nome),
            "PQ-4: imagem de alcance só no Feed, sem tag de objetivo")
        exigir(urlsplit(p.get("url") or "").scheme == "https", "Imagem de alcance exige LP aprovada")
    elif trafego:
        exigir(p["posicionamento"] in ("feed", "feed_story") and "[tráfego]" in nome.lower() and "[reels]" not in nome.lower(),
               "Imagem em tráfego exige posicionamento feed e a tag [tráfego] no nome")
        exigir(urlsplit(p.get("url") or "").scheme == "https", "Imagem em tráfego exige a URL aprovada da LP")
    else:
        exigir("[tráfego]" not in nome.lower(), "Tag [tráfego] só no formato imagem_trafego")
    reels = p["posicionamento"] == "reels"
    exigir(reels == ("[reels]" in nome.lower()), "Posicionamento diverge do nome")
    alvo = targeting_padrao(inc, exc, sao_paulo=expert == "ivan", reels=reels)
    if not reels:
        alvo.update(P.POSICOES_FEED)
    if p["posicionamento"] == "feed_story":
        exigir(("imagem_posicionamentos" if trafego else "video_posicionamentos") in p,
               "Faltam as duas mídias para Feed e Story")
        for campo in ("facebook_positions", "instagram_positions"):
            alvo[campo] = P.POSICOES_FEED[campo] + P.POSICOES_REELS[campo]
    campanha = dict(name=nome, status="PAUSED", objective="OUTCOME_TRAFFIC" if trafego else "OUTCOME_ENGAGEMENT",
                    special_ad_categories=[], buying_type="AUCTION", is_adset_budget_sharing_enabled=False)
    meta_conjunto = (dict(optimization_goal="LANDING_PAGE_VIEWS", destination_type="WEBSITE") if trafego else
                     dict(optimization_goal="THRUPLAY", destination_type="ON_VIDEO", promoted_object={"page_id": e["page_id"]}))
    if alcance:
        campanha["objective"] = "OUTCOME_AWARENESS"
        meta_conjunto = dict(optimization_goal="REACH", destination_type="UNDEFINED")
    conjunto = dict(name=p["conjunto"], status="PAUSED", billing_event="IMPRESSIONS", **meta_conjunto,
                    targeting=alvo, start_time=inicio.isoformat(), end_time=fim.isoformat(),
                    daily_budget=str(verba), bid_strategy="LOWEST_COST_WITHOUT_CAP", **P.REGULACAO_BR)
    modo = p.get("modo", "CBO")
    exigir(modo in ("CBO", "ABO"), "Modo de verba inválido")
    if modo == "CBO":
        exigir("[cbo]" not in nome.casefold(), "Retire a tag [CBO] do nome")
        exigir(verba >= centavos(P.META_CBO_MINIMO), "CBO abaixo do mínimo")
        campanha.pop("is_adset_budget_sharing_enabled")
        campanha.update(daily_budget=conjunto.pop("daily_budget"), bid_strategy=conjunto.pop("bid_strategy"))
    else:
        exigir(p.get("autorizacao_abo", "").strip(), "ABO exige referência do pedido explícito")
    return expert, campanha, conjunto


def validar_criativo(p, cr, expert, *, existente=False, validar_posicionamentos=None, api=None):
    exigir(cr["id"] == identificador(p["creative_id"]) and "act_"+cr["account_id"] == p["conta"],
           "Criativo de outra conta ou ID")
    oss = cr.get("object_story_spec") or {}
    if not existente and ({"video_posicionamentos", "imagem_posicionamentos"} & p.keys()):
        from scripts.ads.versoes import validar_peca
        exigir(p["posicionamento"] == "feed_story", "Confira os posicionamentos do conjunto")
        return validar_peca(p, cr, expert, thruplay=p.get("formato", "video") == "video", api=api)
    if p.get("formato") == "imagem_alcance":
        exigir(oss.get("instagram_user_id") == P.META_EXPERTS[expert]["instagram_user_id"],
               "Confira o Instagram da imagem de alcance")
    if existente:
        e = P.META_EXPERTS[expert]
        exigir(oss.get("page_id") == e["page_id"]
               and oss.get("instagram_user_id", e["instagram_user_id"]) == e["instagram_user_id"],
               "Página, Instagram ou formato dinâmico incompatível")
        link = oss.get("link_data") or {}
        cards = link.get("child_attachments") or []
        if validar_posicionamentos is not None:
            exigir(not link and not oss.get("video_data") and p.get("url")
                   and p.get("usa_comentarios") is False, "Posicionamentos exigem LP e mídia única por posição")
            validar_posicionamentos(cr.get("asset_feed_spec"))
        else:
            exigir(not cr.get("asset_feed_spec"), "Formato dinâmico incompatível")
            exigir(bool(link) != bool((oss.get("video_data") or {}).get("video_id")), "Mídia ambígua ou ausente")
        if link:
            exigir(p.get("url") and link.get("link") and (link.get("image_hash") or cards), "Imagem ou LP ausente")
            if cards:
                exigir(len(cards) >= 2 and all(c.get("link") and (c.get("image_hash") or c.get("video_id"))
                                               for c in cards), "Carrossel incompleto")
        for item in [link, *cards]:
            destino = ((item.get("call_to_action") or {}).get("value") or {}).get("link")
            exigir(not destino or destino == p.get("url"), "CTA divergente")
    elif p.get("formato") in IMAGENS:
        link_data = oss.get("link_data") or {}
        exigir(not cr.get("asset_feed_spec") and not oss.get("video_data") and not link_data.get("child_attachments")
               and oss.get("page_id") == P.META_EXPERTS[expert]["page_id"] and link_data.get("image_hash"),
               "Este piloto requer uma única imagem da Página")
        exigir(p.get("url") and p.get("usa_comentarios") is False, "Imagem usa LP, sem fluxo de comentários")
    else:
        exigir(not cr.get("asset_feed_spec"), "Este piloto requer um único vídeo")
        exigir(oss.get("page_id") == P.META_EXPERTS[expert]["page_id"] and (oss.get("video_data") or {}).get("video_id"),
               "Página ou vídeo divergente")
    exigir(p.get("cta_validado") is not False or (p.get("formato") in IMAGENS and not existente), "CTA não conferido")
    exigir(p.get("revisao_criativo", "").strip(), "Falta referência da revisão humana da peça e Página")
    historico = p.get("historico_revisao")
    exigir(historico in ("sem_reprovacao", "corrigida") and p.get("fonte_revisao", "").strip(),
           "Informe histórico e fonte. Um booleano não comprova a revisão")
    exigir(p.get("reprovacao_resolvida") is not False and
           (historico != "corrigida" or p.get("evidencia_correcao", "").strip()),
           "Reprovação sem evidência de correção")
    links = links_do_criativo(cr)
    if p.get("url"):
        url = urlsplit(p["url"])
        live = existente and p.get("formato") == "live_instagram" and url.hostname == "instagram.com"
        exigir((url.scheme == "https" or (live and url.scheme == "http"))
               and url.hostname and not url.username and not url.password
               and "utm_" not in url.query.lower() and set(links) == {p["url"]}, "Destino não confirmado")
        exigir(cr.get("url_tags") == P.UTM_META, "UTM obrigatória divergente")
    if not p.get("url") or p.get("usa_comentarios") is True:
        exigir((p.get("url") or not links) and cr.get("effective_object_story_id") and
               cr["effective_object_story_id"] == p.get("post_testado") and p.get("teste_entrega", "").strip(),
               "Sem LP, valide a entrega da automação no mesmo post")
    exigir(isinstance(p.get("usa_comentarios"), bool) and (p.get("url") or p["usa_comentarios"]),
           "Confirme o fluxo de comentários")
    if p.get("formato") in IMAGENS and not existente:
        cta = (oss.get("link_data") or {}).get("call_to_action") or {}
        exigir(cta.get("type") and (cta.get("value") or {}).get("link") == p["url"], "CTA divergente")
    else:
        exigir(p.get("cta_validado") is True, "CTA não validado")


def conferir_alvo(real, esperado):
    for campo in ("flexible_spec", "age_range"):
        if campo in esperado:
            exigir(real.get(campo) == esperado[campo], f"Segmentação divergente em {campo}")
    for campo in ("custom_audiences", "excluded_custom_audiences"):
        exigir(sorted(a["id"] for a in real.get(campo, [])) == sorted(a["id"] for a in esperado[campo]),
               "Audiências divergentes")
    for campo in ("age_min", "age_max", "targeting_automation", "geo_locations",
                  "publisher_platforms", "facebook_positions", "instagram_positions"):
        a, b = real.get(campo), esperado.get(campo)
        if campo == "geo_locations":
            # Em ThruPlay o Meta descarta frequently_in; as reels de origem ficam só com home e recent.
            a, b = [{**x, "location_types": sorted(set(x.get("location_types", [])) - {"frequently_in"})} if isinstance(x, dict) else x
                    for x in (a, b)]
        if isinstance(b, list):
            a, b = sorted(a or []), sorted(b)
        exigir(a == b, f"Segmentação divergente em {campo}")
    # O Meta acrescenta sozinho estes padrões (público semelhante ou público de clientes); qualquer outro valor continua bloqueado.
    padroes = ({"lookalike": 1, "custom_audience": 0}, {"lookalike": 0, "custom_audience": 1})
    extras = set(real) - set(esperado) - ({"targeting_relaxation_types"} if real.get("targeting_relaxation_types") in padroes
                                          and esperado["custom_audiences"] else set())
    if esperado.get("flexible_spec") and real.get("targeting_relaxation_types") == {"lookalike": 0, "custom_audience": 0}:
        extras.discard("targeting_relaxation_types")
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
    exigir(c["objective"] == camp["objective"] and int(c.get("daily_budget") or 0) == int(camp.get("daily_budget", 0)), "Objetivo ou CBO divergente")
    exigir(s["campaign_id"] == cid, "Vínculo incorreto")
    exigir([x["id"] for x in api.adsets(cid, campos="id")] == [sid], "Piloto contém outros objetos")
    conferir_alvo(s["targeting"], grupo["targeting"])
    for campo in ("start_time", "end_time"):
        exigir(horario(s[campo]) == horario(grupo[campo]), "Horário divergente")
    exigir(int(s.get("daily_budget") or 0) == int(grupo.get("daily_budget", 0)), "Conjunto divergente em daily_budget")
    for campo in ("optimization_goal", "billing_event", "destination_type", "promoted_object"):
        exigir(s.get(campo) == grupo.get(campo), f"Conjunto divergente em {campo}")
    return c, s


def validar_objetos(api, p, ids, ativos=()):
    cid, sid, aid = map(identificador, ids)
    conferir_piloto(api, p, cid, sid, ativos)
    exigir([x["id"] for x in api.anuncios(cid, campos="id")] == [aid], "Piloto contém outros objetos")
    return conferir_anuncio(api, p, sid, aid, EXPERTS[p["lancamento"].split("-")[0]], ativos)


def conferir_anuncio(api, p, sid, aid, expert, ativos=()):
    a = api.get(identificador(aid), fields=ANUNCIO + ",ad_review_feedback")
    return validar_anuncio_lido(a, p, sid, aid, expert, ativos)


def validar_anuncio_lido(a, p, sid, aid, expert, ativos=()):
    exigir(not a.get("ad_review_feedback"), "Há retorno de revisão da Meta. Confira antes de prosseguir")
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


def mostrar_identidade(expert, campanha):
    e = P.META_EXPERTS[expert]
    print(campanha["objective"], "conta", e["conta"], "página", e["page_id"],
          "Instagram", e["instagram_user_id"], "pixel", e["pixel_id"])


def executar(api, p, ids=None, confirmar=None, retomar=None):
    exigir(not (ids and retomar), "Separe retomada e ativação")
    expert, camp, grupo = montar(p)
    def criativo():
        cr = api.get(identificador(p["creative_id"]), fields=CRIATIVO)
        validar_criativo(p, cr, expert, api=api)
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
        exigir(status in LIVRE or (status in EM_REVISAO and not p.get("aguardar_todos")),
               "Confira a revisão antes de ativar")
        if status in EM_REVISAO:
            print("Entrega depende da Meta", ids[-1], status)
        exigir(p.get("revisao_piloto", "").strip(), "Falta aceite do piloto")
        exigir(horario(p["fim"]) > datetime.now(BR), "Piloto encerrado")
    else:
        exigir(horario(p["inicio"]) > datetime.now(BR), "Agende o piloto antes do início")
        exigir(not any(x["name"] == camp["name"] for x in api.campanhas(p["conta"], p["lancamento"])),
               "Nome já existente. Reconcilie os IDs antes de criar")
    chave = assinatura([p, ids, camp, grupo, cr, retomar, base if retomar else None])
    mostrar_identidade(expert, camp)
    print("Orçamento", p.get("modo", "CBO"))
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
            exigir(not (status in EM_REVISAO and p.get("aguardar_todos")), "Revisão pendente")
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
               and int(criada.get("daily_budget") or 0) == int(camp.get("daily_budget", 0))
               and "act_"+criada["account_id"] == conta, "Campanha piloto divergente")
        sid = identificador(api._enviar(conta+"/adsets", campaign_id=cid, **grupo)["id"])
        print("Conjunto", sid)
        criado = api.get(sid, fields=CONJUNTO)
        exigir(criado["campaign_id"] == cid and criado["status"] == "PAUSED"
               and int(criado.get("daily_budget") or 0) == int(grupo.get("daily_budget", 0))
               and horario(criado["start_time"]) == horario(p["inicio"]), "Conjunto piloto divergente")
        conferir_alvo(criado["targeting"], grupo["targeting"])
        exigir(criativo() == cr, "Criativo mudou")
        aid = api._criar_anuncio_pausado(conta, sid, p["anuncio"], p["creative_id"], expert)
        print("Anúncio", aid)
        validar_objetos(api, p, [cid, sid, aid])
        print("Piloto conferido. Aguarde revisão humana antes de replicar ou ativar.")


def novo_conjunto(api, p, cid, confirmar=None):
    """Acrescenta um conjunto pausado a uma campanha de pré-qualificação, inclusive CBO ativa. Prévia por padrão."""
    expert, camp, grupo = montar(p)
    exigir(p.get("formato") in FORMATOS, "Informe o formato do conjunto")
    cid = identificador(cid)
    c = api.get(cid, fields=CAMPOS + ",lifetime_budget")
    ativa = c["status"] == "ACTIVE" and "daily_budget" in camp
    exigir(c["id"] == cid and "act_"+c["account_id"] == p["conta"] and c["name"] == camp["name"]
           and not int(c.get("lifetime_budget") or 0)
           and (ativa or c["status"] == "PAUSED") and c["objective"] == camp["objective"] and int(c.get("daily_budget") or 0) == int(camp.get("daily_budget", 0)),
           "Campanha, status ou modo de verba divergente")
    atuais = api.adsets(cid, campos="id,name,status")
    exigir(atuais and all(x["status"] == "PAUSED" or (ativa and x["status"] == "ACTIVE")
                          for x in atuais), "Status de conjunto inesperado")
    exigir(all(x["name"].strip().casefold() != grupo["name"].strip().casefold() for x in atuais), "Conjunto já existe")
    exigir(horario(p["inicio"]) > datetime.now(BR) and horario(p["fim"]) > datetime.now(BR), "Agende o conjunto antes do início")
    chave = assinatura(["conjunto", cid, c["status"], p, camp, grupo, sorted((x["id"], x["status"]) for x in atuais)])
    print("Modo", p.get("modo", "CBO"), "acréscimo diário", 0 if "daily_budget" in camp else p["diaria"])
    print("Acrescentar conjunto pausado", p["conta"], camp["name"], cid, grupo["name"], p["diaria"], p["inicio"], p["fim"])
    print("Públicos", p["incluir"], "Exclusões", p["excluir"], "Orçamento", p["orcamento_ref"], "Conjuntos atuais", [x["id"] for x in atuais])
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação explícita use --confirmar", chave)
        return
    exigir(confirmar == chave, "Prévia alterada")
    sid = identificador(api._enviar(p["conta"]+"/adsets", campaign_id=cid, **grupo)["id"])
    print("Conjunto", sid)
    criado = api.get(sid, fields=CONJUNTO)
    exigir(criado["campaign_id"] == cid and criado["status"] == "PAUSED" and criado["name"] == grupo["name"]
           and "act_"+criado["account_id"] == p["conta"] and int(criado.get("daily_budget") or 0) == int(grupo.get("daily_budget", 0))
           and horario(criado["start_time"]) == horario(p["inicio"]) and horario(criado["end_time"]) == horario(p["fim"]),
           "Conjunto criado divergente")
    for campo in ("optimization_goal", "billing_event", "destination_type", "promoted_object"):
        exigir(criado.get(campo) == grupo.get(campo), f"Conjunto divergente em {campo}")
    conferir_alvo(criado["targeting"], grupo["targeting"])
    print("Conjunto conferido. Nenhuma ativação.")
    return sid


LIVRE = {"PAUSED", "CAMPAIGN_PAUSED", "ADSET_PAUSED", "PREAPPROVED"}
EM_REVISAO = {"PENDING_REVIEW", "IN_PROCESS"}
CAMPOS_REVISAO = ANUNCIO.replace("creative{id}", "creative{id,object_story_spec,url_tags,asset_feed_spec}") + ",ad_review_feedback"


def evidencia(a, expert):
    """Estado informado pela Meta e verificações técnicas, sem inferir aceite humano."""
    cr = a.get("creative") or {}
    spec = cr.get("object_story_spec") or {}
    link = spec.get("link_data") or {}
    cta = link.get("call_to_action") or {}
    url = link.get("link", "")
    destino = urlsplit(url)
    erros = []
    if spec.get("page_id") != P.META_EXPERTS[expert]["page_id"]:
        erros.append("página")
    if cr.get("asset_feed_spec") or not link.get("image_hash") or link.get("child_attachments"):
        erros.append("formato")
    if not cta.get("type") or (cta.get("value") or {}).get("link") != url:
        erros.append("CTA")
    if destino.scheme != "https" or not destino.hostname or destino.username or destino.password or "utm_" in destino.query.lower():
        erros.append("LP")
    if cr.get("url_tags") != P.UTM_META:
        erros.append("UTM")
    if not any(P.META_EXPERTS[expert]["pixel_id"] in sp.get("fb_pixel", [])
               and "offsite_conversion" in sp.get("action.type", []) for sp in a.get("tracking_specs", [])):
        erros.append("pixel")
    status = a["effective_status"]
    if a.get("ad_review_feedback") or status not in LIVRE | EM_REVISAO | {"ACTIVE"}:
        erros.append("revisão Meta")
    return erros, status in EM_REVISAO


def ler_lote(api, p, ativos=(), *, monitor=False):
    codigo = p["lancamento"]
    expert = EXPERTS[codigo.split("-")[0]]
    exigir(p["conta"] == P.META_EXPERTS[expert]["conta"], "Conta fora do padrão deste lote")
    exigir(isinstance(p["campanhas"], list) and p["campanhas"], "Lista de campanhas vazia")
    ordem, pendentes, total = [], [], 0
    vistos = set()
    for item in p["campanhas"]:
        cid = identificador(item["campanha_id"])
        exigir(cid not in vistos, "Campanha repetida")
        vistos.add(cid)
        c = api.get(cid, fields=CAMPOS + ",lifetime_budget")
        exigir(c["id"] == cid and "act_"+c["account_id"] == p["conta"] and c["name"] == item["campanha"]
               and f"[{codigo}]" in c["name"] and "[tráfego]" in c["name"].lower() and c["objective"] == "OUTCOME_TRAFFIC"
               and not int(c.get("lifetime_budget") or 0), "Campanha divergente ou fora do tráfego de imagem")
        modo = item.get("modo", "CBO")
        exigir(modo in ("CBO", "ABO"), "Modo inválido")
        cbo = modo == "CBO"
        preservar = item.get("campanha_ativa", False)
        exigir(type(preservar) is bool and (not preservar or (cbo and c["status"] == "ACTIVE")),
               "Ampliação exige CBO ativa")
        verba = int(c.get("daily_budget") or 0)
        if cbo:
            exigir(verba == centavos(item["diaria"]), "Verba CBO diverge do plano")
            if not preservar or monitor:
                total += verba
        else:
            exigir(not verba and "diaria" not in item, "ABO com verba na campanha")
        if not monitor:
            exigir(c["status"] == ("ACTIVE" if preservar or cid in ativos else "PAUSED"), "Status inesperado da campanha")
        grupos = api.adsets(cid, campos=CONJUNTO + ",lifetime_budget")
        if preservar:
            alvos = {identificador(x["conjunto_id"]) for x in item["conjuntos"]}
            grupos = [g for g in grupos if g["id"] in alvos]
        exigir(grupos and sorted(g["id"] for g in grupos) == sorted(identificador(x["conjunto_id"]) for x in item["conjuntos"]),
               "Conjuntos da campanha divergem do plano")
        lista = []
        for esperado in item["conjuntos"]:
            g = next(x for x in grupos if x["id"] == esperado["conjunto_id"])
            exigir(g["id"] not in vistos, "Conjunto repetido")
            vistos.add(g["id"])
            exigir(g["name"] == esperado["conjunto"] and "act_"+g["account_id"] == p["conta"]
                   and g["campaign_id"] == cid and g["optimization_goal"] == "LANDING_PAGE_VIEWS"
                   and g["destination_type"] == "WEBSITE" and not int(g.get("lifetime_budget") or 0), "Conjunto divergente")
            if not monitor:
                exigir(g["status"] == ("ACTIVE" if g["id"] in ativos else "PAUSED"), "Status inesperado do conjunto")
                exigir(horario(g["end_time"]) > datetime.now(BR), "Conjunto encerrado")
            diaria = int(g.get("daily_budget") or 0)
            if cbo:
                exigir(not diaria and "diaria" not in esperado, "CBO com verba duplicada no conjunto")
            else:
                exigir(diaria == centavos(esperado["diaria"]), "Verba do conjunto diverge do plano")
                total += diaria
            anuncios = sorted(api.anuncios(g["id"], campos=CAMPOS_REVISAO), key=lambda x: x["id"])
            adiados = {identificador(x) for x in esperado.get("adiar", [])}
            exigir(adiados <= {a["id"] for a in anuncios}, "Anúncio adiado não pertence ao conjunto")
            exigir(all(a["status"] == "PAUSED" for a in anuncios if a["id"] in adiados), "Anúncio adiado precisa seguir pausado")
            anuncios = [a for a in anuncios if a["id"] not in adiados]
            exigir(anuncios and len(anuncios) == esperado["anuncios"], "Quantidade de anúncios diverge do plano")
            exigir(len({a["name"] for a in anuncios}) == len(anuncios), "Nome de anúncio repetido")
            for a in anuncios:
                exigir(identificador(a["id"]) not in vistos, "Anúncio repetido")
                vistos.add(a["id"])
                exigir(a["adset_id"] == g["id"] and "act_"+a["account_id"] == p["conta"], "Anúncio fora do conjunto")
                erros, aguarda = evidencia(a, expert)
                if not monitor:
                    exigir(a["status"] == ("ACTIVE" if a["id"] in ativos else "PAUSED"), "Status inesperado do anúncio")
                    exigir(not erros, f'{a["name"]} ({a["id"]}): ' + ", ".join(erros))
                if aguarda or erros:
                    pendentes.append(a["id"])
            lista.append((g, anuncios))
        ordem.append((c, lista))
    return ordem, pendentes, total


def monitorar(api, p, *, apenas_pendencias=False):
    ordem, pendentes, total = ler_lote(api, p, monitor=True)
    expert = EXPERTS[p["lancamento"].split("-")[0]]
    for c, lista in ordem:
        if apenas_pendencias and not any(a["id"] in pendentes for _, ads in lista for a in ads):
            continue
        print(c["id"], c["name"], c["status"], "CBO" if int(c.get("daily_budget") or 0) else "ABO")
        for g, anuncios in lista:
            if apenas_pendencias and not any(a["id"] in pendentes for a in anuncios):
                continue
            print(g["id"], g["name"], g["status"], len(anuncios), "anúncios")
            for a in anuncios:
                erros, aguarda = evidencia(a, expert)
                if erros or aguarda:
                    print(a["id"], a["name"], a["effective_status"], ", ".join(erros))
    print("Pendências", len(pendentes), "Diária configurada", f"{total/100:.2f}", "Sem autorização de ativação")
    return pendentes


def retrato(ordem):
    # O status configurado é conferido separadamente em cada estágio.
    def fixo(obj):
        return {k: v for k, v in obj.items() if k not in ("status", "effective_status")}
    return [(fixo(c), [(fixo(g), [fixo(a) for a in ads]) for g, ads in lista]) for c, lista in ordem]


def impacto(p, total):
    base = 0 if p["ativo_atual"] == 0 else centavos(p["ativo_atual"])
    previsto = centavos(p["plano_diario"])
    return base + total, base + total - previsto


def ativar_lote(api, p, confirmar=None):
    ordem, pendentes, total = ler_lote(api, p)
    preservadas = {i["campanha_id"] for i in p["campanhas"] if i.get("campanha_ativa")}
    ja_ativo = sum(int(c["daily_budget"]) for c, _ in ordem if c["id"] in preservadas)
    if preservadas:
        exigir(centavos(p["ativo_atual"]) >= ja_ativo, "Inclua as CBOs ativas na base atual")
        print("Manter CBO ativa sem alterar diária", sorted(preservadas))
    aprovado = p["total_aprovado"]
    exigir(total == (0 if type(aprovado) in (int, float) and aprovado == 0 else centavos(aprovado)),
           "Total do lote divergente")
    quantidade = 0
    for c, lista in ordem:
        print(c["id"], c["name"], "CBO" if int(c.get("daily_budget") or 0) else "ABO")
        for g, anuncios in lista:
            quantidade += len(anuncios)
            print(g["id"], g["name"], "solicitar ACTIVE", len(anuncios))
            for a in anuncios:
                if a["id"] in pendentes:
                    print("Entrega depende da Meta", a["id"], a["name"], a["effective_status"])
    print("Solicitar ACTIVE para", quantidade, "anúncios. Em revisão ou processamento", len(pendentes))
    exigir(not (pendentes and p.get("aguardar_todos") is True), "Revisão pendente. Plano exige aguardar todos")
    projecao, desvio = impacto(p, total)
    base = retrato(ordem)
    decisoes = {"autorizar_ativacao", "autorizacao", "revisao_humana", "rotulos_conferidos", "excedente_aprovado"}
    escopo = {k: v for k, v in p.items() if k not in decisoes}
    chave = assinatura(["ativar-lote-v4", escopo, base, total])
    print("Acréscimo", f"{total/100:.2f}", "Projeção", f"{projecao/100:.2f}", "Desvio", f"{desvio/100:+.2f}")
    if desvio > 0:
        print("Excedente exige aprovação específica da verba.")
    if confirmar is None:
        print("Prévia sem escrita. Após autorização específica use --confirmar", chave)
        return
    exigir(confirmar == chave, "Prévia alterada")
    exigir(p.get("autorizar_ativacao") is True and p.get("autorizacao", "").strip(),
           "Informe o aceite específico da ativação. Para leitura use --monitorar")
    exigir(p.get("revisao_humana", "").strip() and p.get("rotulos_conferidos") is True,
           "Confira revisão humana, Página e rótulos antes de ativar")
    exigir(desvio <= 0 or p.get("excedente_aprovado", "").strip(), "Desvio positivo exige decisão sobre a verba")
    ativos = []

    def conferir():
        atual, revisao, soma = ler_lote(api, p, ativos)
        exigir(not (revisao and p.get("aguardar_todos") is True), "Revisão pendente durante a ativação")
        exigir(retrato(atual) == base and soma == total, "Base alterada durante a ativação")
        return revisao

    def ligar(obj):
        api._enviar(obj["id"], status="ACTIVE")
        ativos.append(obj["id"])
        print("Ativação solicitada", obj["id"], flush=True)

    conferir()
    for c, lista in ordem:
        for g, anuncios in lista:
            for a in anuncios:
                ligar(a)
            if c["id"] in preservadas:
                conferir()
            ligar(g)
    for c, _ in ordem:
        if c["id"] not in preservadas:
            conferir()
            ligar(c)
    restantes = conferir()
    print("ACTIVE conferido em", quantidade, "anúncios. Entrega depende da Meta. Em revisão ou processamento", restantes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plano", type=Path)
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--retomar", nargs=2, metavar=("CAMPANHA", "CONJUNTO"))
    modo.add_argument("--ativar", nargs=3, metavar=("CAMPANHA","CONJUNTO","ANUNCIO"))
    modo.add_argument("--conjunto", metavar="CAMPANHA")
    modo.add_argument("--monitorar", action="store_true")
    modo.add_argument("--ativar-lote", action="store_true")
    parser.add_argument("--confirmar")
    args = parser.parse_args()
    try:
        plano = json.loads(args.plano.read_text(encoding="utf-8-sig"))
        if plano.get("formato") in ("captacao_sem_anuncios", "remarketing_trafego", "live_instagram"):
            from scripts.ads import estrutura
            exigir(not any((args.ativar, args.ativar_lote, args.monitorar, args.conjunto, args.retomar)),
                   "Para retomar use scripts.ads.estrutura PLANO.json --retomar ID")
            estrutura.executar(Meta(), plano, confirmar=args.confirmar)
        elif args.monitorar:
            exigir(args.confirmar is None, "Monitoramento não aceita escrita")
            return 2 if monitorar(Meta(), plano, apenas_pendencias=True) else 0
        elif args.ativar_lote:
            ativar_lote(Meta(), plano, args.confirmar)
        elif args.conjunto:
            novo_conjunto(Meta(), plano, args.conjunto, args.confirmar)
        else:
            executar(Meta(), plano, args.ativar, args.confirmar, args.retomar)
    except Exception as e:
        print("Interrompido. Confira os IDs antes de retomar.", str(e) if type(e) is ValueError else type(e).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
