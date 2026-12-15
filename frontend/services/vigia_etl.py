"""
frontend/services/vigia_etl.py — avisa quando o ETL para.

POR QUE MORA NO SITE, E NÃO NO ETL. Se o ETL parou, ele não consegue avisar que
parou. O site é outro serviço no EasyPanel e fica de pé sozinho, então é ele
quem vigia: a cada `INTERVALO_MIN` lê o `etl_runs` (cada carga do ETL grava ali
fonte, horário e status) e o histórico de UTM.

POR QUE IMPORTA MAIS DO QUE "DADO ATRASADO". Desde 07/10/26 o histórico de UTM
por lançamento (`lead_utm_lancamento`) só registra o que o ETL vê. ETL parado
por dias = cadastros desses dias sem histórico — e a perda é silenciosa. A faixa
antiga da tela só aparecia depois de 25h e só para quem abrisse o site; o canal
de alerta do próprio ETL (`ERROR_WEBHOOK_URL`) estava vazio. Ninguém era avisado.

DOIS TIPOS DE PROBLEMA:
  1. **ETL parado** — uma fonte crítica sem carga OK além do limite dela.
  2. **Histórico não grava** — o Active Campaign carrega, mas o histórico não
     é escrito. Foi exatamente o estado de 07/10/26: o site foi atualizado e o
     serviço do ETL ficou com o código antigo, sobrescrevendo a `leads` sem
     gravar o histórico.

MENSAGEM: Google Chat, no mesmo espaço do alerta de orçamento (`GCHAT_WEBHOOK_URL`,
espaço "Orçamento"); o Slack fechou em 01/12/26 e só fica como reserva se a
variável do Chat estiver vazia. Emoji vai em Unicode: o código `:warning:` do
Slack aparece como texto cru no Chat. Uma mensagem
quando o problema aparece, lembrete a cada `LEMBRETE_H` enquanto durar, e uma
quando normaliza. O estado fica em memória: depois de um restart do site, no
máximo uma mensagem repetida — aceitável, e evita criar tabela só pra isso.

Só leitura no banco. Nada de DDL aqui (lição de 07/10/26: DDL no caminho de
leitura pega lock exclusivo a cada chamada).
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import text

from logger import get_logger

logger = get_logger("frontend")

INTERVALO_MIN = 15
LEMBRETE_H = 6
ATRASO_INICIAL_MIN = 5  # o boot do site é pesado; a primeira checagem espera

# Limite por fonte = ~4x a cadência real (medida em 07/10/26 no etl_runs):
# Meta e Google carregam a cada 30 min, o Active Campaign a cada 60 min.
LIMITES_H: dict[str, float] = {
    "meta_ads": 2.0,
    "google_ads": 2.0,
    "tiktok_ads": 2.0,   # ciclo rápido, como Meta/Google (desde 13/11/26)
    "active_campaign": 3.0,
}
NOMES: dict[str, str] = {
    "meta_ads": "Meta Ads",
    "google_ads": "Google Ads",
    "tiktok_ads": "TikTok Ads",
    "active_campaign": "Active Campaign",
}
HISTORICO = "historico_utm"
# Mesma regex do trigger (etl/historico_utm_trigger.REGEX_CODIGO): código de lançamento dentro da utm_campaign.
REGEX_CODIGO_UTM = r"\y(?:(?:PBB|PBC|PES|PI)-\w{3}|BV)-\d{2}\y"

# Debriefing: o aquecimento regrava o snapshot a cada ~30 min e o ETL avisa a cada hora. Mais que isso sem
# renovar um lançamento ATIVO = o servidor não está conseguindo gravar (ver ULTIMA_FALHA em debriefing_build).
SNAPSHOT_LIMITE_H = 3.0

_TZ = ZoneInfo("America/Sao_Paulo")

# Estado em memória, lido pelo _base_ctx para a faixa da tela.
ESTADO: dict = {"problemas": [], "checado_em": None, "desde": None, "avisado_em": None}


def _local(dt: datetime | None) -> str:
    if dt is None:
        return "nunca"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_TZ).strftime("%d/%m %H:%M")


def _ha(agora: datetime, dt: datetime) -> str:
    horas = (agora - dt).total_seconds() / 3600
    return f"{horas:.0f}h" if horas >= 1 else f"{horas * 60:.0f} min"


def avaliar(ultimas_ok: dict[str, datetime | None],
            historico_ultimo: datetime | None,
            agora: datetime,
            snapshots: dict[str, datetime | None] | None = None,
            falhas: dict[str, dict] | None = None,
            leads_sem_historico: int | None = None) -> list[dict]:
    """Regra pura: o que está errado agora. Sem banco, para dar pra testar.

    `ultimas_ok`: fonte → horário da última carga OK (UTC), ou None.
    `historico_ultimo`: última escrita do ETL no histórico de UTM, ou None
    quando a tabela não existe (aí a checagem do histórico não se aplica).
    `snapshots`: lançamento ativo → quando o snapshot do debriefing foi calculado pela última vez;
    `falhas`: lançamento → último motivo registrado pelo aquecimento (debriefing_build.ULTIMA_FALHA).
    `leads_sem_historico`: cadastros novos (UTM de lançamento) que ficaram sem linha no histórico. Desde 08/10/26 o
    histórico é gravado por trigger e só age quando há contato novo ou UTM trocada: sem cadastro novo ele
    fica parado de forma normal (madrugada, fim da captação). 0 = não é problema; None = não medido (regra antiga).
    """
    problemas: list[dict] = []
    for fonte, limite in LIMITES_H.items():
        ultima = ultimas_ok.get(fonte)
        if ultima is None or agora - ultima > timedelta(hours=limite):
            problemas.append({
                "tipo": "etl_parado",
                "fonte": fonte,
                "texto": (f"{NOMES[fonte]} sem carga desde {_local(ultima)}"
                          + (f" (há {_ha(agora, ultima)})" if ultima else "")),
            })

    ac = ultimas_ok.get("active_campaign")
    ac_ok = ac is not None and agora - ac <= timedelta(hours=LIMITES_H["active_campaign"])
    if ac_ok and historico_ultimo is not None and leads_sem_historico != 0:
        # O histórico é gravado na mesma passada do AC, antes da `leads`. Se o
        # AC carregou e o histórico ficou para trás mais que o limite do AC, o
        # ETL está rodando sem gravar — código antigo no serviço ou gancho
        # falhando.
        if ac - historico_ultimo > timedelta(hours=LIMITES_H["active_campaign"]):
            problemas.append({
                "tipo": "historico_parado",
                "fonte": HISTORICO,
                "texto": (f"o Active Campaign carregou às {_local(ac)}, mas o histórico de UTM "
                          f"não é gravado desde {_local(historico_ultimo)}"
                          + (f" e há {leads_sem_historico} cadastro(s) novo(s) sem histórico" if leads_sem_historico else "")
                          + " — o serviço do ETL está com a versão atual?"),
            })

    for codigo, calculado in (snapshots or {}).items():
        if calculado is None:
            continue   # sem snapshot ainda: a página calcula ao vivo, não há número velho a denunciar
        if calculado.tzinfo is None:
            calculado = calculado.replace(tzinfo=timezone.utc)
        if agora - calculado > timedelta(hours=SNAPSHOT_LIMITE_H):
            f = (falhas or {}).get(codigo)
            if f and f.get("blocos"):
                det = f.get("detalhes") or {}
                blocos = ", ".join(f"{b} [{det[b]}]" if b in det else b for b in f["blocos"])
                motivo = f"o aquecimento falhou nos blocos {blocos} (última tentativa {_local(f['quando'])})"
            elif f and f.get("erro"):
                motivo = f"o aquecimento deu erro: {f['erro']} (última tentativa {_local(f['quando'])})"
            else:
                motivo = "o aquecimento não registrou falha — o lançamento pode não estar sendo aquecido"
            problemas.append({
                "tipo": "snapshot_velho",
                "fonte": codigo,
                "texto": f"o debriefing de {codigo} mostra dados de {_local(calculado)} (há {_ha(agora, calculado)}); {motivo}",
            })
    return problemas


def _snapshots_ativos() -> dict[str, datetime | None]:
    """Quando o snapshot de cada lançamento que o aquecimento deveria manter quente foi calculado."""
    from frontend.core import get_launches  # noqa: PLC0415
    from frontend.db import _get_engine  # noqa: PLC0415
    from frontend.services.prewarm import select_launches_to_warm  # noqa: PLC0415

    codigos = [l.code for l in select_launches_to_warm(get_launches())]
    if not codigos:
        return {}
    with _get_engine().connect() as conn:
        achados = dict(conn.execute(text(
            "SELECT lancamento_codigo, computed_at FROM debriefing_snapshot WHERE lancamento_codigo = ANY(:c)"
        ), {"c": codigos}).fetchall())
    return {c: achados.get(c) for c in codigos}


def _ler_estado_banco() -> tuple[dict[str, datetime | None], datetime | None, int | None]:
    from frontend.db import _get_engine  # noqa: PLC0415

    ultimas: dict[str, datetime | None] = {f: None for f in LIMITES_H}
    historico: datetime | None = None
    sem_historico: int | None = None
    with _get_engine().connect() as conn:
        for fonte, quando in conn.execute(text("""
            SELECT source, max(finished_at) FROM etl_runs
            WHERE status = 'ok' AND source = ANY(:fontes)
            GROUP BY source
        """), {"fontes": list(LIMITES_H)}).fetchall():
            if quando is not None and quando.tzinfo is None:
                quando = quando.replace(tzinfo=timezone.utc)
            ultimas[fonte] = quando
    try:
        with _get_engine().connect() as conn:
            # ORDER BY ... LIMIT 1, não max(): é a forma que usa o índice
            # idx_lead_utm_lancamento_visto (0,1 s contra 3,5 s, medido).
            historico = conn.execute(text("""
                SELECT ultimo_visto_em FROM lead_utm_lancamento
                WHERE origem <> 'seed_leads'
                ORDER BY ultimo_visto_em DESC LIMIT 1
            """)).scalar()
    except Exception as e:
        if "does not exist" not in str(e):
            raise
        historico = None  # tabela ainda não existe: a checagem não se aplica
    if historico is not None:
        try:
            with _get_engine().connect() as conn:
                # Cadastro novo com UTM de lançamento depois da última escrita do histórico e sem linha dele (a
                # linha do trigger tem ultimo_visto_em >= created_at). Sem isso, "histórico parado" confunde
                # silêncio de cadastros (madrugada, captação encerrada) com falha de gravação.
                sem_historico = int(conn.execute(text("""
                    SELECT count(*) FROM leads l
                    WHERE l.created_at > :desde
                      AND l.utm_campaign ~* :rx
                      AND NOT EXISTS (SELECT 1 FROM lead_utm_lancamento h
                                      WHERE h.contact_id = l.id::text
                                        AND h.ultimo_visto_em >= l.created_at - interval '5 minutes')
                """), {"desde": historico - timedelta(hours=1), "rx": REGEX_CODIGO_UTM}).scalar() or 0)
        except Exception:
            logger.exception("Vigia do ETL: não consegui contar cadastros sem histórico (regra antiga vale)")
            sem_historico = None
    return ultimas, historico, sem_historico


# O Chat recusa mensagem acima de 32.000 bytes. As do vigia são curtas, mas o aviso de aquecimento carrega o texto
# do erro de cada bloco: corta com folga em vez de perder o aviso inteiro.
LIMITE_BYTES_CHAT = 30_000


def _cortar(mensagem: str, limite: int = LIMITE_BYTES_CHAT) -> str:
    dados = mensagem.encode("utf-8")
    if len(dados) <= limite:
        return mensagem
    return dados[: limite - 40].decode("utf-8", errors="ignore") + "\n… (mensagem cortada)"


def _enviar_alerta(mensagem: str) -> bool:
    """Google Chat (webhook do espaço do alerta de orçamento); Slack só se o Chat não estiver configurado."""
    import requests  # noqa: PLC0415

    webhook = os.environ.get("GCHAT_WEBHOOK_URL")
    if webhook:
        try:
            r = requests.post(webhook, json={"text": _cortar(mensagem)}, timeout=15,
                              headers={"Content-Type": "application/json; charset=UTF-8"})
            if not r.ok:
                logger.error("Vigia do ETL: Google Chat recusou a mensagem (%s): %s", r.status_code, r.text[:300])
            return r.ok
        except Exception:
            logger.exception("Vigia do ETL: falha ao enviar para o Google Chat")
            return False

    token = os.environ.get("SLACK_BOT_TOKEN")
    canal = os.environ.get("SLACK_BUDGET_CHANNEL")
    if not token or not canal:
        logger.warning("Vigia do ETL: GCHAT_WEBHOOK_URL ausente neste serviço — o alerta só aparece na tela.")
        return False
    try:
        r = requests.post(
            "https://slack.com/api/chat.postMessage",
            headers={"Authorization": f"Bearer {token}"},
            json={"channel": canal, "text": mensagem},
            timeout=15,
        )
        ok = r.ok and r.json().get("ok", False)
        if not ok:
            logger.error("Vigia do ETL: Slack recusou a mensagem: %s", r.text[:300])
        return ok
    except Exception:
        logger.exception("Vigia do ETL: falha ao enviar para o Slack")
        return False


# Aviso IMEDIATO de falha do aquecimento do debriefing (não espera as 3 h do vigia): no máximo um por lançamento a cada
# AVISO_FALHA_INTERVALO_H. Foi o que faltou em 23/10/26: a BV-26 ficou dias sem renovar e ninguém sabia o motivo.
AVISO_FALHA_INTERVALO_H = 2.0
_ULTIMO_AVISO_FALHA: dict[str, datetime] = {}


def avisar_falha_aquecimento(codigo: str, blocos: list[str], detalhes: dict[str, str] | None = None,
                             agora: datetime | None = None) -> bool:
    """Manda ao Google Chat os blocos que falharam no aquecimento de `codigo` e o texto do erro. True se enviou."""
    agora = agora or datetime.now(timezone.utc)
    ultimo = _ULTIMO_AVISO_FALHA.get(codigo)
    if ultimo is not None and agora - ultimo < timedelta(hours=AVISO_FALHA_INTERVALO_H):
        return False
    det = detalhes or {}
    linhas = [f"⚠️ *Aquecimento do debriefing falhou — {codigo}*"]
    linhas += [f"• {b}" + (f" — {det[b]}" if b in det else "") for b in blocos]
    linhas.append("O snapshot anterior foi mantido (a página mostra o último número bom). `?ao_vivo=1` na URL do debriefing calcula ao vivo.")
    _ULTIMO_AVISO_FALHA[codigo] = agora   # marca mesmo se o Chat recusar: evita martelar a API a cada ciclo
    return _enviar_alerta(chr(10).join(linhas))


def _mensagem_problema(problemas: list[dict], lembrete: bool) -> str:
    so_snapshot = all(p["tipo"] == "snapshot_velho" for p in problemas)
    if so_snapshot:
        cab = "⚠️ *Debriefing desatualizado — Brabo Analytics*" if not lembrete             else "⚠️ *Lembrete: debriefing continua desatualizado — Brabo Analytics*"
    else:
        cab = "🚨 *ETL parado — Brabo Analytics*" if not lembrete             else "🚨 *Lembrete: o ETL continua parado — Brabo Analytics*"
    linhas = [cab] + [f"• {p['texto']}" for p in problemas]
    if any(p["tipo"] != "snapshot_velho" for p in problemas):
        linhas.append("Enquanto isso, as páginas não atualizam e o histórico de UTM não registra "
                      "os cadastros novos — quem trocar de lançamento nesse intervalo perde a linha.")
    if any(p["tipo"] == "snapshot_velho" for p in problemas):
        linhas.append("O número na tela é o do último snapshot bom; o cálculo ao vivo costuma estar certo "
                      "(`?ao_vivo=1` na URL do debriefing força o cálculo ao vivo).")
    return chr(10).join(linhas)


def checar_e_avisar(agora: datetime | None = None) -> list[dict]:
    """Uma rodada do vigia. Devolve os problemas encontrados."""
    agora = agora or datetime.now(timezone.utc)
    ultimas, historico, sem_historico = _ler_estado_banco()
    try:
        from frontend.services.debriefing_build import ULTIMA_FALHA  # noqa: PLC0415
        problemas = avaliar(ultimas, historico, agora, _snapshots_ativos(), ULTIMA_FALHA, leads_sem_historico=sem_historico)
    except Exception:
        logger.exception("Vigia: checagem do snapshot do debriefing falhou; seguindo só com o ETL")
        problemas = avaliar(ultimas, historico, agora, leads_sem_historico=sem_historico)
    tinha = bool(ESTADO["problemas"])

    if problemas and not tinha:
        ESTADO["desde"] = agora
        if _enviar_alerta(_mensagem_problema(problemas, lembrete=False)):
            ESTADO["avisado_em"] = agora
        logger.error("Vigia do ETL: %s", "; ".join(p["texto"] for p in problemas))
    elif problemas and tinha:
        ultimo_aviso = ESTADO["avisado_em"] or ESTADO["desde"]
        if ultimo_aviso is None or agora - ultimo_aviso >= timedelta(hours=LEMBRETE_H):
            if _enviar_alerta(_mensagem_problema(problemas, lembrete=True)):
                ESTADO["avisado_em"] = agora
    elif not problemas and tinha:
        _enviar_alerta("✅ *ETL normalizado — Brabo Analytics*\n"
                      "Todas as fontes voltaram a carregar e o histórico de UTM está sendo gravado.")
        ESTADO["desde"] = None
        ESTADO["avisado_em"] = None
        logger.info("Vigia do ETL: normalizado.")

    ESTADO["problemas"] = problemas
    ESTADO["checado_em"] = agora
    return problemas


async def _laco() -> None:
    await asyncio.sleep(ATRASO_INICIAL_MIN * 60)
    while True:
        try:
            await asyncio.to_thread(checar_e_avisar)
        except Exception:
            logger.exception("Vigia do ETL: rodada falhou")
        await asyncio.sleep(INTERVALO_MIN * 60)


_TAREFA: asyncio.Task | None = None


def agendar_vigia() -> None:
    """Chamado no startup do site. Uma tarefa só por processo."""
    global _TAREFA
    if _TAREFA is not None and not _TAREFA.done():
        return
    _TAREFA = asyncio.create_task(_laco())
    logger.info("Vigia do ETL agendado: a cada %d min (primeira em %d min).",
                INTERVALO_MIN, ATRASO_INICIAL_MIN)
