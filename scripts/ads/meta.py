"""Operações no Meta (Marketing API) com os padrões da casa embutidos.

Regras que este módulo garante sozinho (ver MANUAL_OPERACAO_ADS.md):
- erro de API vira exceção com o código, o subcode e a explicação conhecida — nada de seguir com resultado vazio;
- todo campo dict/lista do payload é serializado com json.dumps (erro genérico 1815166 quando não é);
- alterar targeting = ler inteiro, mudar, devolver inteiro e reler depois de alguns segundos;
- anúncio novo sai sempre com o pixel no tracking_specs, mesmo reaproveitando creative_id;
- criativo novo sai sempre com a UTM padrão em url_tags;
- status e data de fim mudam nos 3 níveis (campanha, conjunto, anúncio) e são conferidos.

Uso típico:
    from scripts.ads.meta import Meta
    m = Meta()
    m.adicionar_exclusao("120248104350210014", "120253693257560754", "[Site] Cadastrados ...")
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
import unicodedata
from pathlib import Path
from typing import Any, Callable, Iterable

from src.constants import prefixo_produto

import requests
from dotenv import load_dotenv

from scripts.ads import padroes as P
from src.landing_pages import links_do_criativo  # noqa: F401 — reexportado (testes e auditoria)

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def _http(metodo: str, url: str, tentativas: int = 3, **kw) -> requests.Response:
    """Nova tentativa só para queda de conexão/timeout (a API às vezes fecha a conexão no meio de um lote).
    Erro de API (4xx/5xx com corpo) volta na hora para quem chamou — esse não se repete."""
    for n in range(1, tentativas + 1):
        try:
            return requests.request(metodo, url, **kw)
        except (requests.ConnectionError, requests.Timeout):
            if n == tentativas:
                raise
            time.sleep(5 * n)

# Subcodes que já custaram tempo — a exceção traz a explicação junto. Tabela completa no manual.
ERROS_META = {
    1815166: "payload com dict/lista sem json.dumps (object_story_spec, asset_feed_spec, targeting...)",
    1359207: "público de outra conta não compartilhado — compartilhar_publico() antes",
    1870227: "targeting sem targeting_automation.advantage_audience",
    3858634: "geo BR sem regional_regulated_categories/identities (padroes.REGULACAO_BR)",
    1885650: f"verba abaixo do mínimo do CBO (~R$ {P.META_CBO_MINIMO:.0f}/dia)",
    1885154: "ad set de engajamento sem destination_type=ON_VIDEO / promoted_object",
    1487664: "vídeo feed+story: use call_to_action_types (plural) + ad_formats AUTOMATIC_FORMAT",
    2446386: "Imagem não encontrada (miniatura): subir a imagem em adimages e usar thumbnail_hash, não o picture temporário do vídeo",
    1885873: "campanha de engajamento/ThruPlay: feed+story exige ad_formats SINGLE_VIDEO (asset_feed_por_posicionamento(formato=...))",
    1487390: "criativo por posicionamento: falta optimization_type PLACEMENT ou labels em bodies/link_urls",
    1487057: "start_time de ad set que já começou não muda — recriar o ad set",
    1634011: "chave do pixel no tracking_specs é fb_pixel (com underscore)",
    1815045: "conta sem acesso ao pixel (Felipe Nova não acessa o 608 — usar o 990)",
    1815573: "AdCreative imutável. Use scripts.ads.editar no ID do anúncio após prévia",
    1713216: "vídeo sem post de Página — usar o vídeo publicado (page token) no público de engajamento",
    1870049: "público de % de vídeo usa o formato de regra antigo (lista plana)",
    1870053: "público WEBSITE não leva subtype — a rule com event_sources já define",
}


class MetaErro(RuntimeError):
    def __init__(self, caminho: str, erro: dict):
        self.code = erro.get("code")
        self.subcode = erro.get("error_subcode")
        self.mensagem = erro.get("error_user_msg") or erro.get("message")
        dica = ERROS_META.get(self.subcode, "")
        super().__init__(f"Meta {caminho}: code={self.code} subcode={self.subcode} — {self.mensagem}"
                         + (f"\n  → {dica}" if dica else ""))


def _serializar(dados: dict) -> dict:
    """Form-encoded do requests faz str(dict) (aspas simples) — serializa tudo que não é escalar."""
    return {k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
            for k, v in dados.items() if v is not None}


class Meta:
    def __init__(self, token: str | None = None, versao: str = P.GRAPH_VERSAO):
        self.token = token or os.environ["META_ACCESS_TOKEN"]
        self.base = f"https://graph.facebook.com/{versao}"

    # ------------------------------------------------------------------ transporte
    def _consulta(self, url, params):
        return _http("GET", url, params=params, timeout=90).json()

    def get(self, caminho: str, **params) -> dict:
        r = self._consulta(f"{self.base}/{caminho.lstrip('/')}",
                           {"access_token": self.token, **_serializar(params)})
        if "error" in r:
            raise MetaErro(caminho, r["error"])
        return r

    def listar(self, caminho: str, **params) -> list[dict]:
        params.setdefault("limit", 100)
        url, qs, out = f"{self.base}/{caminho.lstrip('/')}", {"access_token": self.token, **_serializar(params)}, []
        while url:
            r = self._consulta(url, qs)
            qs = None
            if "error" in r:
                raise MetaErro(caminho, r["error"])
            out += r.get("data", [])
            url = r.get("paging", {}).get("next")
        return out

    def post(self, caminho: str, **dados) -> dict:
        if "creative" in dados and caminho.strip("/").isdigit():
            raise ValueError("Use scripts.ads.editar")
        if dados.get("status") in ("DELETED", "ARCHIVED") or ("name" in dados and caminho.strip("/").isdigit()):
            raise ValueError("Use scripts.ads.manutencao")
        if ({"daily_budget", "lifetime_budget"} & dados.keys() or dados.get("status") == "ACTIVE"
                or caminho.rstrip("/").split("/")[-1] in {"ads", "campaigns", "adsets", "copies"}):
            raise ValueError("Use scripts.ads.publicacao ou scripts.ajustar_verba_lista")
        return self._enviar(caminho, **dados)

    def subir_imagem(self, conta: str, arquivo, *, dados=None) -> str:
        """Envia um PNG/JPG para a biblioteca de imagens da conta (adimages) e devolve o image_hash."""
        arquivo = Path(arquivo)
        if arquivo.suffix.lower() not in (".png", ".jpg", ".jpeg") or not arquivo.is_file():
            raise ValueError("Informe um arquivo PNG ou JPG existente")
        # Timeout de escrita é ambíguo: sem nova tentativa; a imagem é idempotente por conteúdo (mesmo hash).
        r = _http("POST", f"{self.base}/{conta}/adimages", tentativas=1, data={"access_token": self.token},
                  files={"filename": (arquivo.name, dados if dados is not None else arquivo.read_bytes())}, timeout=180).json()
        if "error" in r:
            raise MetaErro(f"{conta}/adimages", r["error"])
        imagens = list((r.get("images") or {}).values())
        if len(imagens) != 1 or not imagens[0].get("hash"):
            raise RuntimeError("Resposta inesperada do adimages")
        return imagens[0]["hash"]

    def subir_video(self, conta: str, arquivo, nome: str, *, parte: int = 8 * 1024 * 1024) -> str:
        """Envia um MP4/MOV em partes à biblioteca de vídeos da conta (advideos) e devolve o video_id.

        Fluxo start/transfer/finish. Cada parte é um POST; erro de uma parte interrompe sem repetir
        (confira o ID antes de tentar de novo)."""
        arquivo = Path(arquivo)
        if arquivo.suffix.lower() not in (".mp4", ".mov") or not arquivo.is_file():
            raise ValueError("Informe um arquivo MP4 ou MOV existente")
        tamanho = arquivo.stat().st_size
        r = self._enviar(f"{conta}/advideos", upload_phase="start", file_size=tamanho)
        sessao, vid = r["upload_session_id"], r["video_id"]
        ini, fim = int(r["start_offset"]), int(r["end_offset"])
        with open(arquivo, "rb") as f:
            while ini < tamanho:
                f.seek(ini)
                pedaco = f.read(min(fim - ini, parte))
                resp = _http("POST", f"{self.base}/{conta}/advideos", tentativas=1, timeout=600,
                             data={"access_token": self.token, "upload_phase": "transfer",
                                   "upload_session_id": sessao, "start_offset": ini},
                             files={"video_file_chunk": (arquivo.name, pedaco)}).json()
                if "error" in resp:
                    raise MetaErro(f"{conta}/advideos", resp["error"])
                ini, fim = int(resp["start_offset"]), int(resp["end_offset"])
        fim_r = self._enviar(f"{conta}/advideos", upload_phase="finish", upload_session_id=sessao, title=nome)
        if not fim_r.get("success"):
            raise RuntimeError("Upload de vídeo não confirmado")
        return vid

    def _enviar(self, caminho, **dados):
        # Um timeout de escrita é ambíguo. Não repetir a criação ou o ajuste.
        r = _http("POST", f"{self.base}/{caminho.lstrip('/')}", tentativas=1,
                          data={"access_token": self.token, **_serializar(dados)}, timeout=180).json()
        if "error" in r:
            raise MetaErro(caminho, r["error"])
        return r

    # ------------------------------------------------------------------ consultas
    def campanhas(self, conta: str, *contem: str, campos: str = "id,name,effective_status,daily_budget,stop_time") -> list[dict]:
        filtro = [{"field": "name", "operator": "CONTAIN", "value": c} for c in contem]
        return self.listar(f"{conta}/campaigns", fields=campos, filtering=filtro)

    def adsets(self, campanha_id: str, campos: str = "id,name,effective_status,status,end_time,targeting") -> list[dict]:
        return self.listar(f"{campanha_id}/adsets", fields=campos)

    def anuncios(self, pai_id: str, campos: str = "id,name,status,effective_status,tracking_specs,"
                                                 "creative{id,url_tags,object_story_spec,asset_feed_spec}") -> list[dict]:
        return self.listar(f"{pai_id}/ads", fields=campos)

    # ------------------------------------------------------------------ targeting
    def alterar_targeting(self, adset_id: str, mudanca: Callable[[dict], None], esperar: float = 8) -> dict:
        """Lê o targeting inteiro, aplica `mudanca` (edita o dict no lugar), devolve inteiro e confere.

        Update de targeting SUBSTITUI o objeto todo — nunca mandar só o campo novo. A releitura espera
        alguns segundos: logo após o POST o Meta devolve o valor antigo. Retorna o targeting relido.
        """
        antes = self.get(adset_id, fields="targeting")["targeting"]
        novo = json.loads(json.dumps(antes))
        mudanca(novo)
        self.post(adset_id, targeting=novo)
        time.sleep(esperar)
        depois = self.get(adset_id, fields="targeting")["targeting"]
        # O Meta acrescenta targeting_relaxation_types ao gravar — não é perda de dado.
        ignorar = {"targeting_relaxation_types"}
        faltando = [k for k in novo if k not in ignorar and k not in depois]
        if faltando:
            raise RuntimeError(f"{adset_id}: targeting relido sem {faltando} — conferir antes de seguir")
        return depois

    def adicionar_exclusao(self, adset_id: str, audience_id: str, nome: str = "") -> bool:
        """Acrescenta um público à exclusão. Retorna False se já estava."""
        atual = self.get(adset_id, fields="targeting")["targeting"].get("excluded_custom_audiences", [])
        if any(a["id"] == audience_id for a in atual):
            return False

        def _mudar(t: dict) -> None:
            t.setdefault("excluded_custom_audiences", []).append({"id": audience_id, "name": nome})

        depois = self.alterar_targeting(adset_id, _mudar)
        if audience_id not in [a["id"] for a in depois.get("excluded_custom_audiences", [])]:
            raise RuntimeError(f"{adset_id}: exclusão {audience_id} não aparece na releitura")
        return True

    # ------------------------------------------------------------------ status, verba, datas
    def definir_status(self, campanha_id: str, status: str) -> dict:
        """ACTIVE/PAUSED na campanha, em todos os conjuntos e em todos os anúncios (status não cascateia)."""
        if status != "PAUSED":
            raise ValueError("Ativação exige revisão via scripts.ads.publicacao")
        self.post(campanha_id, status=status)
        adsets = self.listar(f"{campanha_id}/adsets", fields="id")
        for a in adsets:
            self.post(a["id"], status=status)
        ads = self.listar(f"{campanha_id}/ads", fields="id")
        for a in ads:
            self.post(a["id"], status=status)
        time.sleep(5)
        errados = [x["id"] for x in self.listar(f"{campanha_id}/adsets", fields="id,status") + self.listar(
            f"{campanha_id}/ads", fields="id,status") if x["status"] != status]
        if self.get(campanha_id, fields="status")["status"] != status or errados:
            raise RuntimeError(f"{campanha_id}: status {status} não aplicou em {errados or 'campanha'}")
        return {"conjuntos": len(adsets), "anuncios": len(ads)}

    def ler_verba(self, plano, alvo):
        conta = str(plano.get("conta", ""))
        if not re.fullmatch(r"act_[0-9]+", conta) or alvo < round(P.META_CBO_MINIMO * 100):
            raise ValueError("Conta Meta ausente ou CBO abaixo do mínimo")
        r = self.get(plano["id"], fields="id,name,account_id,daily_budget,status")
        if (r["id"] != plano["id"] or "act_" + r["account_id"] != conta or r["name"] != plano["nome"]
                or r["status"] not in ("ACTIVE", "PAUSED") or not int(r.get("daily_budget") or 0)):
            raise ValueError("Identidade ou CBO da campanha Meta divergente")
        if plano.get("status", r["status"]) != r["status"]:
            raise ValueError("Status Meta mudou")
        plano["status"] = r["status"]
        return int(r["daily_budget"])

    def definir_verba_diaria(self, campanha_id, reais, *, plano, antes):
        from scripts.ads.verba import centavos
        alvo = centavos(reais)
        if (campanha_id != plano["id"] or alvo != centavos(plano["valor"])
                or self.ler_verba(plano, alvo) != antes):
            raise ValueError("Base Meta alterada. Refaça a prévia.")
        self._enviar(campanha_id, daily_budget=str(alvo))
        time.sleep(4)
        if self.ler_verba(plano, alvo) != alvo:
            raise RuntimeError("Meta não confirmou a verba")

    def definir_fim(self, campanha_id: str, fim_iso: str) -> int:
        """Fim da campanha (stop_time) e de todos os conjuntos (end_time) — o que vale para entrega é o do
        conjunto. `fim_iso` no formato 2026-10-10T18:00:00-0300. Retorna quantos conjuntos mudaram."""
        self.post(campanha_id, stop_time=fim_iso)
        adsets = self.listar(f"{campanha_id}/adsets", fields="id")
        for a in adsets:
            self.post(a["id"], end_time=fim_iso)
        time.sleep(5)
        alvo = fim_iso[:16]
        errados = [a["id"] for a in self.listar(f"{campanha_id}/adsets", fields="id,end_time")
                   if not (a.get("end_time") or "").startswith(alvo)]
        if errados:
            raise RuntimeError(f"{campanha_id}: end_time não aplicou em {errados}")
        return len(adsets)

    # ------------------------------------------------------------------ públicos
    def compartilhar_publico(self, audience_id: str, contas: Iterable[str]) -> None:
        """Público de outra conta não é compartilhado automaticamente (subcode 1359207)."""
        ids = [c.replace("act_", "") for c in contas]
        self.post(f"{audience_id}/adaccounts", adaccounts=ids)

    def ids_video_campanha(self, campanha_id: str) -> dict[str, str]:
        """IDs que um público de vídeo precisa ter para contar as views dos anúncios da campanha: {id: anúncio}.
        Anúncio de imagem/carrossel não entra. Ver `ids_video_do_criativo`."""
        out: dict[str, str] = {}
        for a in self.listar(f"{campanha_id}/ads", fields="id,name,creative{video_id,effective_instagram_media_id,"
                                                           "asset_feed_spec{videos}}"):
            for i in ids_video_do_criativo(a.get("creative") or {}):
                out.setdefault(i, a["name"])
        return out

    def criar_publico_video(self, conta: str, nome: str, ids: Iterable[str], percentual: int, dias: int,
                            descricao: str = "") -> str:
        """Público de engajamento de vídeo (viu 25/50/75%) já com a regra plana (manual 4.1.6)."""
        r = self.post(f"{conta}/customaudiences", name=nome, subtype="ENGAGEMENT", retention_days=dias,
                      rule=regra_video(ids, evento_video(percentual)), prefill=True, description=descricao or None)
        return r["id"]

    def acrescentar_videos_publico(self, audience_id: str, ids: Iterable[str], esperar: float = 5) -> list[str]:
        """Acrescenta na regra de um público de vídeo os IDs que faltam, mantendo os que já estão (editar no
        lugar, nunca criar cópia). Mantém o evento (percentual) do público. Relê e confere. Devolve os acrescentados."""
        atual = json.loads(self.get(audience_id, fields="rule")["rule"])
        if not isinstance(atual, list) or not atual:
            raise ValueError(f"{audience_id}: regra não é a lista plana de vídeo — conferir à mão")
        eventos = {x["event_name"] for x in atual}
        if len(eventos) != 1:
            raise ValueError(f"{audience_id}: regra com mais de um evento {sorted(eventos)} — conferir à mão")
        novos = ids_que_faltam(atual, ids)
        if not novos:
            return []
        ja = [str(x["object_id"]) for x in atual]
        self.post(audience_id, rule=regra_video(ja + novos, eventos.pop()))
        time.sleep(esperar)
        sobra = ids_que_faltam(json.loads(self.get(audience_id, fields="rule")["rule"]), novos)
        if sobra:
            raise RuntimeError(f"{audience_id}: depois de gravar ainda faltam {sobra}")
        return novos

    def substituir_membros(self, audience_id: str, pessoas: list[dict]) -> int:
        """Troca TODOS os membros de um público de lista (usersreplace). `pessoas`: dicts com
        email, phone, first_name, last_name (o que tiver). Hash SHA-256 feito aqui. Retorna recebidos."""
        linhas = [linha_hash(p) for p in pessoas]
        sessao = random.randint(10**9, 10**10)
        recebidos = 0
        lotes = [linhas[i:i + 10000] for i in range(0, len(linhas), 10000)] or [[]]
        for n, lote in enumerate(lotes, 1):
            r = self.post(f"{audience_id}/usersreplace",
                          session={"session_id": sessao, "batch_seq": n, "last_batch_flag": n == len(lotes),
                                   "estimated_num_total": len(linhas)},
                          payload={"schema": ["EMAIL", "PHONE", "FN", "LN", "COUNTRY"], "data": lote})
            if r.get("num_invalid_entries"):
                raise RuntimeError(f"{audience_id}: {r['num_invalid_entries']} inválidos — {r.get('invalid_entry_samples')}")
            recebidos = r.get("num_received", recebidos)  # vem acumulado, não somar entre lotes
        return recebidos

    def adicionar_membros(self, audience_id: str, pessoas: list[dict]) -> int:
        """Acrescenta membros sem tirar ninguém (POST /users) — para lista que só cresce, como a de
        cadastrados do lançamento. Mesmo formato e hash de `substituir_membros`. Retorna recebidos."""
        linhas = [linha_hash(p) for p in pessoas]
        recebidos = 0
        for i in range(0, len(linhas), 10000):
            r = self.post(f"{audience_id}/users",
                          payload={"schema": ["EMAIL", "PHONE", "FN", "LN", "COUNTRY"], "data": linhas[i:i + 10000]})
            if r.get("num_invalid_entries"):
                raise RuntimeError(f"{audience_id}: {r['num_invalid_entries']} inválidos — {r.get('invalid_entry_samples')}")
            recebidos += int(r.get("num_received", 0))
        return recebidos

    # ------------------------------------------------------------------ criação
    def criar_criativo(self, conta: str, nome: str, expert: str, *, asset_feed_spec: dict | None = None,
                       object_story_spec: dict | None = None) -> str:
        """Criativo com página/Instagram do expert e a UTM padrão em url_tags (nunca no link)."""
        e = P.META_EXPERTS[expert]
        oss = {"page_id": e["page_id"], "instagram_user_id": e["instagram_user_id"], **(object_story_spec or {})}
        for link in links_do_criativo({"object_story_spec": oss, "asset_feed_spec": asset_feed_spec or {}}):
            if "utm_" in link:
                raise ValueError(f"link com UTM colada ({link}) — a UTM vai em url_tags")
        r = self.post(f"{conta}/adcreatives", name=nome, object_story_spec=oss,
                      asset_feed_spec=asset_feed_spec, url_tags=P.UTM_META)
        return r["id"]

    def _criar_anuncio_pausado(self, conta: str, adset_id: str, nome: str, creative_id: str, expert: str,
                      status: str = "PAUSED") -> str:
        """Anúncio com o pixel do expert no tracking_specs — obrigatório mesmo reaproveitando creative_id."""
        pixel = P.META_EXPERTS[expert]["pixel_id"]
        if status != "PAUSED":
            raise ValueError("Anúncio novo deve sair pausado")
        r = self._enviar(f"{conta}/ads", name=nome, adset_id=adset_id, status=status,
                      creative={"creative_id": creative_id},
                      tracking_specs=[{"action.type": ["offsite_conversion"], "fb_pixel": [pixel]}])
        return r["id"]

    def garantir_pixel(self, ad_id: str, pixel_id: str) -> bool:
        """Põe o pixel no tracking_specs de um anúncio já criado (mantém os specs que já existem).
        Retorna False se já estava. Caso típico: anúncio replicado reaproveitando creative_id."""
        specs = self.get(ad_id, fields="tracking_specs").get("tracking_specs", [])
        if any(pixel_id in [str(x) for x in (s_.get("fb_pixel") or [])] for s_ in specs):
            return False
        self.post(ad_id, tracking_specs=specs + [{"action.type": ["offsite_conversion"], "fb_pixel": [pixel_id]}])
        time.sleep(3)
        lidos = self.get(ad_id, fields="tracking_specs").get("tracking_specs", [])
        if not any(pixel_id in [str(x) for x in (s_.get("fb_pixel") or [])] for s_ in lidos):
            raise RuntimeError(f"{ad_id}: pixel {pixel_id} não aparece na releitura")
        return True

    def conferir_anuncios(self, pai_id: str, expert: str) -> list[str]:
        """Pixel no tracking_specs, UTM em url_tags e link limpo em todos os anúncios de uma campanha/conjunto."""
        return problemas_anuncios(self.anuncios(pai_id), P.META_EXPERTS[expert]["pixel_id"])


# ---------------------------------------------------------------------------- funções puras (testadas)
def _norm_nome(v: str) -> str:
    v = unicodedata.normalize("NFKD", v or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", v)


def _sha(v: str) -> str:
    return hashlib.sha256(v.encode("utf-8")).hexdigest() if v else ""


def telefone_e164(v: Any) -> str:
    """'(11) 98888-7777' / '11988887777' / '5511988887777' / 11988887777.0 → '5511988887777'."""
    d = re.sub(r"\D", "", str(v or "").split(".")[0] if isinstance(v, float) else str(v or ""))
    if not d:
        return ""
    return d if d.startswith("55") and len(d) >= 12 else "55" + d


def linha_hash(p: dict) -> list[str]:
    """Linha no schema EMAIL, PHONE, FN, LN, COUNTRY — normalizado como o Meta pede, com SHA-256."""
    return [_sha((p.get("email") or "").strip().lower()), _sha(telefone_e164(p.get("phone"))),
            _sha(_norm_nome(p.get("first_name", ""))), _sha(_norm_nome(p.get("last_name", ""))), _sha("br")]


def asset_feed_por_posicionamento(tipo: str, feed_id: str, story_id: str, texto: str, link: str,
                                  titulo: str = "", descricao: str = "", cta: str = "LEARN_MORE",
                                  formato: str = "AUTOMATIC_FORMAT") -> dict:
    """Um anúncio com mídia diferente no feed e no story/reels — a estrutura que funciona (itens 79 e
    memória de feed+story). `tipo`: 'video' (ids de vídeo) ou 'image' (image_hash).
    `formato`: campanha de engajamento/ThruPlay exige "SINGLE_VIDEO" — com AUTOMATIC_FORMAT o anúncio é
    recusado (subcode 1885873; BV-26 item 144, PES-NOV-26 item 31)."""
    assert tipo in ("video", "image")
    midia, rotulo = ("videos", "video_label") if tipo == "video" else ("images", "image_label")
    chave = "video_id" if tipo == "video" else "hash"
    spec = {
        midia: [{chave: story_id, "adlabels": [{"name": "midia_story"}]},
                {chave: feed_id, "adlabels": [{"name": "midia_feed"}]}],
        "bodies": [{"text": texto, "adlabels": [{"name": "texto_story"}, {"name": "texto_feed"}]}],
        "link_urls": [{"website_url": link, "adlabels": [{"name": "link_story"}, {"name": "link_feed"}]}],
        "call_to_action_types": [cta],
        "ad_formats": [formato],
        "optimization_type": "PLACEMENT",
        "asset_customization_rules": [
            {"customization_spec": {"age_min": 13, "age_max": 65, "publisher_platforms": ["facebook", "instagram"],
                                    "facebook_positions": ["story", "facebook_reels"],
                                    "instagram_positions": ["story", "reels"]},
             rotulo: {"name": "midia_story"}, "body_label": {"name": "texto_story"},
             "link_url_label": {"name": "link_story"}, "priority": 1},
            {"customization_spec": {"age_min": 13, "age_max": 65},
             rotulo: {"name": "midia_feed"}, "body_label": {"name": "texto_feed"},
             "link_url_label": {"name": "link_feed"}, "priority": 2},
        ],
    }
    if titulo:
        spec["titles"] = [{"text": titulo}]
    if descricao:
        spec["descriptions"] = [{"text": descricao}]
    return spec


def targeting_padrao(publico_ids: list[str], excluidos: list[str] | None = None, *, sao_paulo: bool = False,
                     reels: bool = False) -> dict:
    """Targeting da casa: 25–55, geo BR (ou estado de SP no PES), advantage_audience 0, e Story+Reels
    quando a campanha é de reels."""
    t = {"age_min": P.IDADE_MIN, "age_max": P.IDADE_MAX,
         "geo_locations": P.GEO_SAO_PAULO if sao_paulo else P.GEO_BRASIL,
         "custom_audiences": [{"id": i} for i in publico_ids],
         "excluded_custom_audiences": [{"id": i} for i in (excluidos or [])],
         "targeting_automation": {"advantage_audience": 0}}
    if reels:
        t.update(P.POSICOES_REELS)
    return t


def ids_video_do_criativo(creative: dict) -> list[str]:
    """IDs de um anúncio de vídeo que entram na regra de um público de vídeo (manual 4.1.6):
    - `video_id` e `asset_feed_spec.videos[].video_id`: cópia do vídeo na Página (views no Facebook);
    - `effective_instagram_media_id`: mídia de anúncio no Instagram (views no Instagram). Em anúncio feito com
      post do Instagram é um ID próprio (media_product_type AD), diferente do reel de origem.
    O reel orgânico (`source_instagram_media_id`) fica fora: a lista mede o que a verba comprou.
    Sem vídeo (imagem, carrossel) devolve [] — a mídia do Instagram de um estático não é vídeo."""
    vids = [str(creative["video_id"])] if creative.get("video_id") else []
    vids += [str(v["video_id"]) for v in (creative.get("asset_feed_spec") or {}).get("videos") or [] if v.get("video_id")]
    if not vids:
        return []
    if creative.get("effective_instagram_media_id"):
        vids.append(str(creative["effective_instagram_media_id"]))
    return list(dict.fromkeys(vids))


def evento_video(percentual: int) -> str:
    """Só os percentuais já usados na casa (25/50/75); outro evento, conferir o nome na API antes de acrescentar."""
    if percentual not in (25, 50, 75):
        raise ValueError(f"percentual de vídeo não usado na casa: {percentual}")
    return f"video_view_{percentual}_percent"


def regra_video(ids: Iterable[str], evento: str) -> list[dict]:
    """Regra plana do público de vídeo. `object_id` como número: com texto a interface não abre para editar."""
    return [{"event_name": evento, "object_id": int(i)} for i in dict.fromkeys(str(i) for i in ids)]


def ids_que_faltam(regra: list[dict], ids: Iterable[str]) -> list[str]:
    ja = {str(x.get("object_id")) for x in regra}
    return [i for i in dict.fromkeys(str(i) for i in ids) if i not in ja]


def regra_site_por_url(pixel_ids: list[str], url_contem: list[str], dias: int = 180) -> dict:
    """Regra de público de site (visitou URL) no formato que o editor do Gerenciador abre.

    A forma "natural" pela API — filter {operator: or, filters: [urls]} — funciona, mas a interface responde
    "regra criada por API… sintaxe que não aceitamos" e não deixa editar. O editor grava sempre um AND com o
    grupo OR das URLs + um filtro de URL vazio; repetir isso mantém o público editável à mão (BV-26, item 191).
    Vários pixels entram como várias `event_sources` — a conta dona do público precisa ter acesso a todos."""
    return {"inclusions": {"operator": "or", "rules": [{
        "event_sources": [{"type": "pixel", "id": int(p)} for p in pixel_ids],
        "retention_seconds": dias * 86400,
        "filter": {"operator": "and", "filters": [
            {"operator": "or", "filters": [{"field": "url", "operator": "i_contains", "value": u} for u in url_contem]},
            {"field": "url", "operator": "i_contains", "value": ""}]},
        "template": "VISITORS_BY_URL"}]}}


def problemas_anuncios(ads: list[dict], pixel_id: str) -> list[str]:
    """Checklist de anúncio: pixel no tracking_specs, url_tags = UTM padrão, link sem UTM colada."""
    out = []
    for ad in ads:
        nome = ad.get("name", ad.get("id"))
        pixels = [str(p) for s in ad.get("tracking_specs", []) for p in (s.get("fb_pixel") or [])]
        if pixel_id not in pixels:
            out.append(f"{nome}: sem o pixel {pixel_id} no tracking_specs")
        cr = ad.get("creative") or {}
        if cr and cr.get("url_tags") != P.UTM_META:
            out.append(f"{nome}: url_tags diferente da UTM padrão ({(cr.get('url_tags') or 'vazio')[:40]})")
        for link in links_do_criativo(cr):
            if "utm_" in link:
                out.append(f"{nome}: UTM colada no link {link[:60]}")
    return out


def problemas_adset(adset: dict, nome_campanha: str) -> list[str]:
    """Checklist de conjunto: idade 25–55, advantage declarado, data de fim, e Reels sem Feed."""
    t, nome, out = adset.get("targeting") or {}, adset.get("name", adset.get("id")), []
    if (t.get("age_min"), t.get("age_max")) != (P.IDADE_MIN, P.IDADE_MAX):
        out.append(f"{nome}: idade {t.get('age_min')}–{t.get('age_max')} (padrão {P.IDADE_MIN}–{P.IDADE_MAX})")
    if "targeting_automation" not in t:
        out.append(f"{nome}: sem targeting_automation.advantage_audience")
    if not adset.get("end_time"):
        out.append(f"{nome}: sem data de fim (end_time)")
    if "reels" in nome_campanha.lower():
        pos = set(t.get("facebook_positions", [])) | set(t.get("instagram_positions", []))
        if not t.get("facebook_positions") or pos - {"story", "facebook_reels", "reels"}:
            out.append(f"{nome}: campanha de reels com posicionamento {sorted(pos) or 'automático'} (só Story+Reels)")
    return out


def expert_do_nome(nome: str) -> str | None:
    """Tag de expert (Blacks) ou, sem ela, o prefixo do código do lançamento ([PES-NOV-26] → ivan)."""
    n = nome.lower()
    tag = next((e for e in P.EXPERTS if f"[{e}]" in n), None)
    if tag:
        return tag
    m = re.search(r"\[(PI|PES|PBB|PBC)-[A-Z]{3}-\d{2}\]", nome.upper())
    return P.EXPERT_POR_PREFIXO[prefixo_produto(m.group(1))] if m else None  # PBC (Projeto Bancário) = PBB
