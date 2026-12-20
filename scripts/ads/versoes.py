"""Prepare um criativo ou adicione anúncios pausados em conjuntos existentes."""
import argparse
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

from scripts.ads import publicacao as pub
from scripts.ads.publicacao import exigir, identificador, P, Meta, assinatura


def pub_estavel(obj):
    """Ignora a miniatura temporária assinada (image_url) que a Meta devolve a cada leitura de vídeo."""
    if isinstance(obj, dict):
        return {k: pub_estavel(v) for k, v in obj.items()
                if k != "image_url" or not str(v).startswith("https://www.facebook.com/ads/image/")}
    if isinstance(obj, (list, tuple)):
        return [pub_estavel(v) for v in obj]
    return obj


def contexto(p):
    codigo = p["lancamento"]
    exigir(re.fullmatch(r"(PI|PES|PBB)-(JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ)-[0-9]{2}", codigo),
           "Lançamento inválido")
    expert = pub.EXPERTS[codigo.split("-")[0]]
    exigir(p["conta"] == P.META_EXPERTS[expert]["conta"], "Conta divergente")
    exigir(re.match(r"^AD[0-9]+\b", p["anuncio"]), "Código AD obrigatório")
    return expert


def conferir_conteudo(esperado, real):
    # O Meta acrescenta campos calculados. Cada valor solicitado precisa permanecer.
    if isinstance(esperado, dict):
        exigir(isinstance(real, dict) and esperado.keys() <= real.keys(), "Campos do criativo ausentes")
        for k, v in esperado.items():
            conferir_conteudo(v, real[k])
    elif isinstance(esperado, list):
        exigir(isinstance(real, list) and len(real) == len(esperado), "Itens do criativo divergentes")
        for a, b in zip(esperado, real):
            conferir_conteudo(a, b)
    else:
        exigir(real == esperado, "Conteúdo do criativo divergente")


def modelo_peca(p):
    expert = contexto(p)
    e = P.META_EXPERTS[expert]
    spec = p["object_story_spec"]
    exigir(set(spec) in ({"link_data"}, {"video_data"}) and p["usa_comentarios"] is False
           and p.get("url") and "creative_id" not in p, "Informe uma nova peça com LP")
    oss = dict(page_id=e["page_id"], instagram_user_id=e["instagram_user_id"], **spec)
    modelo = dict(id="0", account_id=p["conta"][4:], object_story_spec=oss, url_tags=P.UTM_META)
    pub.validar_criativo(dict(p, creative_id="0"), modelo, expert, existente=True)
    return modelo


def preparar(api, p, confirmar=None):
    modelo = modelo_peca(p)
    oss = modelo["object_story_spec"]
    chave = assinatura(["criativo", p, modelo])
    print("Criar somente criativo", p["conta"], p["lancamento"], p["anuncio"], oss)
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação use --confirmar", chave)
        return
    exigir(confirmar == chave, "Prévia alterada")
    return criar_peca(api, p)["id"]


def criar_peca(api, p):
    modelo_peca(p)
    expert = contexto(p)
    spec = p["object_story_spec"]
    novo = api.criar_criativo(p["conta"], p["anuncio"], expert, object_story_spec=spec)
    print("creative_id", novo, flush=True)
    cr = api.get(identificador(novo), fields=pub.CRIATIVO)
    pub.validar_criativo(dict(p, creative_id=novo), cr, expert, existente=True)
    conferir_conteudo(spec, cr["object_story_spec"])
    return cr


def enviar_imagem(api, p, confirmar=None):
    """Sobe uma imagem local à biblioteca da conta. Prévia por padrão; a assinatura prende o conteúdo do arquivo."""
    contexto(dict(p, anuncio=p.get("anuncio", "AD0")))
    arquivo, dados, sha = ler_imagem(p)
    chave = assinatura(["imagem", p["conta"], p["lancamento"], arquivo.name, sha])
    print("Subir imagem na biblioteca", p["conta"], p["lancamento"], arquivo.name, len(dados), "bytes sha256", sha)
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação use --confirmar", chave)
        return
    exigir(confirmar == chave, "Prévia alterada")
    exigir(hashlib.sha256(arquivo.read_bytes()).hexdigest() == sha, "Arquivo mudou")
    return subir(api, p, arquivo, dados)


def enviar_video(api, p, confirmar=None):
    """Sobe um vídeo local à biblioteca da conta. Prévia por padrão; a assinatura prende o conteúdo do arquivo."""
    contexto(dict(p, anuncio=p.get("anuncio", "AD0")))
    arquivo = Path(p["video"])
    exigir(arquivo.suffix.lower() in (".mp4", ".mov") and arquivo.is_file(), "Vídeo inexistente ou formato inválido")
    nome = p["nome"].strip()
    exigir(nome, "Informe o nome do vídeo")
    h = hashlib.sha256()
    with open(arquivo, "rb") as f:
        for bloco in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(bloco)
    sha = h.hexdigest()
    chave = assinatura(["video", p["conta"], p["lancamento"], nome, arquivo.name, sha])
    print("Subir vídeo na biblioteca", p["conta"], p["lancamento"], nome, arquivo.stat().st_size, "bytes sha256", sha)
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação use --confirmar", chave)
        return
    exigir(confirmar == chave, "Prévia alterada")
    vid = api.subir_video(p["conta"], arquivo, nome)
    print("video_id", vid, flush=True)
    lido = api.get(vid, fields="id,title,length")
    exigir(lido.get("id") == vid and lido.get("title") == nome, "Vídeo não aparece na biblioteca com o nome enviado")
    print("Vídeo conferido", lido)
    return vid


def subir(api, p, arquivo, dados):
    novo = api.subir_imagem(p["conta"], arquivo, dados=dados)
    print("image_hash", novo, flush=True)
    lido = api.get(p["conta"] + "/adimages", hashes=[novo], fields="hash,name").get("data", [])
    exigir(any(i.get("hash") == novo for i in lido), "Imagem não aparece na biblioteca")
    return novo


def ler_imagem(p):
    arquivo = Path(p["imagem"])
    exigir(arquivo.suffix.lower() in (".png", ".jpg", ".jpeg") and arquivo.is_file(), "Imagem inexistente ou formato inválido")
    dados = arquivo.read_bytes()
    exigir(0 < len(dados) <= 30 * 1024 * 1024, "Tamanho de imagem inválido")
    sha = hashlib.sha256(dados).hexdigest()
    return arquivo, dados, sha


def com_hash(p, valor):
    item = deepcopy(p)
    link = item["object_story_spec"].get("link_data")
    exigir(link and not ({"child_attachments", "picture", "image_hash"} & link.keys()),
           "Para imagem local use link_data simples sem image_hash ou picture")
    link["image_hash"] = valor
    return item


def ler(api, p):
    expert = contexto(p)
    cid, sid = map(identificador, (p["campanha_id"], p["conjunto_id"]))
    c = api.get(cid, fields=pub.CAMPOS+",lifetime_budget")
    s = api.get(sid, fields=pub.CONJUNTO+",lifetime_budget")
    for obj, chave, nome in ((c, cid, p["campanha"]), (s, sid, p["conjunto"])):
        exigir(obj["id"] == chave and obj["name"] == nome and "act_"+obj["account_id"] == p["conta"]
               and obj["status"] in ("ACTIVE", "PAUSED"), "Destino divergente")
    exigir(s["campaign_id"] == cid and f'[{p["lancamento"]}]' in c["name"], "Vínculo divergente")
    exigir(pub.horario(s["end_time"]) > datetime.now(pub.BR), "Conjunto encerrado")
    if "object_story_spec" in p:
        item = com_hash(p, "sha256:" + ler_imagem(p)[2]) if "imagem" in p else p
        cr = modelo_peca(item)
    else:
        exigir("imagem" not in p, "Imagem local exige object_story_spec")
        cr = api.get(identificador(p["creative_id"]), fields=pub.CRIATIVO)
        pub.validar_criativo(p, cr, expert, existente=True)
    oss = cr["object_story_spec"]
    if s["optimization_goal"] == "THRUPLAY" or s.get("destination_type") == "ON_VIDEO":
        exigir(oss.get("video_data"), "Conjunto exclusivo de vídeo")
    if s.get("destination_type") == "WEBSITE":
        exigir(p.get("url"), "LP obrigatória")
    ads = sorted(api.anuncios(sid, campos="id,name,status,creative{id}"), key=lambda a: a["id"])
    exigir(all(a["name"].strip().casefold() != p["anuncio"].strip().casefold()
               and a["creative"]["id"] != cr["id"] for a in ads), "Nome ou criativo já existe no conjunto")
    if "anterior_id" in p:
        anterior = identificador(p["anterior_id"])
        exigir(any(a["id"] == anterior for a in ads), "Anúncio anterior fora do conjunto")
    return c, s, cr, ads


def executar(api, plano, confirmar=None):
    exigir(not ({"status", "daily_budget", "lifetime_budget", "ativar"} & plano.keys()),
           "Ativação e verba exigem fluxo separado")
    itens = plano["anuncios"]
    exigir(isinstance(itens, list) and itens, "Lista vazia")
    exigir(len(itens) == 1 or plano.get("revisao_piloto", "").strip(), "Revise o piloto antes do lote")
    bases = []
    vistos = set()
    for p in itens:
        exigir(not ({"status", "daily_budget", "lifetime_budget", "ativar"} & p.keys()),
               "Este plano só adiciona anúncios pausados")
        c, s, cr, ads = ler(api, p)
        for campo, valor in (("anuncio", p["anuncio"]), ("creative_id", p.get("creative_id", assinatura(cr)))):
            chave = (s["id"], campo, valor.strip().casefold())
            exigir(chave not in vistos, "Duplicata no lote")
            vistos.add(chave)
        bases.append((c, s, cr, ads))
        print("Adicionar PAUSED", p["conta"], c["name"], c["id"], c["objective"], s["name"], s["id"],
              s["optimization_goal"], p["anuncio"], p.get("creative_id", "CRIAR"), p.get("imagem", ""), p.get("url") or p["post_testado"],
              "Preservar anterior", p.get("anterior_id"), cr["object_story_spec"] if "object_story_spec" in p else "")
    chave = assinatura(["anuncios", plano, pub_estavel(bases)])
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação use --confirmar", chave)
        return
    exigir(confirmar == chave, "Prévia alterada")
    criados = {}
    for p, (c, s, cr, ads) in zip(itens, bases):
        sid = s["id"]
        anteriores = criados.setdefault(sid, [])
        esperado = sorted(ads + anteriores, key=lambda a: a["id"])
        exigir(pub_estavel(ler(api, p)) == pub_estavel((c, s, cr, esperado)), "Conjunto mudou durante o lote")
        expert = contexto(p)
        if "object_story_spec" in p:
            item = p
            if "imagem" in p:
                arquivo, dados, sha = ler_imagem(p)
                exigir("sha256:" + sha == cr["object_story_spec"]["link_data"]["image_hash"], "Arquivo mudou")
                item = com_hash(p, subir(api, p, arquivo, dados))
            cr = criar_peca(api, item)
            p = dict(p, creative_id=cr["id"])
            p.pop("object_story_spec")
            p.pop("imagem", None)
            exigir(pub_estavel(ler(api, p)) == pub_estavel((c, s, cr, esperado)), "Destino ou criativo mudou antes do anúncio")
        aid = api._criar_anuncio_pausado(p["conta"], sid, p["anuncio"], cr["id"], expert)
        print("Anúncio", aid, "conjunto", sid, flush=True)
        pub.conferir_anuncio(api, p, sid, aid, expert)
        anteriores.append(dict(id=aid, name=p["anuncio"], status="PAUSED", creative={"id": cr["id"]}))
    print("Anúncios conferidos. Nenhuma ativação ou troca de verba.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plano", type=Path)
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--criativo", action="store_true")
    modo.add_argument("--imagem", action="store_true")
    modo.add_argument("--video", action="store_true")
    parser.add_argument("--confirmar")
    args = parser.parse_args()
    try:
        plano = json.loads(args.plano.read_text(encoding="utf-8-sig"))
        (preparar if args.criativo else enviar_imagem if args.imagem else enviar_video if args.video else executar)(Meta(), plano, args.confirmar)
    except Exception as exc:
        print("Interrompido. Reconcilie IDs antes de repetir.",
              str(exc) if type(exc) is ValueError else type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
