"""Edição direta de anúncios Meta por ID. A prévia não publica alterações."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from scripts.ads.publicacao import EXPERTS, Meta, P, assinatura, exigir, identificador
from scripts.ads.versoes import conferir_conteudo

CAMPOS = "id,name,account_id,campaign_id,adset_id,status,effective_status,tracking_specs,creative{id}"
PECAS = "id,account_id,name,object_story_spec,asset_feed_spec,url_tags"
PERMITIDOS = {"url", "texto", "titulo", "cta", "image_hash", "video_id", "url_tags"}


def destino(url):
    u = urlsplit(url)
    exigir(u.scheme == "https" and u.hostname and not u.username and not u.password
           and "utm_" not in u.query.lower() and not any(x.isspace() for x in url), "LP inválida ou com UTM")


def alterar(cr, mudancas, indice=None, cartao=None):
    exigir(isinstance(mudancas, dict) and mudancas and set(mudancas) <= PERMITIDOS, "Campo não permitido")
    exigir(all(isinstance(v, str) and v.strip() for v in mudancas.values()), "Valor vazio")
    exigir(not {"image_hash", "video_id"} <= mudancas.keys(), "Escolha uma mídia")
    exigir(indice is None or {"image_hash", "video_id"} & mudancas.keys(), "Índice sem alteração de mídia")
    if "url" in mudancas:
        destino(mudancas["url"])
    if "cta" in mudancas:
        exigir(re.fullmatch("[A-Z_]+", mudancas["cta"]), "CTA inválido")
    if "video_id" in mudancas:
        identificador(mudancas["video_id"])
    if "url_tags" in mudancas:
        exigir(mudancas["url_tags"] == P.UTM_META, "Use a UTM padrão em url_tags")
    spec = deepcopy(cr["object_story_spec"])
    novo = dict(name=cr["name"], object_story_spec=spec)
    if "url_tags" in cr:
        novo["url_tags"] = cr["url_tags"]
    af = deepcopy(cr.get("asset_feed_spec"))
    if af:
        novo["asset_feed_spec"] = af
    antes = deepcopy(novo)
    if "url_tags" in mudancas:
        novo["url_tags"] = mudancas["url_tags"]
    exigir(novo.get("url_tags") == P.UTM_META, "Corrija a UTM na mesma prévia")
    if af:
        exigir(cartao is None, "Cartão exige carrossel")
        exigir(not spec.get("link_data") and not spec.get("video_data"), "Configuração mista exige revisão")
        campos = {"texto": ("bodies", "text"), "titulo": ("titles", "text"),
                  "url": ("link_urls", "website_url"), "image_hash": ("images", "hash"),
                  "video_id": ("videos", "video_id"), "cta": ("call_to_action_types", None)}
        for k, valor in mudancas.items():
            if k == "url_tags":
                continue
            lista, atributo = campos[k]
            itens = af.get(lista, [])
            pos = indice if k in ("image_hash", "video_id") else None
            if pos is None:
                exigir(len(itens) == 1, f"Variações ambíguas em {lista}")
                pos = 0
            exigir(type(pos) is int and 0 <= pos < len(itens), "Índice de mídia inválido")
            if atributo:
                exigir(atributo in itens[pos], "Atributo de mídia ausente")
                itens[pos][atributo] = valor
            else:
                exigir(not af.get("call_to_actions"), "CTA dinâmico ambíguo")
                itens[pos] = valor
    else:
        exigir(indice is None, "Índice só para mídia dinâmica")
        video = bool(spec.get("video_data"))
        dados = spec.get("video_data" if video else "link_data")
        exigir(dados and not (video and spec.get("link_data")), "Formato incompatível")
        cards = dados.get("child_attachments") or []
        if cartao is not None:
            exigir(not video and type(cartao) is int and 0 <= cartao < len(cards), "Cartão inválido")
            exigir(not ({"texto", "url_tags"} & mudancas.keys()), "Texto geral e UTM pertencem ao anúncio")
            dados = cards[cartao]
            exigir(not ("video_id" in mudancas and "image_hash" in dados), "Confira a miniatura do vídeo")
        elif cards:
            exigir(set(mudancas) <= {"texto", "url_tags"}, "Indique indice_cartao para editar um cartão")

        for k in ("image_hash", "video_id"):
            if k in mudancas:
                exigir(k in dados and (cartao is not None or video == (k == "video_id")), "Mídia incompatível")
                dados[k] = mudancas[k]
                if k == "image_hash":
                    dados.pop("picture", None)
        if "texto" in mudancas:
            dados["message"] = mudancas["texto"]
        if "titulo" in mudancas:
            dados["title" if video else "name"] = mudancas["titulo"]
        if "cta" in mudancas:
            dados.setdefault("call_to_action", {})["type"] = mudancas["cta"]
        if "url" in mudancas:
            cta = dados.get("call_to_action")
            exigir(not video or cta, "Vídeo sem CTA")
            if not video:
                dados["link"] = mudancas["url"]
            if cta:
                cta.setdefault("value", {})["link"] = mudancas["url"]
    exigir(antes != novo, "Sem mudança. Confira se já foi aplicada")
    return novo


def ler(api, p, item):
    codigo = p["lancamento"]
    expert = P.META_EXPERTS[EXPERTS[codigo.split("-")[0]]]
    exigir(p["conta"] == expert["conta"], "Conta não corresponde ao produto")
    aid, sid, cid = (identificador(item[k]) for k in ("id", "conjunto_id", "campanha_id"))
    a = api.get(aid, fields=CAMPOS)
    g = api.get(sid, fields="id,account_id,name,campaign_id,status")
    c = api.get(cid, fields="id,account_id,name,status")
    for obj, chave in ((a, aid), (g, sid), (c, cid)):
        exigir(obj["id"] == chave and "act_"+obj["account_id"] == p["conta"]
               and obj["status"] in ("ACTIVE", "PAUSED"), "ID, conta ou status divergente")
    exigir(g["campaign_id"] == a["campaign_id"] == cid and a["adset_id"] == sid
           and f"[{codigo}]" in c["name"] and a["name"] == item["nome"], "Anúncio fora do plano")
    exigir(any(expert["pixel_id"] in t.get("fb_pixel", []) and "offsite_conversion" in t.get("action.type", [])
               for t in a.get("tracking_specs", [])), "Pixel ausente")
    crid = identificador(a["creative"]["id"])
    cr = api.get(crid, fields=PECAS)
    spec = cr.get("object_story_spec") or {}
    exigir(cr["id"] == crid and "act_"+cr["account_id"] == p["conta"] and spec.get("page_id") == expert["page_id"]
           and spec.get("instagram_user_id", expert["instagram_user_id"]) == expert["instagram_user_id"],
           "Página, Instagram ou criativo divergente")
    return c, g, a, cr


def estavel(base):
    c, g, a, cr = base
    return c, g, {k: v for k, v in a.items() if k != "effective_status"}, cr


def diferencas(antes, depois, caminho=""):
    if isinstance(antes, dict) and isinstance(depois, dict):
        for k in sorted(set(antes) | set(depois)):
            yield from diferencas(antes.get(k), depois.get(k), (caminho+"."+k).strip("."))
    elif isinstance(antes, list) and isinstance(depois, list) and len(antes) == len(depois):
        for i, (a, b) in enumerate(zip(antes, depois)):
            yield from diferencas(a, b, f"{caminho}[{i}]")
    elif antes != depois:
        yield caminho, antes, depois


def executar(api, p, confirmar=None):
    exigir(not set(p) - {"conta", "lancamento", "anuncios", "autorizar_edicao", "autorizacao"},
           "Informe apenas escopo, anúncios e aceite")
    itens = p["anuncios"]
    exigir(isinstance(itens, list) and itens and len({i["id"] for i in itens}) == len(itens),
           "Lista vazia ou ID repetido")
    planos = []
    for item in itens:
        exigir(not set(item) - {"id", "nome", "campanha_id", "conjunto_id", "creative_id",
                                "alterar", "indice_midia", "indice_cartao", "revisao_correcao"}, "Campo extra no item")
        base = ler(api, p, item)
        c, g, a, cr = base
        exigir(cr["id"] == identificador(item["creative_id"]), "Criativo de origem mudou")
        exigir(a["effective_status"] not in ("WITH_ISSUES", "DISAPPROVED") or item.get("revisao_correcao", "").strip(),
               "Confira a reprovação e registre a correção")
        novo = alterar(cr, item["alterar"], item.get("indice_midia"), item.get("indice_cartao"))
        planos.append((base, novo))
        print(c["name"], c["id"], g["name"], g["id"], a["name"], a["id"], a["status"],
              "criativo", cr["id"])
        for campo, antigo, valor in diferencas({k:cr.get(k) for k in novo}, novo):
            print(campo, repr(antigo), "→", repr(valor))
    chave = assinatura(["editar-meta-v1", p["conta"], p["lancamento"], itens, planos])
    if confirmar is not None:
        exigir(chave == confirmar, "Prévia alterada")
        exigir(p.get("autorizar_edicao") is True and p.get("autorizacao", "").strip(), "Falta autorização da edição")
    for base, novo in planos:
        retorno = api._enviar(base[2]["id"], creative=novo, execution_options=["validate_only"])
        exigir(retorno.get("success") is True, "Validação inconclusiva. Não aplique")
    if confirmar is None:
        print("Pode voltar à revisão e afetar o aprendizado. Status e verba preservados.")
        print("Prévia validada. Após autorização use --confirmar", chave)
        return
    for item, (base, novo) in zip(itens, planos):
        exigir(ler(api, p, item) == base, "Base alterada durante o lote")
        aid = item["id"]
        print("Solicitando edição", aid, flush=True)
        resposta = api._enviar(aid, creative=novo)
        exigir(resposta.get("success") is True, "Resposta inconclusiva. Reconcilie o anúncio")
        atual = ler(api, p, item)
        print("Anúncio", aid, "criativo", atual[3]["id"], atual[2]["effective_status"], flush=True)
        exigir(atual[3]["id"] != base[3]["id"], "Novo criativo ainda não confirmado")
        c, g, a, _ = estavel(atual)
        a["creative"] = base[2]["creative"]
        exigir((c, g, a) == estavel(base)[:3], "Vínculo, status ou rastreamento alterado")
        conferir_conteudo(novo, atual[3])
    print("Conferidos por ID", len(planos))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plano", type=Path)
    parser.add_argument("--confirmar")
    args = parser.parse_args()
    try:
        executar(Meta(), json.loads(args.plano.read_text(encoding="utf-8-sig")), args.confirmar)
    except Exception as exc:
        print("Interrompido. Confira IDs antes de repetir.", str(exc) if type(exc) is ValueError else type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
