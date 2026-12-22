"""Replicar anúncios revisados do 00 em destinos explícitos, sempre pausados."""
import argparse
import json
import re
import time
from collections import defaultdict
from pathlib import Path

import requests

from scripts.ads import meta, publicacao as pub, versoes as v
from scripts.ads.publicacao import exigir, identificador, assinatura

CAMPOS = pub.ANUNCIO + ",ad_review_feedback"
PROIBIDOS = {"status", "daily_budget", "lifetime_budget", "ativar", "object_story_spec",
             "imagem", "anterior_id"}


class Cota(RuntimeError):
    pass


class MetaReplicacao(meta.Meta):
    """Usa os cabeçalhos das próprias leituras. Nunca repete um POST."""

    def _consulta(self, url, params):
        resp = meta._http("GET", url, params=params, timeout=90, tentativas=1)
        if resp.status_code == 429:
            raise Cota("limite da Meta")
        if resp.status_code >= 500:
            raise requests.ConnectionError()
        dados = resp.json()
        erro = dados.get("error")
        if erro and erro.get("code") in (4, 17, 32, 613, 80004):
            raise Cota("limite da Meta")
        if erro:
            raise meta.MetaErro("leitura", erro)
        resp.raise_for_status()
        cabecalho = resp.headers.get("x-app-usage")
        if not cabecalho:
            # Algumas respostas não trazem a cota. Consulte sem repetir a operação.
            consulta = meta._http("GET", f"{self.base}/me", params={"access_token": self.token,
                                  "fields": "id"}, timeout=30, tentativas=1)
            cabecalho = consulta.headers.get("x-app-usage") if consulta.ok else None
        try:
            uso = json.loads(cabecalho or "{}")["call_count"]
            if type(uso) not in (float, int) or not 0 <= uso <= 100:
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise Cota("cota indisponível") from None
        if uso >= 60:
            raise Cota(f"cota em {uso}%")
        return dados


def consultar(ler):
    """Recomeça somente a leitura, inclusive o destino completo após uma espera."""
    for tentativa in range(13):
        try:
            return ler()
        except Cota as erro:
            exigir(tentativa < 12, f"{erro}. Espera encerrada, retome com nova prévia.")
            print(erro, "Aguardando 5 minutos.", flush=True)
            time.sleep(300)
        except (requests.ConnectionError, requests.Timeout):
            exigir(tentativa < 2, "Falha de rede nas leituras. Retome com nova prévia.")
            time.sleep(5 * (tentativa + 1))


def codigo(nome):
    m = re.match(r"^AD([0-9]+)\b", nome.strip(), re.I)
    return int(m[1]) if m else None


def localizar(ads, p, sid):
    nome, cr = p["anuncio"], p["creative_id"]
    encontrados = [a for a in ads if codigo(a["name"]) == codigo(nome) or a["creative"]["id"] == cr]
    if not encontrados:
        return None
    exigir(len(encontrados) == 1 and encontrados[0]["name"] == nome
           and encontrados[0]["creative"]["id"] == cr, f"Conflito no conjunto {sid} para {nome} / {cr}")
    a = encontrados[0]
    aid = identificador(a["id"])
    pub.validar_anuncio_lido(a, p, sid, aid, v.contexto(p), (aid,) if a["status"] == "ACTIVE" else ())
    return aid


def destino(api, p):
    c, s = v.destino(api, p)
    ads = sorted(api.anuncios(p["conjunto_id"], campos=CAMPOS), key=lambda a: a["id"])
    return c, s, ads


def inventario(api, grupo):
    p = grupo[0]
    origem = p["origem_id"]
    piloto = api.get(origem, fields="id,account_id,campaign_id,name,status")
    exigir(piloto["id"] == origem and piloto["campaign_id"] == p["campanha_id"]
           and "act_" + piloto["account_id"] == p["conta"] and piloto["status"] in ("ACTIVE", "PAUSED")
           and re.match(r"^00\b", piloto["name"]), "Origem deve ser o 00 da mesma campanha")
    modelo = api.anuncios(origem, campos=CAMPOS)
    fontes = []
    for item in grupo:
        aid = localizar(modelo, item, origem)
        exigir(aid, f"Anúncio ausente no 00: {item['anuncio']}")
        fontes.append(aid)
    c, s, ads = destino(api, p)
    return c, s, fontes, ads


def agrupar(plano):
    exigir(set(plano) == {"revisao_piloto", "anuncios"} and isinstance(plano["revisao_piloto"], str)
           and plano["revisao_piloto"].strip(), "Informe anúncios e revisão do piloto")
    exigir(isinstance(plano["anuncios"], list) and plano["anuncios"], "Lista vazia")
    grupos, vistos = defaultdict(list), set()
    for p in plano["anuncios"]:
        exigir(not PROIBIDOS.intersection(p), "Apenas replicação de criativos existentes")
        v.contexto(p)
        sid, origem, cr = (identificador(p[k]) for k in ("conjunto_id", "origem_id", "creative_id"))
        identificador(p["campanha_id"])
        exigir(sid != origem, "Destino igual à origem")
        for chave in ((sid, "ad", codigo(p["anuncio"])), (sid, "cr", cr)):
            exigir(chave not in vistos, f"Duplicata no plano para {sid}")
            vistos.add(chave)
        if grupos[sid]:
            exigir(all(p[k] == grupos[sid][0][k] for k in
                       ("origem_id", "campanha_id", "campanha", "conjunto", "lancamento", "conta")),
                   "Destinos inconsistentes")
        grupos[sid].append(p)
    return grupos


def resumir(ads):
    return [(a["id"], a["name"], a["status"], a["creative"]["id"]) for a in ads]


def executar(api, plano, confirmar=None):
    grupos = agrupar(plano)
    api._memo_versoes = {}
    try:
        return _replicar(api, plano, grupos, confirmar)
    finally:
        api._memo_versoes = None


def _replicar(api, plano, grupos, confirmar):
    bases, feitos, pecas = {}, {}, []
    for sid, grupo in grupos.items():
        c, s, fontes, ads = consultar(lambda: inventario(api, grupo))
        bases[sid] = (c, s, fontes, resumir(ads))
        for p in grupo:
            aid = localizar(ads, p, sid)
            if aid:
                feitos[sid, p["creative_id"]] = aid
            # A correspondência exata já foi conferida, preserve os outros anúncios.
            base = c, s, [a for a in ads if a["id"] != aid]
            cr = consultar(lambda: v.ler(api, p, base=base))[2]
            pecas.append(assinatura(v.pub_estavel(cr)))
            print(p["campanha"], p["campanha_id"], p["origem_id"], "->", s["name"], sid,
                  p["anuncio"], p["creative_id"], "preservar " + aid if aid else "criar PAUSED")
    chave = assinatura(v.pub_estavel([plano, bases, pecas]))
    total = len(pecas)
    print("Previstos", total, "existentes", len(feitos), "faltam", total - len(feitos))
    if confirmar is None:
        print("Prévia sem escrita. Após aprovação use --confirmar", chave)
        return chave
    exigir(chave == confirmar, "Prévia alterada. Confira os IDs e os faltantes.")
    novos = set()
    for sid, grupo in grupos.items():
        c, s, fontes, esperado = bases[sid]
        primeiro = True
        for p in grupo:
            k = sid, p["creative_id"]
            if k in feitos:
                continue
            if primeiro:
                atual, alvo, origem, ads = consultar(lambda: inventario(api, grupo))
                exigir(origem == fontes, "Piloto alterado")
                primeiro = False
            else:
                atual, alvo, ads = consultar(lambda: destino(api, p))
            exigir((atual, alvo, resumir(ads)) == (c, s, esperado),
                   f"Base alterada antes do envio ao conjunto {sid}")
            v.ler(api, p, base=(atual, alvo, ads))
            expert = v.contexto(p)
            print("Enviando", sid, p["anuncio"], k[1], flush=True)
            try:
                aid = api._criar_anuncio_pausado(p["conta"], sid, p["anuncio"], k[1], expert)
            except (requests.ConnectionError, requests.Timeout):
                # Um POST pode ter sido aceito. Só retome se o ID novo for inequívoco.
                depois = consultar(lambda: destino(api, p))[2]
                aid = localizar(depois, p, sid)
                exigir(aid, f"Envio incerto no conjunto {sid}. Reconcilie antes de repetir.")
                print("Recuperado por ID", aid, flush=True)
            print("Criado", aid, "no conjunto", sid, flush=True)
            consultar(lambda: pub.conferir_anuncio(api, p, sid, aid, expert))
            feitos[k] = aid
            novos.add(aid)
            esperado.append((aid, p["anuncio"], "PAUSED", k[1]))
            esperado.sort()
    for sid, grupo in grupos.items():
        c, s, fontes, ads = consultar(lambda: inventario(api, grupo))
        exigir((c, s, fontes, resumir(ads)) == bases[sid], f"Confira alterações no conjunto {sid}")
        for p in grupo:
            exigir(localizar(ads, p, sid) == feitos[sid, p["creative_id"]], f"Confira o conjunto {sid}")
        print("Conferido", sid, len(grupo), "anúncios do plano")
    print("Conferidos", total, "criados PAUSED", len(novos), "preservados", total - len(novos))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plano", type=Path)
    parser.add_argument("--confirmar")
    args = parser.parse_args()
    try:
        plano = json.loads(args.plano.read_text(encoding="utf-8-sig"))
        executar(MetaReplicacao(), plano, args.confirmar)
    except Exception as exc:
        detalhe = str(exc) if type(exc) is ValueError else type(exc).__name__
        if isinstance(exc, meta.MetaErro):
            detalhe = f"Meta {exc.code} / {exc.subcode}"
        print("Interrompido.", detalhe, "Confira IDs e envios incertos antes de nova prévia.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
