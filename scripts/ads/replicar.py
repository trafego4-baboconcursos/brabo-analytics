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
            # Evite uma sondagem extra por campo quando a plataforma omite o cabeçalho.
            if time.monotonic() < getattr(self, "_cota_valida_ate", 0):
                return dados
            cabecalho = self._sondar()
        uso = self._uso(cabecalho)
        if uso >= 80:
            # Preserve a resposta pronta. Durante a espera consulte somente a cota.
            for _ in range(12):
                print(f"cota em {uso}%. Aguardando 5 minutos.", flush=True)
                time.sleep(300)
                uso = self._uso(self._sondar())
                if uso < 80:
                    break
            else:
                raise ValueError("Espera encerrada. Retome com nova prévia.")
        self._cota_valida_ate = time.monotonic() + 30
        return dados

    def _sondar(self):
        consulta = meta._http("GET", f"{self.base}/me", params={"access_token": self.token,
                              "fields": "id"}, timeout=30, tentativas=1)
        return consulta.headers.get("x-app-usage") if consulta.ok else None

    @staticmethod
    def _uso(cabecalho):
        try:
            uso = json.loads(cabecalho or "{}")["call_count"]
            if type(uso) not in (float, int) or not 0 <= uso <= 100:
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise Cota("cota indisponível") from None
        return uso


def consultar(ler):
    """Repetição limitada a leituras. Nunca reenvia um POST."""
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


def conjunto(api, sid, *, origem=False):
    """Uma leitura por conjunto. Se a expansão vier paginada, nunca use só a primeira página."""
    campos = "id,account_id,campaign_id,name,status" if origem else (
        pub.CONJUNTO + ",lifetime_budget,campaign{" + pub.CAMPOS + ",lifetime_budget}")
    anuncio = CAMPOS
    if origem:
        anuncio = CAMPOS.replace("creative{id}", "creative{" + pub.CRIATIVO + "}")
    try:
        obj = dict(api.get(sid, fields=campos + ",ads.limit(100){" + anuncio + "}"))
    except meta.MetaErro as erro:
        if erro.code not in (1, 100):
            raise
        # Alguns objetos recusam expansão. A alternativa continua por conjunto.
        obj = dict(api.get(sid, fields=campos.split(",campaign{")[0]))
        anuncio = CAMPOS
    pagina = obj.pop("ads", None)
    if pagina is None or pagina.get("paging", {}).get("next"):
        ads = api.anuncios(sid, campos=anuncio)
    else:
        exigir(isinstance(pagina.get("data"), list), f"Inventário incompleto no conjunto {sid}")
        ads = pagina["data"]
    return obj, sorted(ads, key=lambda a: a["id"])


def destino(api, p):
    s, ads = conjunto(api, p["conjunto_id"])
    c = s.pop("campaign", None)
    if c is None:
        c = api.get(p["campanha_id"], fields=pub.CAMPOS + ",lifetime_budget")
    return c, s, ads


def inventario(api, grupo, origens):
    p = grupo[0]
    origem = p["origem_id"]
    if origem not in origens:
        origens[origem] = consultar(lambda: conjunto(api, origem, origem=True))
        for ad in origens[origem][1]:
            cr = ad["creative"]
            if cr.get("object_story_spec") and cr.get("account_id"):
                api._memo_versoes.setdefault(("criativo", cr["id"]), cr)
    piloto, modelo = origens[origem]
    exigir(piloto["id"] == origem and piloto["campaign_id"] == p["campanha_id"]
           and "act_" + piloto["account_id"] == p["conta"] and piloto["status"] in ("ACTIVE", "PAUSED")
           and re.match(r"^00\b", piloto["name"]), "Origem deve ser o 00 da mesma campanha")
    fontes = []
    for item in grupo:
        aid = localizar(modelo, item, origem)
        exigir(aid, f"Anúncio ausente no 00: {item['anuncio']}")
        fontes.append(aid)
    c, s, ads = consultar(lambda: destino(api, p))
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


def carregar_videos(api, grupo):
    """Carrega metadados em lote apenas para vídeos copiados com IDs diferentes."""
    cache = api._memo_versoes
    ids = set()
    for p in grupo:
        if "video_posicionamentos" not in p:
            continue
        cr = cache.get(("criativo", p["creative_id"]), {})
        videos = (cr.get("asset_feed_spec") or {}).get("videos", [])
        if not videos:
            continue
        origem = {identificador(p["video_posicionamentos"][k]) for k in ("feed_id", "story_id")}
        reais = {identificador(v["video_id"]) for v in videos}
        ids.update(origem ^ reais)
    faltam = sorted(i for i in ids if ("formato_video", i) not in cache)
    for inicio in range(0, len(faltam), 20):
        lote = faltam[inicio:inicio + 20]
        dados = consultar(lambda: api.get("", ids=",".join(lote), fields="id,length,format"))
        for vid in lote:
            exigir(dados.get(vid, {}).get("id") == vid, f"Metadados ausentes para o vídeo {vid}")
            cache["formato_video", vid] = dados[vid]


def _replicar(api, plano, grupos, confirmar):
    bases, feitos, pecas, origens, inicio = {}, {}, [], {}, {}
    for sid, grupo in grupos.items():
        inicio[sid] = time.monotonic()
        c, s, fontes, ads = inventario(api, grupo, origens)
        bases[sid] = (c, s, fontes, resumir(ads))
        carregar_videos(api, grupo)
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
        c, s, _, esperado = bases[sid]
        faltam = [p for p in grupo if (sid, p["creative_id"]) not in feitos]
        if not faltam:
            print("Conferido", sid, len(grupo), "já existentes", flush=True)
            continue
        # Após espera pela cota, o inventário de um destino pendente pode estar antigo.
        if time.monotonic() - inicio[sid] >= 300:
            atual, alvo, ads = consultar(lambda: destino(api, grupo[0]))
            exigir((atual, alvo, resumir(ads)) == (c, s, esperado),
                   f"Base alterada durante espera, conjunto {sid}")
        print("Enviando conjunto", sid, len(faltam), "anúncios", flush=True)
        for p in faltam:
            cr = p["creative_id"]
            try:
                aid = identificador(api._criar_anuncio_pausado(
                    p["conta"], sid, p["anuncio"], cr, v.contexto(p)))
            except (requests.ConnectionError, requests.Timeout):
                # Única exceção à conferência em lote: POST sem resposta. Nunca repita.
                atual, alvo, depois = consultar(lambda: destino(api, p))
                aid = localizar(depois, p, sid)
                exigir(aid, f"Envio incerto no conjunto {sid}. Reconcilie antes de repetir.")
                exigir((atual, alvo, resumir([a for a in depois if a["id"] != aid])) == (c, s, esperado)
                       and next(a["status"] for a in depois if a["id"] == aid) == "PAUSED",
                       f"Base alterada durante recuperação de {sid}")
                print("Recuperado por ID", aid, flush=True)
            print("Criado", aid, "no conjunto", sid, flush=True)
            feitos[sid, cr] = aid
            novos.add(aid)
            esperado.append((aid, p["anuncio"], "PAUSED", cr))
            esperado.sort()
        atual, alvo, ads = consultar(lambda: destino(api, grupo[0]))
        exigir((atual, alvo, resumir(ads)) == (c, s, esperado),
               f"Base alterada ou lote incompleto no conjunto {sid}. Reconcilie antes de repetir.")
        for p in grupo:
            exigir(localizar(ads, p, sid) == feitos[sid, p["creative_id"]], f"Confira o conjunto {sid}")
        print("Conferido", sid, len(grupo), "anúncios do plano", flush=True)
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
