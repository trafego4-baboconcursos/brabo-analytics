"""Captação Demand Gen. Prévia validada pela API e criação atômica PAUSED."""
import argparse
import base64
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from scripts.ads import padroes as P
from scripts.ads.google import Google, GoogleErro, _http
from scripts.ads.publicacao import BR, exigir, identificador, horario
from scripts.ads.publicos import problemas_publico, _listas_google
from scripts.ads.verba import assinatura, centavos

MODELO = ("{lpurl}?utm_source=google&utm_medium=cpc&utm_id={campaignid}&utm_campaign={_campaignname}"
          "&utm_content={_adgroupname}&utm_term={_adname}&vk_source=paid_googleads&vk_ad_id={creative}")
CANAIS = {"youtube": ["youtubeInFeed", "youtubeInStream", "youtubeShorts"], "shorts": ["youtubeShorts"]}


def parametros(nivel, valor):
    exigir(isinstance(valor, str) and re.fullmatch(r"[^\s]+", valor), "Parâmetro de rastreamento vazio ou com espaços")
    return [{"key": P.GOOGLE_PARAMETROS[nivel], "value": valor}]


def lembrete(p):
    """Plano do lembrete (remarketing): maximizar cliques, sem meta de conversão, destino na live."""
    return p.get("objetivo") == "lembrete"


def recurso(conta, tipo, numero):
    return f"customers/{conta}/{tipo}/{identificador(numero)}"


def conferir_base(api, p):
    conta, codigo = p["conta"], p["lancamento"]
    exigir(re.fullmatch(r"(PI|PES|PBB|PBC)-[A-Z]{3}-[0-9]{2}", codigo), "Lançamento inválido")
    produto = codigo.split("-")[0]
    if produto == "PBC":
        produto = "PBB"
    exigir(conta in P.ALUNOS_POR_PRODUTO[produto]["google"], "Conta divergente")
    exigir(not any(c["name"].casefold().strip() == p["campanha"].casefold().strip()
                   for c in api.campanhas(conta, codigo)), "Campanha já existe. Confira os IDs")
    if lembrete(p):
        return produto
    meta, acao = identificador(p["meta_id"]), identificador(p["acao_id"])
    goals = api.buscar(conta, f"""SELECT custom_conversion_goal.conversion_actions
        FROM custom_conversion_goal WHERE custom_conversion_goal.id={meta}""")
    exigir(len(goals) == 1 and goals[0]["customConversionGoal"].get("conversionActions") ==
           [recurso(conta, "conversionActions", acao)], "Meta de conversão divergente")
    actions = api.buscar(conta, f"""SELECT conversion_action.name, conversion_action.category,
        conversion_action.status FROM conversion_action WHERE conversion_action.id={acao}""")
    exigir(len(actions) == 1, "Ação de cadastro ausente")
    evento = actions[0]["conversionAction"]
    exigir(evento["status"] == "ENABLED" and evento["category"] == "SUBMIT_LEAD_FORM"
           and evento["name"] == p["acao_nome"], "Confira a ação de cadastro")
    return produto


def publico(p, grupo, listas, produto):
    inc, exc = grupo["incluir"], grupo["excluir"]
    exigir(isinstance(inc, list) and isinstance(exc, list) and exc and
           len(set(inc+exc)) == len(inc+exc) and all(i in listas for i in inc+exc),
           "Confira inclusão, exclusões e IDs da conta")
    nomes = lambda ids: {i: listas[i][0] for i in ids}
    erros = problemas_publico(grupo["nome"], frio="[frio]" in p["campanha"].lower(),
                              incluidos=nomes(inc), excluidos=nomes(exc),
                              # Lembrete fala com os cadastrados: a regra de excluí-los não vale (REMARKETING).
                              lancamento=None if lembrete(p) else p["lancamento"],
                              produto=produto, aluno_id=P.ALUNOS_POR_PRODUTO[produto]["google"][p["conta"]],
                              tamanhos={i: listas[i][1] for i in inc})
    exigir(not erros, "SEG-4 " + " | ".join(erros))
    def lista(i):
        return {"userList": {"userList": recurso(p["conta"], "userLists", i)}}
    segmentos = [lista(i) for i in inc]
    for i in grupo.get("segmentos", []):
        segmentos.append({"customAudience": {"customAudience": recurso(p["conta"], "customAudiences", i)}})
    for i in grupo.get("interesses", []):
        segmentos.append({"userInterest": {"userInterestCategory": recurso(p["conta"], "userInterests", i)}})
    exigir(segmentos, "Público sem inclusão")
    dimensoes = [{"audienceSegments": {"segments": segmentos}}]
    if "idade" in grupo:
        minimo, maximo = grupo["idade"]
        exigir(type(grupo["idade_desconhecida"]) is bool and 18 <= minimo <= maximo <= 65, "Idade inválida")
        dimensoes.append({"age": {"ageRanges": [{"minAge": minimo, "maxAge": maximo}],
                                   "includeUndetermined": grupo["idade_desconhecida"]}})
    return dict(dimensions=dimensoes, exclusionDimension={"exclusions": [lista(i) for i in exc]})


AUTOMACOES_VIDEO = ("GENERATE_VERTICAL_YOUTUBE_VIDEOS", "GENERATE_SHORTER_YOUTUBE_VIDEOS",
                    "GENERATE_LANDING_PAGE_PREVIEW")


def botao_video(api, conta, cta):
    filtro = "" if cta == "LEARN_MORE" else f" AND asset.id={identificador(cta)}"
    rows = api.buscar(conta, """SELECT asset.resource_name, asset.call_to_action_asset.call_to_action
        FROM asset WHERE asset.type = 'CALL_TO_ACTION'
        AND asset.call_to_action_asset.call_to_action = 'LEARN_MORE'""" + filtro + " ORDER BY asset.id LIMIT 1")
    exigir(len(rows) == 1, "Botão Saiba mais ausente na conta")
    asset = rows[0]["asset"]
    ref = asset["resourceName"]
    numero = ref.split("/")[-1]
    exigir(ref == recurso(conta, "assets", numero) and cta in ("LEARN_MORE", numero)
           and asset["callToActionAsset"]["callToAction"] == "LEARN_MORE", "Botão Saiba mais divergente")
    return ref


def montar(api, p):
    exigir(not set(p) - {"conta", "lancamento", "campanha", "inicio", "fim", "meta_id", "acao_id",
                          "acao_nome", "orcamento_ref", "diaria", "diaria_plano", "cpa", "canal", "revisao",
                          "empresa", "logo_id", "grupos", "anuncios", "utm_campanha", "cta", "objetivo"},
           "Campo de campanha inesperado")
    exigir(p.get("objetivo", "captacao") in ("captacao", "lembrete"), "Objetivo deve ser captacao ou lembrete")
    if lembrete(p):
        exigir(not {"meta_id", "acao_id", "acao_nome", "cpa"} & p.keys(),
               "Lembrete maximiza cliques: sem meta de conversão nem CPA")
    produto = conferir_base(api, p)
    conta, nome = p["conta"], p["campanha"]
    inicio, fim = horario(p["inicio"]), horario(p["fim"])
    exigir(datetime.now(BR) < inicio < fim, "Confira a janela futura com fuso")
    exigir(inicio.strftime("%H%M%S") == "000000" and fim.strftime("%H%M%S") == "235959",
           "Google exige início 00:00:00 e fim 23:59:59 em Brasília. Confira as datas")
    exigir(nome.startswith("[GA][lembrete]" if lembrete(p) else "[GA][cadastro][captação]") and f'[{p["lancamento"]}]' in nome
           and nome == nome.strip() and p["orcamento_ref"].strip(), "Confira nome e referência do orçamento")
    diaria = centavos(p["diaria"])
    minimo = P.DEMAND_GEN_LEMBRETE_MINIMO if lembrete(p) else P.DEMAND_GEN_TCPA_MINIMO
    exigir(diaria == centavos(p["diaria_plano"]) and diaria >= centavos(minimo),
           "Verba fora do plano ou abaixo do mínimo")
    exigir(p["grupos"] and p["anuncios"] and p["revisao"].strip(), "Confira grupos e revisão dos anúncios")
    exigir(p["canal"] in ("todos", *CANAIS) and ("[shorts]" in nome.lower()) == (p["canal"] == "shorts"),
           "Confira canal e Shorts")
    listas = _listas_google(api, conta)
    ops = []
    def criar(tipo, dados, colecao=None):
        if colecao:
            dados["resourceName"] = f"customers/{conta}/{colecao}/-{len(ops)+1}"
        ops.append({tipo+"Operation": {"create": dados}})
        return dados.get("resourceName")

    budget = criar("campaignBudget", dict(amountMicros=str(diaria*10000), explicitlyShared=False,
                                          deliveryMethod="STANDARD"), "campaignBudgets")
    lance = ({"targetSpend": {}} if lembrete(p)
             else {"targetCpa": {"targetCpaMicros": str(centavos(p["cpa"])*10000)}})
    campanha = criar("campaign", dict(name=nome, advertisingChannelType="DEMAND_GEN", status="PAUSED",
        campaignBudget=budget, **lance,
        startDateTime=inicio.strftime("%Y-%m-%d %H:%M:%S"), endDateTime=fim.strftime("%Y-%m-%d %H:%M:%S"),
        containsEuPoliticalAdvertising="DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING",
        audienceSetting={"useAudienceGrouped": True}, trackingUrlTemplate=MODELO,
        urlCustomParameters=parametros("campanha", p.get("utm_campanha", nome))), "campaigns")
    if lembrete(p):
        # Sem TV conectada, como o lembrete do PI-NOV-26 (lance 0 no dispositivo).
        criar("campaignCriterion", dict(campaign=campanha, device={"type": "CONNECTED_TV"}, bidModifier=0))
    else:
        ops.append({"conversionGoalCampaignConfigOperation": {
            "update": {"resourceName": campanha.replace("/campaigns/", "/conversionGoalCampaignConfigs/"),
                       "customConversionGoal": recurso(conta, "customConversionGoals", p["meta_id"])},
            "updateMask": "customConversionGoal"}})
    videos = {}
    if any(a.get("videos") for a in p["anuncios"]):
        for r in api.buscar(conta, "SELECT asset.resource_name, asset.youtube_video_asset.youtube_video_id "
                                    "FROM asset WHERE asset.type='YOUTUBE_VIDEO'"):
            asset = r["asset"]
            yt = asset.get("youtubeVideoAsset", {}).get("youtubeVideoId")
            if yt:
                videos[yt] = min(videos.get(yt, asset["resourceName"]), asset["resourceName"])

    def video(yt, titulo):
        exigir(re.fullmatch(r"[a-zA-Z0-9_-]{11}", yt), "ID de vídeo inválido")
        if yt not in videos:
            videos[yt] = criar("asset", dict(name=titulo, youtubeVideoAsset={"youtubeVideoId": yt}), "assets")
        return {"asset": videos[yt]}

    def imagem(i):
        return {"asset": recurso(conta, "assets", i)}

    tem_video = any(a.get("videos") for a in p["anuncios"])
    exigir(tem_video or "cta" not in p, "O campo cta é exclusivo de vídeo")
    botao = botao_video(api, conta, p.get("cta", "LEARN_MORE")) if tem_video else None
    anuncios = {}
    for a in p["anuncios"]:
        exigir(not set(a) - {"nome", "url", "utm", "titulos", "descricoes", "videos", "titulos_longos",
                             "vertical_conferido", "quadradas", "horizontais"}, "Campo de anúncio inesperado")
        cod = re.match(r"^(AD[0-9]+)\b", a["nome"])
        exigir(cod and cod[1] not in anuncios, "AD ausente ou duplicado")
        url = urlsplit(a["url"])
        exigir(url.scheme == "https" and url.hostname and not url.username and not url.password
               and "utm_" not in url.query.lower(), "LP inválida")
        exigir(a["titulos"] and a["descricoes"] and p["empresa"].strip(), "Copy incompleta")
        ad = dict(name=a["nome"], finalUrls=[a["url"]], urlCustomParameters=parametros("anuncio", a["utm"]))
        conteudo = dict(headlines=[{"text": t} for t in a["titulos"]],
                        descriptions=[{"text": t} for t in a["descricoes"]], logoImages=[imagem(p["logo_id"])])
        if a.get("videos"):
            exigir(not a.get("quadradas") and not a.get("horizontais") and a["titulos_longos"]
                   and len(set(a["videos"])) == len(a["videos"]), "Confira vídeos e títulos longos")
            if p["canal"] == "shorts":
                exigir(a.get("vertical_conferido") is True, "Confira vídeo vertical para Shorts")
            conteudo.update(callToActions=[{"asset": botao}],
                            videos=[video(yt, a["nome"]) for yt in a["videos"]],
                            businessName={"text": p["empresa"]},
                            longHeadlines=[{"text": t} for t in a["titulos_longos"]])
            ad["demandGenVideoResponsiveAd"] = conteudo
        else:
            exigir(p["canal"] != "shorts" and a["quadradas"], "Imagem quadrada obrigatória, fora de Shorts")
            conteudo.update(businessName=p["empresa"], squareMarketingImages=[imagem(i) for i in a["quadradas"]])
            if a.get("horizontais"):
                conteudo["marketingImages"] = [imagem(i) for i in a["horizontais"]]
            ad["demandGenMultiAssetAd"] = conteudo
        anuncios[cod[1]] = ad
    nomes = set()
    for grupo in p["grupos"]:
        exigir(not set(grupo) - {"nome", "utm", "incluir", "excluir", "otimizado", "segmentos", "interesses",
                                 "idade", "idade_desconhecida"}, "Campo de grupo inesperado")
        chave = grupo["nome"].strip().casefold()
        exigir(chave and chave not in nomes and type(grupo["otimizado"]) is bool, "Grupo duplicado ou inválido")
        nomes.add(chave)
        ctrl = {"channelStrategy": "ALL_OWNED_AND_OPERATED_CHANNELS"}
        if p["canal"] in CANAIS:
            ctrl = {"selectedChannels": {k: True for k in CANAIS[p["canal"]]}}
        gid = criar("adGroup", dict(name=grupo["nome"], campaign=campanha, status="PAUSED",
                    urlCustomParameters=parametros("grupo", grupo["utm"]),
                    optimizedTargetingEnabled=grupo["otimizado"],
                    demandGenAdGroupSettings={"channelControls": ctrl}), "adGroups")
        aud = criar("audience", dict(name=nome+" "+grupo["nome"], **publico(p, grupo, listas, produto)), "audiences")
        criar("adGroupCriterion", dict(adGroup=gid, audience={"audience": aud}))
        geo = P.GEO_GOOGLE_SAO_PAULO if produto == "PES" else P.GEO_GOOGLE_BRASIL
        criar("adGroupCriterion", dict(adGroup=gid, location={"geoTargetConstant": geo}))
        for idioma in P.IDIOMAS_GOOGLE:
            criar("adGroupCriterion", dict(adGroup=gid, language={"languageConstant": idioma}))
        for ad in anuncios.values():
            item = dict(adGroup=gid, ad=ad, status="PAUSED")
            if "demandGenVideoResponsiveAd" in ad:
                item["adGroupAdAssetAutomationSettings"] = [
                    {"assetAutomationType": tipo, "assetAutomationStatus": "OPTED_OUT"}
                    for tipo in AUTOMACOES_VIDEO]
            criar("adGroupAd", item)
    return ops


def _lote(api, conta, ops, *, validar):
    r = _http("POST", api._url(conta, "googleAds:mutate"), tentativas=1, headers=api._headers(), timeout=120,
              json={"mutateOperations": ops, "validateOnly": validar, "partialFailure": False})
    if r.status_code != 200:
        corpo = r.json()
        erro = GoogleErro("Demand Gen", corpo)
        for detalhe in corpo.get("error", {}).get("details", []):
            for item in detalhe.get("errors", []):
                campos = item.get("location", {}).get("fieldPathElements", [])
                caminho = ".".join(c["fieldName"] + (f"[{c['index']}]" if "index" in c else "")
                                   for c in campos if "fieldName" in c)
                if caminho:
                    erro.codigos.append(caminho)
                topicos = item.get("details", {}).get("policyFindingDetails", {}).get("policyTopicEntries", [])
                erro.codigos.extend(t["topic"] for t in topicos if t.get("topic"))
        raise erro
    return r.json().get("mutateOperationResponses", [])


def conferir_videos(api, conta, cid, esperados):
    if not esperados:
        return
    campos = ("ad_group_ad.ad.demand_gen_video_responsive_ad.call_to_actions",
              "ad_group_ad.ad_group_ad_asset_automation_settings")
    for campo in campos:
        rows = api.buscar(conta, f"SELECT ad_group_ad.resource_name, {campo} FROM ad_group_ad WHERE campaign.id={cid}")
        lidos = {r["adGroupAd"]["resourceName"]: r["adGroupAd"] for r in rows}
        for ref, botao in esperados.items():
            exigir(ref in lidos, f"Vídeo ausente na releitura: {ref}")
            anuncio = lidos[ref]
            if campo == campos[0]:
                video = anuncio.get("ad", {}).get("demandGenVideoResponsiveAd", {})
                exigir([v.get("asset") for v in video.get("callToActions", [])] == [botao],
                       f"Botão Saiba mais divergente: {ref}")
            else:
                configs = anuncio.get("adGroupAdAssetAutomationSettings", [])
                for tipo in AUTOMACOES_VIDEO:
                    exigir([v.get("assetAutomationStatus") for v in configs if v.get("assetAutomationType") == tipo]
                           == ["OPTED_OUT"], f"Confira {tipo} em {ref}")


def conferir_criacao(api, p, resultados, ops):
    conta = p["conta"]
    def recursos(tipo):
        return {r[tipo+"Result"]["resourceName"] for r in resultados if tipo+"Result" in r}

    campanhas = recursos("campaign")
    exigir(len(campanhas) == 1, "Reconcilie a campanha retornada")
    cid = identificador(next(iter(campanhas)).split("/")[-1])
    base = api._campanha(conta, cid)
    c, b = base["campaign"], base["campaignBudget"]
    exigir(c["name"] == p["campanha"] and c["status"] == "PAUSED" and c["advertisingChannelType"] == "DEMAND_GEN"
           and not b.get("explicitlyShared") and b["resourceName"] in recursos("campaignBudget")
           and int(b["amountMicros"]) == centavos(p["diaria"])*10000, "Confira a campanha e a diária por ID")
    if lembrete(p):
        exigir(c.get("biddingStrategyType") == "TARGET_SPEND", "Confira o lance maximizar cliques")
    else:
        metas = api.buscar(conta, f"""SELECT conversion_goal_campaign_config.custom_conversion_goal
            FROM conversion_goal_campaign_config WHERE campaign.id={cid}""")
        exigir(len(metas) == 1 and metas[0]["conversionGoalCampaignConfig"].get("customConversionGoal")
               == recurso(conta, "customConversionGoals", p["meta_id"]), "Confira a meta de conversão criada")
    for tabela, tipo, quantidade in (("ad_group", "adGroup", len(p["grupos"])),
                                     ("ad_group_ad", "adGroupAd", len(p["grupos"])*len(p["anuncios"]))):
        linhas = api.buscar(conta, f"SELECT {tabela}.resource_name, {tabela}.status FROM {tabela} WHERE campaign.id={cid}")
        exigir(len(linhas) == quantidade and all(r[tipo]["status"] == "PAUSED" for r in linhas)
               and {r[tipo]["resourceName"] for r in linhas} == recursos(tipo), f"Confira IDs e status de {tipo}")

    videos = {}
    for op, resultado in zip(ops, resultados, strict=True):
        ad = op.get("adGroupAdOperation", {}).get("create", {}).get("ad", {})
        if "demandGenVideoResponsiveAd" in ad:
            ref = resultado["adGroupAdResult"]["resourceName"]
            videos[ref] = ad["demandGenVideoResponsiveAd"]["callToActions"][0]["asset"]
    conferir_videos(api, conta, cid, videos)


def executar(api, p, confirmar=None):
    ops = montar(api, p)
    chave = assinatura(["demand-gen-v1", p, ops])
    exigir(confirmar is None or confirmar == chave, "Prévia alterada")
    _lote(api, p["conta"], ops, validar=True)
    if lembrete(p):
        print("Lembrete: maximizar cliques, sem meta de conversão, TV conectada com lance 0. Logo", p["logo_id"],
              p["empresa"], p["orcamento_ref"])
        print("PAUSED", p["conta"], p["campanha"], p["inicio"], p["fim"], p["canal"],
              "diária", p["diaria"], "anúncios por grupo", len(p["anuncios"]))
    else:
        print("Meta", p["meta_id"], "ação", p["acao_id"], "logo", p["logo_id"], p["empresa"], p["orcamento_ref"])
        print("PAUSED", p["conta"], p["campanha"], p["inicio"], p["fim"], p["canal"], p["acao_nome"],
              "diária", p["diaria"], "CPA", p["cpa"], "anúncios por grupo", len(p["anuncios"]))
    for op in ops:
        ad = op.get("adGroupAdOperation", {}).get("create", {}).get("ad", {})
        if "demandGenVideoResponsiveAd" in ad:
            print("Saiba mais", ad["demandGenVideoResponsiveAd"]["callToActions"][0]["asset"],
                  "OPTED_OUT", *AUTOMACOES_VIDEO)
            break
    for grupo in p["grupos"]:
        print("Grupo", grupo)
    for ad in p["anuncios"]:
        print("Anúncio", ad)
    if confirmar is None:
        print("Validado sem escrita. Após aprovação use --confirmar", chave)
        return
    exigir(not any(c["name"].strip().casefold() == p["campanha"].strip().casefold()
                   for c in api.campanhas(p["conta"], p["lancamento"])), "Campanha apareceu durante a prévia")
    resultados = _lote(api, p["conta"], ops, validar=False)
    exigir(len(resultados) == len(ops), "Reconcilie os IDs antes de repetir")
    for resultado in resultados:
        print(next(iter(resultado.values()))["resourceName"])
    conferir_criacao(api, p, resultados, ops)
    print("Campanha, grupos e anúncios conferidos por ID, todos pausados.")


IMAGEM_MAXIMO = 5 * 1024 * 1024  # limite do Google para asset de imagem


def enviar_imagem(api, conta, arquivo, nome, confirmar=None):
    """Sobe uma imagem local como asset da conta Google (para quadradas/horizontais do Demand Gen).
    Prévia por padrão; a assinatura prende conta, nome e conteúdo do arquivo. Relê o asset pelo ID."""
    arquivo = Path(arquivo)
    exigir(re.fullmatch(r"[0-9]{10}", str(conta)), "Conta Google inválida")
    exigir(arquivo.suffix.lower() in (".png", ".jpg", ".jpeg") and arquivo.is_file(), "Imagem inexistente ou formato inválido")
    exigir(re.match(r"^AD[0-9]+\b", nome.strip()), "Nome do asset deve começar pelo código AD")
    dados = arquivo.read_bytes()
    exigir(0 < len(dados) <= IMAGEM_MAXIMO, "Imagem acima de 5 MB ou vazia")
    sha = hashlib.sha256(dados).hexdigest()
    chave = assinatura(["imagem-google", conta, nome, arquivo.name, sha])
    print("Subir imagem no Google", conta, nome, arquivo.name, len(dados), "bytes sha256", sha)
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação use --confirmar", chave)
        return None
    exigir(confirmar == chave, "Prévia alterada")
    exigir(hashlib.sha256(arquivo.read_bytes()).hexdigest() == sha, "Arquivo mudou")
    res = api._mutar(conta, "assets", [{"create": {"name": nome, "type": "IMAGE",
                                                   "imageAsset": {"data": base64.b64encode(dados).decode()}}}])
    exigir(len(res) == 1, "Reconcilie o asset antes de repetir")
    numero = res[0]["resourceName"].split("/")[-1]
    lido = api.buscar(conta, f"SELECT asset.id, asset.name, asset.type FROM asset WHERE asset.id = {identificador(numero)}")
    exigir(len(lido) == 1 and lido[0]["asset"]["name"] == nome and lido[0]["asset"]["type"] == "IMAGE",
           "Asset não aparece na conta com o nome enviado")
    print("asset", numero, nome, flush=True)
    return numero


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plano", type=Path, nargs="?")
    parser.add_argument("--confirmar")
    parser.add_argument("--imagem", type=Path, help="sobe a imagem como asset (com --conta e --nome)")
    parser.add_argument("--conta")
    parser.add_argument("--nome")
    args = parser.parse_args()
    try:
        if args.imagem:
            enviar_imagem(Google(), args.conta, args.imagem, args.nome or "", args.confirmar)
            return
        executar(Google(), json.loads(args.plano.read_text(encoding="utf-8-sig")), args.confirmar)
    except Exception as exc:
        print("Interrompido. Confira os IDs antes de repetir.",
              exc.codigos if isinstance(exc, GoogleErro) else str(exc) if type(exc) in (KeyError, ValueError) else type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
