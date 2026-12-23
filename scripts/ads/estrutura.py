"""Estrutura Meta pausada de pré-qualificação ou captação sem anúncios."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
from xml.etree import ElementTree

from scripts.ads import publicacao as pub
from scripts.ads.publicacao import exigir, identificador, horario, assinatura, centavos, P

CAMPOS = pub.CAMPOS + ",lifetime_budget"
GRUPO = pub.CONJUNTO + ",lifetime_budget,attribution_spec"


def indexar(itens):
    saida = {}
    for item in itens:
        nome = item["name"]
        exigir(nome and nome.strip().casefold() not in saida, f"Nome duplicado: {nome}")
        saida[nome.strip().casefold()] = item
    return saida


def estavel(obj):
    """Remove a miniatura temporária assinada (image_url) que a Meta devolve a cada leitura do vídeo."""
    if isinstance(obj, dict):
        return {k: estavel(v) for k, v in obj.items() if k != "image_url" or not str(v).startswith("https://www.facebook.com/ads/image/")}
    if isinstance(obj, list):
        return [estavel(v) for v in obj]
    return obj


def codigos(texto):
    return set(re.findall(r"\bAD\d+\b", texto.upper()))


def mapa(arquivo):
    if not arquivo:
        return set()
    exigir(Path(arquivo).suffix.lower() in {".opml", ".md", ".txt"}, "Exporte o ramo do mapa em OPML ou texto")
    texto = Path(arquivo).read_text(encoding="utf-8-sig")
    if Path(arquivo).suffix.lower() == ".opml":
        raiz = ElementTree.fromstring(texto)
        texto = "\n".join(no.get("text", "") for no in raiz.iter("outline"))
    exigir(not re.search(r"(?i)AD\d+\s*[-–—]\s*(?:AD)?\d+\b", texto), "Expanda os intervalos do mapa")
    resultado = codigos(texto)
    exigir(resultado, "Mapa sem códigos AD explícitos")
    return resultado


def conferir_campanha(real, camp, conta, cid):
    exigir(real["id"] == cid and "act_"+real["account_id"] == conta
           and all(real[k] == camp[k] for k in ("name", "status", "objective"))
           and int(real.get("daily_budget") or 0) == int(camp.get("daily_budget", 0))
           and not int(real.get("lifetime_budget") or 0), "Campanha, status ou verba divergente")


def conferir_grupo(real, grupo, conta, cid):
    identificador(real["id"])
    exigir(real["campaign_id"] == cid and "act_"+real["account_id"] == conta
           and int(real.get("lifetime_budget") or 0) == int(grupo.get("lifetime_budget") or 0)
           and int(real.get("daily_budget") or 0) == int(grupo.get("daily_budget", 0)),
           "Vínculo ou verba do conjunto divergente")
    for campo in ("name", "status", "billing_event", "destination_type", "optimization_goal"):
        exigir(real.get(campo) == grupo.get(campo), f"Conjunto divergente em {campo}")
    # a Meta acrescenta smart_pse_enabled=False ao promoted_object; só esse padrão é aceito
    exigir({k: v for k, v in (real.get("promoted_object") or {}).items() if not (k == "smart_pse_enabled" and v is False)}
           == (grupo.get("promoted_object") or {}) , "Conjunto divergente em promoted_object")
    for campo in ("start_time", "end_time"):
        exigir(horario(real[campo]) == horario(grupo[campo]), "Janela divergente")
    if "attribution_spec" in grupo:
        exigir(real.get("attribution_spec") == grupo["attribution_spec"], "Atribuição divergente")
    pub.conferir_alvo(real["targeting"], grupo["targeting"])


def origem(api, p, parcial=False):
    if not p.get("origem"):
        return None
    cid = identificador(p["origem"])
    c = api.get(cid, fields=CAMPOS)
    exigir(c["id"] == cid and "act_"+c["account_id"] == p["conta"]
           and c["name"] == p["nome_origem"] and c["objective"] == p["objetivo_origem"]
           and not int(c.get("lifetime_budget") or 0), "Origem divergente")
    cbo = int(c.get("daily_budget") or 0) > 0
    exigir(parcial or cbo == (p["modo"] == "CBO"), "Modo de verba diferente da origem")
    reais = api.adsets(cid, campos=GRUPO)
    por_id = {g["id"]: g for g in reais}
    ids = [identificador(g["origem_id"]) for g in p["conjuntos"]]
    exigir(len(set(ids)) == len(ids) and (set(ids) <= set(por_id) if parcial else set(ids) == set(por_id)), "Confira todos os conjuntos da origem")
    for item in p["conjuntos"]:
        g = por_id[item["origem_id"]]
        exigir(g["campaign_id"] == cid and "act_"+g["account_id"] == p["conta"]
               and g["name"] == item["conjunto"] and not int(g.get("lifetime_budget") or 0)
               and (int(g.get("daily_budget") or 0) > 0) != cbo, "Conjunto de origem divergente")
        if not cbo and not parcial:
            exigir(int(g["daily_budget"]) == centavos(item["diaria"]), "Diária diferente da origem")
        inc = sorted(a["id"] for a in g["targeting"]["custom_audiences"])
        exigir(inc == sorted(item["incluir"]), "Público diferente da origem")
    if cbo and not parcial:
        exigir(int(c["daily_budget"]) == centavos(p["total_diario"]), "CBO diferente da origem")
    return c, por_id


def montar(api, p):
    p = {"modo": "CBO", **p}
    if p.get("formato") in ("remarketing_trafego", "live_instagram"):
        from scripts.ads import remarketing
        resultado = remarketing.montar(api, p)
        indexar(resultado[2].values())
        return resultado
    if p.get("formato") == "captacao_sem_anuncios":
        from scripts.ads import captacao
        resultado = captacao.montar(api, p)
        indexar(resultado[2].values())
        return resultado
    exigir(p["modo"] in ("CBO", "ABO") and p["conjuntos"], "Informe modo e conjuntos")
    exigir(p.get("revisao_piloto", "").strip(), "Revise o piloto antes de replicar")
    exigir(not ({"status", "ativar", "daily_budget", "lifetime_budget"} & p.keys()), "Somente criação pausada")
    exigir(not ({"creative_id", "url", "diaria", "diaria_plano", "anuncio", "post_testado",
                 "cta_validado", "usa_comentarios", "revisao_criativo", "reprovacao_resolvida"} & p.keys()),
           "Informe verba por nível e revisão por peça")
    cbo = p["modo"] == "CBO"
    total = centavos(p["total_diario"])
    exigir(total == centavos(p["total_plano"]), "Total diferente do plano")
    if cbo:
        exigir(total >= centavos(P.META_CBO_MINIMO), "CBO abaixo do mínimo")
    else:
        exigir(sum(centavos(g["diaria"]) for g in p["conjuntos"]) == total, "Soma ABO diferente do total")
    grupos, pecas, planos = {}, {}, {}
    for g in p["conjuntos"]:
        exigir(isinstance(g.get("anuncios"), list) and {"publico_ref", "incluir", "excluir", "conjunto"} <= g.keys(),
               "Informe anúncios, público e exclusões por conjunto")
        exigir(not set(g) - {"conjunto", "incluir", "excluir", "publico_ref", "diaria", "diaria_plano",
                            "anuncios", "origem_id"}, "Campo inesperado no conjunto")
        exigir(not cbo or not ({"diaria", "diaria_plano"} & g.keys()), "CBO não admite diária no conjunto")
        nome = g["conjunto"]
        exigir(g["anuncios"] and nome not in grupos, "Conjunto vazio ou repetido")
        planos[nome] = {}
        for ref in g["anuncios"]:
            a = p["biblioteca"][ref]
            exigir(not set(a) - {"anuncio", "creative_id", "url", "usa_comentarios", "post_testado",
                                 "video_posicionamentos", "imagem_posicionamentos", "teste_entrega", "historico_revisao", "fonte_revisao", "evidencia_correcao", "revisao_criativo", "reprovacao_resolvida", "cta_validado"},
                   "Campo inesperado na peça")
            exigir(all(k in a for k in ("historico_revisao", "fonte_revisao", "revisao_criativo")),
                   "Informe revisão e histórico individualmente")
            item = {**p, **g, **a}
            if cbo:
                item["diaria"] = item["diaria_plano"] = p["total_diario"]
            expert, camp, grupo = pub.montar(item)
            crid = identificador(a["creative_id"])
            if crid not in pecas:
                pecas[crid] = api.get(crid, fields=pub.CRIATIVO)
            pub.validar_criativo(item, pecas[crid], expert, api=api)
            exigir(a["anuncio"] not in planos[nome] and all(x["creative_id"] != crid for x in planos[nome].values()),
                   "Anúncio ou criativo duplicado")
            planos[nome][a["anuncio"]] = item
        indexar([{"name": n} for n in planos[nome]])
        grupos[nome] = grupo
    indexar(grupos.values())
    return expert, camp, grupos, planos, pecas


def separar_preservados(reais, grupos):
    indexar([*grupos.values(), *(g for g in reais if g["name"] not in grupos)])
    preservados = {}
    novos = {str(a["id"]) for g in grupos.values() for a in g["targeting"]["custom_audiences"]}
    def interesses(alvo):
        adv = alvo.get("targeting_automation", {}).get("advantage_audience", 0)
        return {(str(i["id"]), adv) for bloco in alvo.get("flexible_spec", [])
                for i in bloco.get("interests", [])}

    planejados = {par for g in grupos.values() for par in interesses(g["targeting"])}
    for g in reais:
        if g["name"] in grupos:
            exigir(g["status"] == "PAUSED", "Informe no plano somente conjuntos novos ou incompletos pausados")
            continue
        exigir(g["status"] in ("ACTIVE", "PAUSED"), "Estado inesperado no conjunto existente")
        usados = {str(a["id"]) for a in g["targeting"].get("custom_audiences", [])}
        exigir(not novos.intersection(usados), "Público já incluído em conjunto existente")
        if planejados:
            exigir(planejados.isdisjoint(interesses(g["targeting"])), "Interesse já incluído em conjunto existente")
        # A prévia deve expirar também se alguém alterar exclusões ou outro filtro.
        alvo = dict(g["targeting"])
        for campo in ("custom_audiences", "excluded_custom_audiences"):
            alvo[campo] = sorted(str(item["id"]) for item in alvo.get(campo, []))
        preservados[g["id"]] = pub.assinatura(dict(g, targeting=alvo))
    return preservados


def do_plano(api, cid, grupos, preservados):
    reais = api.adsets(cid, campos=GRUPO)
    if preservados is None:
        return reais
    exigir(separar_preservados(reais, grupos) == preservados, "Conjuntos preservados mudaram")
    return [g for g in reais if g["name"] in grupos]


def situacao(api, p, camp, grupos, planos, cid, preservados=None):
    if cid is None:
        exigir(not any(c["name"].strip().casefold() == camp["name"].strip().casefold()
                       for c in api.campanhas(p["conta"], p["lancamento"])), "Já existe. Use --retomar com ID")
        return {}, {}
    exigir(cid != p.get("origem"), "Destino igual à origem")
    conferir_campanha(api.get(identificador(cid), fields=CAMPOS), camp, p["conta"], cid)
    reais = do_plano(api, cid, grupos, preservados)
    indexar(reais)
    ids, feitos = {}, {}
    for g in reais:
        nome = g["name"]
        exigir(nome in grupos, "Conjunto fora do plano")
        conferir_grupo(g, grupos[nome], p["conta"], cid)
        ids[nome] = g["id"]
        # Na captação o plano descreve apenas a estrutura. Os anúncios que
        # já estão no conjunto não são itens a criar ou reconciliar.
        if p.get("formato") == "captacao_sem_anuncios":
            feitos[nome] = {}
            continue
        ads = api.anuncios(g["id"], campos="id,name")
        indexar(ads)
        feitos[nome] = {}
        for a in ads:
            exigir(a["name"] in planos[nome], "Anúncio fora do plano")
            item = planos[nome][a["name"]]
            pub.conferir_anuncio(api, item, g["id"], a["id"], pub.EXPERTS[p["lancamento"].split("-")[0]])
            feitos[nome][a["name"]] = a["id"]
    return ids, feitos


def inventario(api, p, arquivo=None):
    """Exporta referências sem transformar dados de origem em aprovações."""
    cid = identificador(p["origem"])
    c = api.get(cid, fields=CAMPOS)
    expert = pub.EXPERTS[p["lancamento"].split("-")[0]]
    exigir(c["id"] == cid and "act_"+c["account_id"] == p["conta"] == P.META_EXPERTS[expert]["conta"]
           and c["name"] == p["nome_origem"] and f'[{p["lancamento"]}]' in c["name"],
           "Confira conta, campanha e lançamento da origem")
    grupos, biblioteca, referencias, revisao = [], {}, {}, []
    segmentacoes = {}
    conjuntos = api.adsets(cid, campos=GRUPO)
    for g in conjuntos:
        exigir(g["campaign_id"] == cid and "act_"+g["account_id"] == p["conta"], "Conjunto fora da origem")
        itens = []
        for ad in api.anuncios(g["id"], campos=pub.ANUNCIO):
            exigir(ad["adset_id"] == g["id"] and "act_"+ad["account_id"] == p["conta"], "Anúncio fora da origem")
            crid = identificador(ad["creative"]["id"])
            if crid not in referencias:
                cr = api.get(crid, fields=pub.CRIATIVO)
                exigir(cr["id"] == crid and "act_"+cr["account_id"] == p["conta"], "Peça de outra conta")
                oss = cr.get("object_story_spec") or {}
                dados = oss.get("link_data") or oss.get("video_data") or {}
                referencias[crid] = dict(texto=dados.get("message"), titulo=dados.get("name") or dados.get("title"),
                                         links=sorted(set(pub.links_do_criativo(cr))), pagina=oss.get("page_id"),
                                         utm_padrao=cr.get("url_tags") == P.UTM_META)
            links = referencias[crid]["links"]
            ref = identificador(ad["id"])
            biblioteca[ref] = dict(anuncio=ad["name"], creative_id=crid, url=links[0] if len(links) == 1 else None,
                                   cta_validado=False, historico_revisao="", fonte_revisao="", revisao_criativo="", usa_comentarios=None)
            itens.append(ref)
            revisao.append(dict(id=ref, status=ad["status"], efetivo=ad["effective_status"]))
        alvo = g["targeting"]
        # Não transforme um interesse sem custom_audiences em público aberto.
        segmentacoes[g["id"]] = {k: v for k, v in alvo.items()
                                 if k not in ("custom_audiences", "excluded_custom_audiences")}
        grupo = dict(conjunto=g["name"], origem_id=g["id"], anuncios=itens, publico_ref="",
                     incluir=[a["id"] for a in alvo.get("custom_audiences", [])],
                     excluir=[a["id"] for a in alvo.get("excluded_custom_audiences", [])])
        if alvo.get("flexible_spec"):
            blocos = alvo["flexible_spec"]
            if len(blocos) == 1 and set(blocos[0]) == {"interests"} and len(blocos[0]["interests"]) == 1:
                grupo["interesse"] = blocos[0]["interests"][0]
            else:
                grupo["flexible_spec"] = blocos
        adv = alvo.get("targeting_automation", {}).get("advantage_audience", 0)
        if adv or "interesse" in grupo:
            grupo["advantage_audience"] = adv
        if int(g.get("daily_budget") or 0):
            grupo["diaria"] = int(g["daily_budget"])/100
        grupos.append(grupo)
    existentes = codigos("\n".join(a["anuncio"] for a in biblioteca.values()))
    esperados = mapa(arquivo)
    orcamentos = [c, *conjuntos]
    modo = "CBO" if int(c.get("daily_budget") or 0) else "ABO"
    if any(int(obj.get("lifetime_budget") or 0) for obj in orcamentos):
        modo = "VITALICIO"
    total = sum(int(obj.get("daily_budget") or 0) for obj in orcamentos)
    return dict(origem=cid, nome_origem=c["name"], objetivo_origem=c["objective"], modo=modo,
                total_diario=total/100,
                conta=p["conta"], lancamento=p["lancamento"], conjuntos=grupos,
                biblioteca=biblioteca, referencias=referencias, estados=revisao, segmentacoes=segmentacoes,
                faltam=sorted(esperados-existentes), fora_do_mapa=sorted(existentes-esperados) if arquivo else [])


def capacidade(p, quantidade):
    if "limite_pagina" not in p:
        print("Capacidade da Página não informada. Conferir antes de ativar.")
        return
    limite, uso = p["limite_pagina"], p["em_uso"]
    exigir(type(limite) is int and type(uso) is int and limite > 0 and uso >= 0
           and p.get("fonte_limite", "").strip(), "Informe capacidade, uso e fonte da Página")
    print("Projeção se ativar todos", uso + quantidade, "de", limite)
    exigir(uso + quantidade <= limite, "Projeção excede o limite informado da Página")


def validar(api, caminho, dados):
    resposta = api._enviar(caminho, execution_options=["validate_only"], **dados)
    exigir(resposta.get("success") is True and "id" not in resposta, "Validação inconclusiva. Reconcilie os IDs")


def executar(api, p, cid=None, confirmar=None, arquivo=None):
    p = {"modo": "CBO", **p}
    expert, camp, grupos, planos, pecas = montar(api, p)
    preservados = None
    vitalicio = p.get("formato") in ("remarketing_trafego", "live_instagram")
    vazio = vitalicio or p.get("formato") == "captacao_sem_anuncios"
    if vazio:
        exigir(not arquivo, "Não use mapa de anúncios com estrutura vazia")
        if vitalicio:
            print("OUTCOME_TRAFFIC, zero anúncios", p["formato"], len(grupos), "conjuntos")
        else:
            print("OUTCOME_LEADS, sem criar ou alterar anúncios, pixel", P.META_EXPERTS[expert]["pixel_id"],
                  "LEAD no site", p["posicionamento"], len(grupos), "conjuntos")
    if cid and p["modo"] == "CBO":
        atual = api.get(identificador(cid), fields=CAMPOS)
        if atual["status"] == "ACTIVE" or (
                atual["status"] == "PAUSED" and p.get("formato") == "captacao_sem_anuncios"):
            camp = dict(camp, status=atual["status"])
            conferir_campanha(atual, camp, p["conta"], cid)
            preservados = separar_preservados(api.adsets(cid, campos=GRUPO), grupos)
            print("CBO", atual["status"], "preservada. Acréscimo diário zero. Conjuntos fora do plano", sorted(preservados))
    fonte = origem(api, p, parcial=preservados is not None)
    ids, feitos = situacao(api, p, camp, grupos, planos, cid, preservados)
    previstos = codigos("\n".join(n for ads in planos.values() for n in ads))
    referencia = mapa(arquivo)
    if not vazio:
        capacidade(p, sum(map(len, planos.values())))
    exigir(horario(p["fim"]) > datetime.now(pub.BR), "Janela encerrada")
    if len(ids) < len(grupos):
        exigir(horario(p["inicio"]) > datetime.now(pub.BR), "Agende o início dos novos conjuntos")
    if fonte:
        print("Origem", p["origem"], p["nome_origem"], p["objetivo_origem"], "Destino", camp["objective"])
    pub.mostrar_identidade(expert, camp)
    print("Novos itens PAUSED", p["conta"], camp["name"], cid or "nova", p["modo"],
          p["total_vitalicio"] if vitalicio else p["total_diario"], "total" if vitalicio else "por dia",
          p["inicio"], p["fim"], p["orcamento_ref"])
    for ref in sorted({r for g in p["conjuntos"] for r in g.get("anuncios", [])}):
        a = p["biblioteca"][ref]
        print(ref, a["anuncio"], a["creative_id"], a.get("url") or a["post_testado"])
    for nome, ads in planos.items():
        faltam = [n for n in ads if n not in feitos.get(nome, {})]
        alvo = grupos[nome]["targeting"]
        if "flexible_spec" in alvo:
            print("Interesse", alvo["flexible_spec"], "Advantage+", alvo["targeting_automation"]["advantage_audience"],
                  "Idade", alvo["age_min"], alvo["age_max"], "Faixa sugerida", alvo.get("age_range"))
        print("Público", [a["id"] for a in alvo["custom_audiences"]],
              "Exclusões", [a["id"] for a in alvo["excluded_custom_audiences"]])
        if vazio:
            print(nome, ids.get(nome, "novo"), "centavos", grupos[nome].get("lifetime_budget" if vitalicio else "daily_budget", "CBO"), "sem criar anúncios")
            continue
        print(nome, ids.get(nome, "novo"), "centavos", grupos[nome].get("daily_budget", "CBO"),
              "pendentes", len(faltam), "de", len(ads), " ".join(sorted(codigos("\n".join(faltam)))))
    if referencia:
        print("Só no mapa", sorted(referencia-previstos), "Só no plano", sorted(previstos-referencia))
        exigir(referencia == previstos, "Reconcilie o mapa antes da execução")
    if set(ids) == set(grupos) and all(len(feitos.get(n, {})) == len(ads) for n, ads in planos.items()):
        print("Completo. Nenhuma escrita.")
        return
    chave = assinatura(["estrutura-v2", preservados, p, fonte, camp, grupos, estavel(pecas), cid, ids, feitos, sorted(referencia)])
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação use --confirmar", chave)
        return
    exigir(chave == confirmar, "Prévia alterada")
    conta = p["conta"]
    exigir(origem(api, p, parcial=preservados is not None) == fonte and situacao(api, p, camp, grupos, planos, cid, preservados) == (ids, feitos),
           "Base alterada")
    if not cid:
        if vazio:
            validar(api, conta+"/campaigns", camp)
        cid = identificador(api._enviar(conta+"/campaigns", **camp)["id"])
        print("Campanha", cid, flush=True)
    for nome, grupo in grupos.items():
        conferir_campanha(api.get(cid, fields=CAMPOS), camp, conta, cid)
        atuais = do_plano(api, cid, grupos, preservados)
        exigir(len(atuais) == len(ids) and {x["name"]: x["id"] for x in atuais} == ids, "Conjuntos mudaram")
        for existente in atuais:
            conferir_grupo(existente, grupos[existente["name"]], conta, cid)
        if nome not in ids:
            exigir(horario(p["inicio"]) > datetime.now(pub.BR), "Início vencido durante a operação")
            if vazio:
                validar(api, conta+"/adsets", dict(grupo, campaign_id=cid))
            sid = identificador(api._enviar(conta+"/adsets", campaign_id=cid, **grupo)["id"])
            print("Conjunto", sid, nome, flush=True)
            ids[nome], feitos[nome] = sid, {}
        sid = ids[nome]
        if vazio:
            conferir_grupo(api.get(sid, fields=GRUPO), grupo, conta, cid)
        for anuncio, item in planos[nome].items():
            if anuncio in feitos[nome]:
                continue
            crid = item["creative_id"]
            exigir(estavel(api.get(crid, fields=pub.CRIATIVO)) == estavel(pecas[crid]), "Criativo mudou")
            conferir_campanha(api.get(cid, fields=CAMPOS), camp, conta, cid)
            conferir_grupo(api.get(sid, fields=GRUPO), grupo, conta, cid)
            atuais = api.anuncios(sid, campos="id,name")
            exigir(len(atuais) == len(feitos[nome]) and {x["name"]: x["id"] for x in atuais} == feitos[nome],
                   "Anúncios mudaram")
            aid = api._criar_anuncio_pausado(conta, sid, anuncio, crid, expert)
            print("Anúncio", aid, anuncio, flush=True)
            pub.conferir_anuncio(api, item, sid, aid, expert)
            feitos[nome][anuncio] = aid
    exigir(situacao(api, p, camp, grupos, planos, cid, preservados) == (ids, feitos), "Reconcilie IDs")
    if vazio:
        print("Conferido", cid, len(ids), "conjuntos do plano. Nenhum anúncio alterado.")
        return cid, ids
    print("Conferido", cid, len(ids), "conjuntos", sum(map(len, feitos.values())), "anúncios pausados")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plano", type=Path)
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--retomar")
    modo.add_argument("--inventario", type=Path, metavar="SAIDA_JSON")
    parser.add_argument("--mapa", type=Path)
    parser.add_argument("--confirmar")
    args = parser.parse_args()
    try:
        p = json.loads(args.plano.read_text(encoding="utf-8-sig"))
        if args.inventario:
            exigir(args.confirmar is None, "Inventário é somente leitura na Meta")
            dados = inventario(pub.Meta(), p, args.mapa)
            with args.inventario.open("x", encoding="utf8") as saida:
                json.dump(dados, saida, ensure_ascii=False, indent=2)
            print(len(dados["conjuntos"]), "conjuntos", len(dados["biblioteca"]), "anúncios")
            if args.mapa:
                print("Faltam", dados["faltam"], "Fora do mapa", dados["fora_do_mapa"])
        else:
            executar(pub.Meta(), p, args.retomar, args.confirmar, args.mapa)
    except Exception as exc:
        print("Interrompido. Confira os IDs.", str(exc) if type(exc) is ValueError else type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
