"""Simulação de cobertura de captação. Somente leitura, sem envio ou confirmação."""
import argparse
from collections import Counter, defaultdict
import json
import re
from pathlib import Path

from scripts.ads import estrutura, padroes as P
from scripts.ads.google import Google, GoogleErro
from scripts.ads.meta import Meta
from scripts.ads.publicacao import EXPERTS, exigir
from scripts.ads.publicos import conferir_adset_meta, publicos_meta


def codigo(nome):
    m = re.match(r"^(AD[0-9]+)\b", nome.strip(), re.I)
    return m[1].upper() if m else None


def mapa_por_tipo(texto, canal):
    """Lê só as linhas da tabela de criativos do canal na prévia do Brain."""
    prefixo = {"meta": "meta", "google": "yt"}[canal]
    mapa = {}
    for linha in texto.splitlines():
        colunas = linha.strip().strip("|").split("|")
        if len(colunas) < 2:
            continue
        nome = colunas[0].strip().casefold().split()
        if len(nome) < 2 or nome[0] != prefixo:
            continue
        tipo = nome[1]
        if tipo not in {"principal", "potencial", "carrossel", "reels", "shorts", "imagem"}:
            continue
        exigir(tipo not in mapa, "Tipo repetido no mapa")
        exigir(not re.search(r"AD\d+\s*[-–—]\s*(?:AD)?\d+\b", colunas[1], re.I), "Expanda os intervalos do mapa")
        mapa[tipo] = estrutura.codigos(colunas[1])
        exigir(mapa[tipo], "Linha sem AD no mapa")
    exigir(mapa, "Sem tabela de anúncios do canal no mapa")
    return mapa


def comparar_mapa(resumo, mapa):
    tipos = [k for k in mapa if f"[{k}]" in resumo["nome"].casefold()]
    if len(tipos) != 1:
        resumo["alertas"].append("Sem tipo único no mapa")
        return
    previstos = mapa[tipos[0]]
    atuais = set(resumo.get("codigos_00", []))
    resumo["faltam_00"] = sorted(previstos - atuais)
    resumo["fora_do_mapa_00"] = sorted(atuais - previstos)
    if atuais != previstos:
        resumo["alertas"].append("Conferir conjunto 00 com o mapa")


def diferenca(origem, existentes):
    """Um código com outra peça requer conciliação. Compare também nome e ID."""
    resultado = {"faltam": [], "presentes": [], "conflitos": []}
    def chave(a):
        return a["creative"]["id"], codigo(a["name"])

    for a in origem:
        cr, ad = chave(a)
        def colide(b):
            outro, cod = chave(b)
            return outro == cr or cod == ad
        pares = [b for b in existentes if colide(b)]
        if not ad or sum(map(colide, origem)) != 1 or len(pares) > 1:
            estado = "conflitos"
        elif not pares:
            estado = "faltam"
        elif chave(pares[0]) == (cr, ad) and pares[0]["name"] == a["name"]:
            estado = "presentes"
        else:
            estado = "conflitos"
        resultado[estado].append(a["id"])
    return resultado


def posicao(alvo):
    fb = sorted(alvo.get("facebook_positions", []))
    ig = sorted(alvo.get("instagram_positions", []))
    if sorted(alvo.get("publisher_platforms", [])) != ["facebook", "instagram"]:
        return "outra"
    for nome, f, i in (("feed", ["feed"], ["stream"]),
                       ("reels", ["facebook_reels", "story"], ["reels", "story"]),
                       ("feed_story", ["feed", "story"], ["stream", "story"]),
                       ("feed_story_reels", ["facebook_reels", "feed", "story"], ["reels", "story", "stream"])):
        if fb == sorted(f) and ig == sorted(i):
            return nome
    return "outra"


def simular(c, grupos, anuncios, publicos, pixel):
    por_grupo = defaultdict(list)
    for a in anuncios:
        por_grupo[a["adset_id"]].append(a)
    pilotos = [g for g in grupos if re.match(r"^00\s*-", g["name"])]
    resumo = dict(id=c["id"], nome=c["name"], conjuntos=len(grupos), alertas=[], destinos={})
    erros = resumo["alertas"]
    if len(pilotos) != 1:
        erros.append("Sem conjunto 00 único")
        return resumo
    piloto = pilotos[0]
    base = por_grupo[piloto["id"]]
    resumo["origem"] = piloto["id"]
    resumo["anuncios_00"] = len(base)
    resumo["codigos_00"] = sorted(filter(None, (codigo(a["name"]) for a in base)))
    if not base:
        erros.append("00 sem anúncios")
    for a in base:
        exigir(a["account_id"] == c["account_id"], "Anúncio de outra conta")
        if a.get("ad_review_feedback") or a.get("effective_status") in {"DISAPPROVED", "WITH_ISSUES"}:
            erros.append(f"Revisão do anúncio {a['id']}")
        if not any(pixel in t.get("fb_pixel", []) and "offsite_conversion" in t.get("action.type", [])
                   for t in a.get("tracking_specs", [])):
            erros.append(f"Pixel do anúncio {a['id']}")
    if not any(g["id"] != piloto["id"] for g in grupos):
        erros.append("Sem conjunto de destino")
    for g in grupos:
        sid = g["id"]
        exigir(g["campaign_id"] == c["id"] and g["account_id"] == c["account_id"], "Vínculo incorreto")
        erros.extend(conferir_adset_meta(g, c["name"], publicos))
        obj = g.get("promoted_object", {})
        if obj.get("pixel_id") != pixel or obj.get("custom_event_type") != "LEAD":
            erros.append(f"Pixel ou evento {sid}")
        if any(g.get(k) != v for k, v in P.ADSET_LEAD.items()):
            erros.append(f"Configuração de conversão {sid}")
        pos = posicao(g["targeting"])
        if pos == "outra" or pos != posicao(piloto["targeting"]):
            erros.append(f"Posições {sid}")
        if sid != piloto["id"]:
            resumo["destinos"][sid] = diferenca(base, por_grupo[sid])
            if resumo["destinos"][sid]["conflitos"]:
                erros.append(f"Reconciliar anúncios {sid}")
    return resumo


def meta(api, conta, lancamento, pixel, historico=False):
    cs = [c for c in api.campanhas(conta, lancamento, campos=estrutura.CAMPOS)
          if lancamento in c["name"] and "capta" in c["name"].casefold() and c["objective"] == "OUTCOME_LEADS"]
    if not cs:
        return []
    filtro = [dict(field="campaign.id", operator="IN", value=[c["id"] for c in cs])]
    gs = api.listar(conta+"/adsets", fields=estrutura.GRUPO, filtering=filtro)
    if historico:
        return dict(campanhas=len(cs), conjuntos=len(gs),
                    vitalicias=sum(bool(int(c.get("lifetime_budget") or 0)) for c in cs),
                    posicoes=Counter(posicao(g["targeting"]) for g in gs),
                    atribuicao_atual=sum(g.get("attribution_spec") == P.ADSET_LEAD["attribution_spec"] for g in gs),
                    interesses=sum(bool(g["targeting"].get("flexible_spec")) for g in gs))
    anuncios = api.listar(conta+"/ads", fields=estrutura.pub.ANUNCIO+",campaign_id,ad_review_feedback", filtering=filtro)
    publicos = publicos_meta(api, conta)
    return [simular(c, [g for g in gs if g["campaign_id"] == c["id"]],
                    [a for a in anuncios if a["campaign_id"] == c["id"]], publicos, pixel) for c in cs]


def ids_youtube(diario):
    """Use apenas pares AD e ID de vídeo na seção de uploads do YouTube."""
    ids = defaultdict(set)
    for secao in re.split(r"(?m)^### ", diario)[1:]:
        if "youtube" not in secao.partition("\n")[0].casefold():
            continue
        for ad, yt in re.findall(r"\b(AD[0-9]+)(?:[ \t]*\|[ \t]*|[ \t]+`)([a-zA-Z0-9_-]{11})(?=`|[ \t]*\|)", secao):
            ids[ad].add(yt)
    return ids


def videos_google(api, conta, mapa, diario=None):
    """O nome indica um candidato, sem atestar a orientação ou aprovação do vídeo."""
    esperados = set().union(*(ads for tipo, ads in mapa.items() if tipo != "imagem"))
    candidatos = defaultdict(set)
    biblioteca = set()
    for r in api.buscar(conta, """SELECT asset.name, asset.youtube_video_asset.youtube_video_id
                                 FROM asset WHERE asset.type = 'YOUTUBE_VIDEO'"""):
        asset = r["asset"]
        ad = codigo(asset.get("name") or "")
        yt = asset.get("youtubeVideoAsset", {}).get("youtubeVideoId")
        if yt:
            biblioteca.add(yt)
        if ad in esperados and yt:
            candidatos[ad].add(yt)
    if diario is None:
        return {ad: len(candidatos[ad]) for ad in sorted(esperados)}
    ids = ids_youtube(diario)
    return {ad: {"ids_no_diario": len(ids[ad]), "ids_na_biblioteca": len(ids[ad] & biblioteca),
                 "outros_ids_com_mesmo_codigo": len(candidatos[ad] - ids[ad])} for ad in sorted(esperados)}


def plano_videos(lancamento, conta, diario, cobertura):
    """Rascunho local. Não constitui aprovação nem comprova proporção ou conteúdo."""
    ids = ids_youtube(diario)
    itens, conferir, vistos = [], [], set()
    for ad, item in cobertura.items():
        if len(ids[ad]) != 1:
            conferir.append(ad)
            continue
        if item["ids_na_biblioteca"]:
            continue
        yt = next(iter(ids[ad]))
        exigir(yt not in vistos, "Mesmo vídeo em dois códigos. Confira o diário")
        vistos.add(yt)
        itens.append(dict(codigo=ad, youtube_id=yt, nome=f"{ad} - {lancamento}"))
    return dict(lancamento=lancamento, conta=conta, pendentes=itens, conferir=conferir)


def google(api, conta, lancamento):
    exigir(re.fullmatch(r"[A-Z]+-[A-Z]{3}-[0-9]{2}", lancamento), "Lançamento inválido")
    filtro = f"campaign.name LIKE '%{lancamento}%' AND campaign.status != 'REMOVED'"
    campanhas = {r["campaign"]["id"]: r for r in api.buscar(conta, f"""
        SELECT campaign.id, campaign.name, campaign.advertising_channel_type, campaign.bidding_strategy_type,
               campaign_budget.explicitly_shared, campaign_budget.reference_count
        FROM campaign WHERE {filtro}""") if "capta" in r["campaign"]["name"].casefold()}
    if not campanhas:
        return {"campanhas": 0}
    dados = api.buscar(conta, f"""
        SELECT campaign.id, campaign.tracking_url_template, campaign.url_custom_parameters,
               ad_group.id, ad_group.tracking_url_template, ad_group.url_custom_parameters,
               ad_group_ad.ad.type, ad_group_ad.ad.final_urls, ad_group_ad.ad.url_custom_parameters
        FROM ad_group_ad WHERE {filtro} AND ad_group.status != 'REMOVED' AND ad_group_ad.status != 'REMOVED'""")
    grupos, formatos, lacunas, com_ads = set(), Counter(), Counter(), set()
    for r in dados:
        c, g, a = r["campaign"], r["adGroup"], r["adGroupAd"]["ad"]
        if c["id"] not in campanhas:
            continue
        com_ads.add(c["id"])
        grupos.add(g["id"])
        formatos[a.get("type", "UNKNOWN")] += 1
        for nivel, obj in (("campanha", c), ("grupo", g), ("anuncio", a)):
            if not any(p["key"] == P.GOOGLE_PARAMETROS[nivel] and p.get("value")
                       for p in obj.get("urlCustomParameters", [])):
                lacunas[nivel] += 1
        if not a.get("finalUrls"):
            lacunas["url"] += 1
        if not (c.get("trackingUrlTemplate") or g.get("trackingUrlTemplate")):
            lacunas["modelo_campanha_grupo"] += 1
    return dict(campanhas=len(campanhas), grupos_com_ads=len(grupos), formatos=formatos,
                sem_ad_group_ad=sorted(campanhas.keys() - com_ads), anuncios_sem_campo_por_nivel=lacunas,
                tipos=Counter(r["campaign"]["advertisingChannelType"] for r in campanhas.values()),
                lances=Counter(r["campaign"].get("biddingStrategyType", "UNKNOWN") for r in campanhas.values()),
                orcamentos_compartilhados=sum(bool(b.get("explicitlyShared")) or int(b.get("referenceCount", 1)) > 1
                                             for b in (r["campaignBudget"] for r in campanhas.values())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lancamento")
    parser.add_argument("--canal", choices=("meta", "google"), required=True)
    parser.add_argument("--historico", action="store_true", help="Meta sem simular replicação")
    parser.add_argument("--mapa", type=Path, help="Prévia de captação em Markdown, com tabela Meta ou YT")
    parser.add_argument("--diario", type=Path, help="Diário de captação com IDs de uploads do YouTube")
    parser.add_argument("--plano-videos", type=Path, help="Salvar IDs pendentes para revisão local, sem envio")
    args = parser.parse_args()
    if args.plano_videos and (not args.diario or args.plano_videos.suffix.lower() != ".json"):
        parser.error("--plano-videos requer arquivo JSON novo e --diario")
    if args.diario and (args.canal != "google" or not args.mapa):
        parser.error("--diario requer --canal google e --mapa")
    if args.historico and (args.mapa or args.canal != "meta"):
        parser.error("--historico é exclusivo do inventário Meta sem mapa")
    lanc = args.lancamento.upper()
    if not re.fullmatch(r"(PI|PES|PBC|PBB)-[A-Z]{3}-[0-9]{2}", lanc):
        parser.error("Confira o lançamento")
    expert = EXPERTS[lanc.split("-")[0]]
    try:
        if args.canal == "meta":
            conf = P.META_EXPERTS[expert]
            resultado = meta(Meta(), conf["conta"], lanc, conf["pixel_id"], args.historico)
        else:
            conta = P.GOOGLE_CONTAS["felipe" if expert == "felipe" else "lancamentos"]
            api = Google()
            resultado = google(api, conta, lanc)
        if args.mapa:
            mapa = mapa_por_tipo(args.mapa.read_text(encoding="utf-8-sig"), args.canal)
            if args.canal == "meta":
                for r in resultado:
                    comparar_mapa(r, mapa)
            else:
                diario = args.diario.read_text(encoding="utf-8-sig") if args.diario else None
                resultado["videos_por_codigo"] = videos_google(api, conta, mapa, diario)
                if args.plano_videos:
                    exigir(lanc in args.diario.name.upper() and lanc in args.mapa.name.upper(),
                           "Confira o lançamento do mapa e diário")
                    plano = plano_videos(lanc, conta, diario, resultado["videos_por_codigo"])
                    with args.plano_videos.open("x", encoding="utf8") as saida:
                        json.dump(plano, saida, ensure_ascii=False, indent=2)
                resultado["planejado_por_tipo"] = {k: sorted(v) for k, v in mapa.items()}
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    except Exception as exc:
        print("Consulta interrompida", exc.codigos if isinstance(exc, GoogleErro) else str(exc) if type(exc) is ValueError else type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
