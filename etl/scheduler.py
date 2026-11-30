"""
Agendador de ETL — executa as rotinas via APScheduler.
Mantém o banco de dados do Supabase atualizado com duas cargas:
- a cada 30 min, janela móvel de 3 dias (hoje e os 2 anteriores) para conversões;
- 1x/dia (3h40), janela profunda de 18 dias para capturar restatements
  retroativos das plataformas (gasto corrigido dias depois pelo Meta/Google).

Uso:
    python etl/scheduler.py
"""
# Anotações preguiçosas: o container roda Python 3.10, onde a anotação é
# avaliada na definição da função. `threading.Lock` é uma FÁBRICA, não uma
# classe, então `threading.Lock | None` levanta TypeError no 3.10 e derrubou
# o scheduler em 18/09/26. No 3.14 (usado no dev) a avaliação é preguiçosa e
# o erro não aparece — por isso o teste local passou.
from __future__ import annotations

import sys
import subprocess
import os
import threading
import logging
from functools import partial
from logging.handlers import RotatingFileHandler
from datetime import datetime, timedelta, timezone
from pathlib import Path
from dotenv import load_dotenv
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_MISSED

from budget_alert import rodar_alerta_orcamento, alerta_pendente
from etl_runs import encerrar_orfas, minutos_desde_ultimo_ok

BASE_DIR     = Path(__file__).parent
ORQUESTRADOR = BASE_DIR / "run_all.py"
INTERVALO_MINUTOS = 30

# Cadência por natureza do dado, medida em 18/09/26 sobre 7 dias de etl_runs.
# O ciclo único levava 19 min em média e 74 min no pior caso (247% da janela de
# 30 min). As fontes não custam o mesmo nem mudam no mesmo ritmo:
#
#   active_campaign  538s (26 falhas)   instagram  290s (0 falhas)
#   meta_ads         124s              ac_ebook    80s   whatsapp  70s
#   ac_campaigns      34s              ga4         27s
#   ac_engajamento   220s (13 campanhas do PES-SET-26)
#   google_ads        17s              sheets_contagem  9s
#
# RÁPIDAS são o que sustenta decisão de verba durante carrinho aberto: no pico
# de Captação do PES-SET-26 entravam ~R$ 1.187 de gasto a cada meia hora, e
# vocês têm regra fixa de orçamento por dia. Somam 177s — o ciclo curto passa
# de 19 min para ~3.
# LENTAS mudam devagar ou são caras: a cada meia hora entravam ~55 leads, que
# não mudam decisão nenhuma. De hora em hora, `active_campaign` (o gargalo, 45%
# do tempo e 63% das falhas) roda 24x/dia em vez de 48.
# tiktok_ads (13/11/26): 4 contas, ~20s por conta numa janela de 3 dias de folga — é gasto, entra no rápido.
FONTES_RAPIDAS = "meta_ads,google_ads,tiktok_ads,ga4,sheets_contagem"
# `youtube` só chama a API do início do evento ao fim do carrinho; fora disso
# é uma consulta ao launch_config e sai.
FONTES_LENTAS = "active_campaign,instagram,ac_ebook,ac_engajamento,whatsapp,ac_campaigns,youtube,publicos"
INTERVALO_LENTAS_MINUTOS = 60
# Fonte que decide se o ciclo lento roda já no boot (ver main()): só o Active Campaign — é o
# pesado e o que o deploy matava. As outras lentas (youtube, publicos…) acabam em segundos e
# fariam qualquer rodada recente parecer "em dia".
_FONTES_LENTAS_TUDO = ("active_campaign",)

load_dotenv(dotenv_path=BASE_DIR.parent / ".env")

# ── Logging ────────────────────────────────────────────────────────────────────
LOG_FILE = BASE_DIR / "scheduler.log"
logger = logging.getLogger("scheduler")
logger.setLevel(logging.INFO)

formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

file_handler = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding='utf-8')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# ── Lock: impede execuções sobrepostas ────────────────────────────────────────
# Um lock por cadência: com lock único, o ciclo curto seria pulado durante os
# ~17 min do ciclo longo e perderia o ganho todo. As fontes não se cruzam (APIs
# e tabelas diferentes), então rodar em paralelo é seguro — as três fontes que
# batem na mesma API do Active Campaign estão todas na cadência lenta, juntas
# no mesmo processo, então continuam serializadas entre si.
_job_lock = threading.Lock()
_job_lock_lento = threading.Lock()

# ── Circuit breaker ────────────────────────────────────────────────────────────
_FALHAS_CONSECUTIVAS: int = 0
_DESABILITADO_ATE: float = 0.0
_MAX_FALHAS: int = 5          # desabilita após 5 falhas seguidas
_PAUSA_HORAS: float = 6.0     # fica pausado por 6 horas


def enviar_alerta_webhook(mensagem: str, erro_detalhado: str = "") -> None:
    webhook_url = os.environ.get("ERROR_WEBHOOK_URL")
    if not webhook_url:
        return
    payload = {
        "content": f"🚨 **Falha no ETL - Brabo Analytics** 🚨\n\n**Mensagem:** {mensagem}",
        "embeds": [
            {
                "title": "Detalhes do Erro",
                "description": f"```\n{erro_detalhado[:1900]}\n```" if erro_detalhado else "Sem logs adicionais.",
                "color": 15158332,
            }
        ],
    }
    try:
        import requests
        r = requests.post(webhook_url, json=payload, timeout=10)
        r.raise_for_status()
        logger.info("Alerta de erro enviado via Webhook com sucesso.")
    except Exception as e:
        logger.error("Erro ao disparar webhook de alerta: %s", e)


def notificar_frontend_refresh() -> None:
    """Avisa o dashboard que o banco mudou, pra ele invalidar e re-aquecer o
    cache em memória dos lançamentos ativos (POST /api/etl/refresh). Sem
    isso, a página mostrava dado de até 1h atrás (TTL do cache) e a
    primeira pessoa a abrir depois do ETL pagava a recarga inteira."""
    token = os.environ.get("ETL_REFRESH_TOKEN", "")
    if not token:
        logger.info("ETL_REFRESH_TOKEN não definido — dashboard não será avisado (cache expira sozinho em 1h).")
        return
    base = os.environ.get("FRONTEND_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        import requests
        r = requests.post(f"{base}/api/etl/refresh", headers={"X-ETL-Token": token}, timeout=15)
        if r.ok:
            logger.info("Dashboard avisado: cache dos lançamentos ativos será re-aquecido.")
        else:
            logger.warning("Dashboard respondeu %s ao pedido de refresh: %s", r.status_code, r.text[:300])
    except Exception as e:
        logger.warning("Não foi possível avisar o dashboard (%s): %s", base, e)


def rodar_carga(dias_janela: int = 2, fontes: str | None = None,
                rotulo: str = "completo", lock: threading.Lock | None = None,
                avisar: bool = True) -> None:
    """Roda o orquestrador. `fontes` restringe a um subconjunto (`--only`).

    `avisar=False` pula o POST /api/etl/refresh: com duas cadências, avisar nas
    duas levaria a 72 invalidações de cache por dia em vez de 48, aumentando o
    egress que passamos dias reduzindo. Só o ciclo curto avisa — o dado do ciclo
    longo entra no re-aquecimento seguinte, no máximo 30 min depois.
    """
    global _FALHAS_CONSECUTIVAS, _DESABILITADO_ATE
    import time as _time

    # Circuit breaker: pula ciclos enquanto pausado após muitas falhas
    if _DESABILITADO_ATE and _time.time() < _DESABILITADO_ATE:
        restante = int((_DESABILITADO_ATE - _time.time()) / 60)
        logger.warning("ETL pausado pelo circuit breaker por mais %d min.", restante)
        return

    # Se a execução anterior ainda não terminou, pula este ciclo
    trava = lock if lock is not None else _job_lock
    if not trava.acquire(blocking=False):
        logger.warning("ETL (%s) anterior ainda em execução — ciclo ignorado para evitar sobreposição.", rotulo)
        return

    try:
        hoje  = datetime.now()
        inicio = (hoje - timedelta(days=dias_janela)).strftime("%Y-%m-%d")
        fim    = hoje.strftime("%Y-%m-%d")

        logger.info("Iniciando rodada do ETL (%s). Janela de atualização: %s até %s (%d dias)",
                    rotulo, inicio, fim, dias_janela)

        cmd = [sys.executable, str(ORQUESTRADOR), "--since", inicio, "--until", fim]
        if fontes:
            cmd += ["--only", fontes]
        # Rede de segurança externa: run_all.py agora tem timeout por fonte
        # (ver run_all.py), mas esse timeout aqui cobre qualquer coisa que
        # escape dele (hang fora de subprocess, trava no nível do Python) —
        # sem isso, um travamento aqui prende o _job_lock pra sempre e todo
        # ciclo seguinte do scheduler é pulado em silêncio (aconteceu em
        # 01/09: ~6h sem nenhuma fonte rodar até restart manual).
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=5700)

        if result.returncode == 0:
            logger.info("ETL executado com sucesso.")
            if result.stdout:
                logger.info("Saída do ETL:\n%s", result.stdout.strip())
            _FALHAS_CONSECUTIVAS = 0
            _DESABILITADO_ATE = 0.0
            if avisar:
                notificar_frontend_refresh()
        else:
            _FALHAS_CONSECUTIVAS += 1
            msg_erro = f"Erro ao executar ETL (Código de Saída: {result.returncode}) — falha {_FALHAS_CONSECUTIVAS}/{_MAX_FALHAS}"
            logger.error(msg_erro)
            if result.stderr:
                logger.error("Detalhes do erro:\n%s", result.stderr.strip())
            if _FALHAS_CONSECUTIVAS >= _MAX_FALHAS:
                _DESABILITADO_ATE = _time.time() + _PAUSA_HORAS * 3600
                msg_cb = f"Circuit breaker ativado após {_MAX_FALHAS} falhas consecutivas. ETL pausado por {_PAUSA_HORAS:.0f}h."
                logger.error(msg_cb)
                enviar_alerta_webhook(msg_cb, result.stderr or result.stdout)
            else:
                enviar_alerta_webhook(msg_erro, result.stderr or result.stdout)

    except Exception as exc:
        import traceback
        _FALHAS_CONSECUTIVAS += 1
        msg_erro = f"Falha na execução do subprocesso do ETL: {exc}"
        logger.error(msg_erro)
        enviar_alerta_webhook(msg_erro, traceback.format_exc())
    finally:
        trava.release()


def rodar_congelamento_atribuicao() -> None:
    """Congela a UTM de cada comprador dos lançamentos cuja live já começou.

    Roda em subprocesso, como o ETL: o script importa o frontend inteiro, e um
    erro lá não pode derrubar o scheduler. Monotônico — no pior caso não
    acrescenta nada.
    """
    script = BASE_DIR.parent / "scripts" / "congelar_atribuicao.py"
    logger.info("Trava da atribuição: iniciando.")
    try:
        r = subprocess.run(
            [sys.executable, str(script), "--desde-a-live"],
            capture_output=True, text=True, timeout=1800,
            cwd=str(BASE_DIR.parent),
        )
    except subprocess.TimeoutExpired:
        logger.error("Trava da atribuição: estourou 30 min e foi abortada.")
        enviar_alerta_webhook("Trava da atribuição estourou o tempo (30 min).")
        return
    if r.returncode != 0:
        logger.error("Trava da atribuição falhou (exit %s): %s", r.returncode, (r.stderr or "")[-2000:])
        enviar_alerta_webhook("Trava da atribuição falhou.", (r.stderr or "")[-1500:])
        return
    logger.info("Trava da atribuição concluída.\n%s", (r.stdout or "").strip()[-2000:])


def rodar_listas_cadastrados() -> None:
    """Atualiza no Meta e no Google a lista de cadastrados de cada lançamento em captação
    (padroes.LISTAS_CADASTRADOS), a exclusão da regra SEG-4. Subprocesso pelo mesmo motivo da trava."""
    logger.info("Listas de cadastrados: iniciando.")
    try:
        r = subprocess.run(
            [sys.executable, "-m", "scripts.ads.listas_cadastrados", "--ativos"],
            capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=1800,
            cwd=str(BASE_DIR.parent),
        )
    except subprocess.TimeoutExpired:
        logger.error("Listas de cadastrados: estourou 30 min e foi abortada.")
        enviar_alerta_webhook("Listas de cadastrados (Meta/Google) estouraram o tempo (30 min).")
        return
    if r.returncode != 0:
        logger.error("Listas de cadastrados falharam (exit %s): %s\n%s", r.returncode,
                     (r.stdout or "")[-1500:], (r.stderr or "")[-1500:])
        enviar_alerta_webhook("Listas de cadastrados (Meta/Google) falharam — a exclusão da SEG-4 parou de atualizar.",
                              ((r.stdout or "") + (r.stderr or ""))[-1500:])
        return
    logger.info("Listas de cadastrados atualizadas.\n%s", (r.stdout or "").strip()[-2000:])


def rodar_verba_diaria() -> None:
    """Verba diária das campanhas (00h05): aplica os planos config/orcamentos/*.json de hoje.

    Import tardio (um erro no módulo não derruba o scheduler no boot). Não usa o lock nem o circuit
    breaker do ETL: a verba não pode esperar uma carga de Active nem ficar pausada por falhas dela."""
    logger.info("Verba diária: iniciando.")
    try:
        from verba_diaria import aplicar_verba_do_dia
        res = aplicar_verba_do_dia()
    except Exception as exc:
        import traceback
        logger.error("Verba diária: falha inesperada: %s", exc)
        enviar_alerta_webhook("Verba diária (00h05) falhou antes de aplicar.", traceback.format_exc())
        return
    logger.info("Verba diária: planos=%s fonte=%s\n%s", res["planos"] or "nenhum para hoje", res["fonte"],
                res["saida"][-3000:])
    if res["falhas"]:
        logger.error("Verba diária com falhas: %s", res["falhas"])
        enviar_alerta_webhook("Verba diária (00h05): campanha sem aplicar. Conferir e aplicar à mão.",
                              "\n".join(res["falhas"]))


def rodar_acoes_agendadas() -> None:
    """Tique de 5 min das ações agendadas (config/acoes/*.json): pausa/ativa anúncio do Facebook (Meta) na hora
    marcada. Import tardio, sem lock nem circuit breaker do ETL, como a verba diária. Ver etl/acoes_agendadas.py."""
    try:
        from acoes_agendadas import rodar_acoes
        res = rodar_acoes()
    except Exception as exc:
        import traceback
        logger.error("Ações agendadas: falha inesperada: %s", exc)
        enviar_alerta_webhook("Ações agendadas falharam antes de executar.", traceback.format_exc())
        return
    if res["executados"]:
        logger.info("Ações agendadas: %s (fonte %s)", res["executados"], res["fonte"])
    if res["falhas"]:
        logger.error("Ações agendadas com falhas: %s", res["falhas"])
        enviar_alerta_webhook("Ação agendada não aplicou. Conferir e aplicar à mão.", "\n".join(res["falhas"]))


def _catch_up_verba() -> None:
    """Se o scheduler estava fora às 00h05 (deploy), aplica ao subir — só até 02h, para um restart no meio do
    dia não desfazer ajuste manual de verba."""
    agora = datetime.now(timezone(timedelta(hours=-3)))
    if (agora.hour, agora.minute) >= (0, 5) and agora.hour < 2:
        logger.info("Verba diária: subida entre 00h05 e 02h — aplicando o plano do dia.")
        rodar_verba_diaria()


_ALERTAS_CHAT: dict[str, float] = {}


def rodar_chat_ao_vivo() -> None:
    """Tique de 1 min da captura do chat das aulas (etl/youtube_live_chat.py).

    Em processo, não em subprocesso: o estado da live (página do chat,
    contagem por minuto) precisa sobreviver de um minuto para o outro. Import
    tardio para que um erro nele não derrube o scheduler no boot (ver o
    apagão de 17/09 em tests/test_imports.py). Cada falha alerta no máximo
    1x/hora — com tique por minuto, alertar sempre seria 60 mensagens.
    """
    import time as _time
    try:
        from youtube_live_chat import tick
        erros = tick()
    except Exception as exc:
        erros = [f"captura do chat: {exc}"]
    for erro in erros:
        logger.warning("YouTube ao vivo: %s", erro)
        chave = erro[:80]
        if _time.time() - _ALERTAS_CHAT.get(chave, 0.0) > 3600:
            _ALERTAS_CHAT[chave] = _time.time()
            enviar_alerta_webhook("Captura do chat da aula ao vivo falhou", erro)


_ALERTAS_FRESCOR: dict[str, float] = {}


def rodar_frescor_hotmart() -> None:
    """Vigia a carga da Hotmart (conta Aprovasim e conta Brabo Editora): alerta se a última venda ficou velha
    demais — 3 h com carrinho aberto, 25 h fora dele (etl/monitor_frescor_hotmart.py). 1 alerta a cada 3 h por
    tabela. Import tardio: um erro no módulo não derruba o scheduler no boot."""
    import time as _time
    try:
        from monitor_frescor_hotmart import checar
        linhas = checar()
    except Exception as exc:
        logger.warning("Frescor da Hotmart: não consegui checar — %s", exc)
        return
    for r in linhas:
        if not r["atrasada"]:
            continue
        chave = r["tabela"]
        if _time.time() - _ALERTAS_FRESCOR.get(chave, 0.0) < 3 * 3600:
            continue
        _ALERTAS_FRESCOR[chave] = _time.time()
        quando = "nenhuma venda encontrada" if r["horas"] is None else f"última venda há {r['horas']} h ({r['ultima_venda']})"
        enviar_alerta_webhook(
            f"Carga da Hotmart parada — conta {r['conta']}",
            f"{r['tabela']}: {quando}; vendas nas últimas 24 h: {r['vendas_24h']}; "
            f"carrinho {'aberto' if r['carrinho_aberto'] else 'fechado'}. A carga é externa (webhook do Mateus).")


def _on_job_event(event) -> None:
    """Callback do APScheduler para erros e jobs perdidos (misfire)."""
    if event.code == EVENT_JOB_MISSED:
        logger.warning("Job ETL perdeu o horário agendado (misfire); será executado na próxima janela.")
    elif event.code == EVENT_JOB_ERROR:
        logger.error("APScheduler reportou erro no job ETL: %s", event.exception)
        enviar_alerta_webhook("APScheduler reportou erro inesperado no job ETL.", str(event.exception))


def main() -> None:
    logger.info("=====================================================")
    logger.info("  Agendador de ETL Iniciado — Brabo Analytics")
    logger.info("  Frequência: a cada %d minuto(s)", INTERVALO_MINUTOS)
    logger.info("  Log file: %s", LOG_FILE.as_posix())
    logger.info("=====================================================")

    # Deploy mata o container no meio da rodada e a linha fica 'running' para sempre.
    # No boot nenhuma rodada deste processo existe: o que está 'running' é de processo morto.
    n_orfas = encerrar_orfas()
    if n_orfas:
        logger.warning("Boot: %d rodada(s) órfã(s) do etl_runs marcada(s) como erro (reinício do scheduler)", n_orfas)

    # Ciclo lento no boot só se a última rodada ok já tem mais de 1 h. Todo deploy reinicia o
    # scheduler; rodar o Active (~20 min, até 45 em captura pesada) a cada reinício o deixava
    # sempre sendo morto pelo deploy seguinte e sem terminar (visto em 05/11/26: leads 5,7 h
    # atrasados). Dentro da janela, o cron do minuto :20 cobre.
    _min_ok = minutos_desde_ultimo_ok(_FONTES_LENTAS_TUDO)
    _lento_agora = _min_ok is None or _min_ok > INTERVALO_LENTAS_MINUTOS
    logger.info("Boot: último Active ok há %s min -> ciclo lento imediato: %s",
                "?" if _min_ok is None else f"{_min_ok:.0f}", "sim" if _lento_agora else "não")

    scheduler = BlockingScheduler(timezone="America/Sao_Paulo")
    scheduler.add_listener(_on_job_event, EVENT_JOB_ERROR | EVENT_JOB_MISSED)

    # coalesce=True: se perdeu N disparos enquanto ocupado, executa apenas 1 ao desbloquear
    # misfire_grace_time=300: tolera até 5 min de atraso antes de marcar como misfire
    # Ciclo curto: só o que sustenta decisão de verba (ver FONTES_RAPIDAS).
    # É o único que avisa o dashboard — ver rodar_carga(avisar=...).
    scheduler.add_job(
        partial(rodar_carga, fontes=FONTES_RAPIDAS, rotulo="rápido"),
        trigger="interval",
        minutes=INTERVALO_MINUTOS,
        coalesce=True,
        misfire_grace_time=300,
        id="etl_carga",
        name="ETL rápido (anúncios, GA4, planilhas)",
        # datetime "aware" (UTC) — um datetime.now() ingênuo aqui é
        # interpretado pelo APScheduler como já estando no timezone do
        # scheduler (America/Sao_Paulo); como o relógio do container é UTC,
        # isso empurrava a rodada "imediata" pra 3h no futuro a cada restart.
        next_run_time=datetime.now(timezone.utc),
    )

    # Ciclo longo: fontes caras ou que mudam devagar. Lock próprio para não ser
    # bloqueado pelo curto (e vice-versa); `minute=20` desloca do :00/:30 do
    # curto e do :15 do alerta de orçamento, pra não baterem nas mesmas APIs.
    scheduler.add_job(
        partial(rodar_carga, fontes=FONTES_LENTAS, rotulo="lento",
                lock=_job_lock_lento, avisar=False),
        trigger="cron",
        minute=20,
        coalesce=True,
        misfire_grace_time=600,
        id="etl_carga_lenta",
        name="ETL lento (Active Campaign, Instagram, WhatsApp)",
        # sem next_run_time: o APScheduler agenda pelo próximo :20 do cron
        **({"next_run_time": datetime.now(timezone.utc)} if _lento_agora else {}),
    )

    # Reprocessamento profundo diário (janela de 18 dias), 3h40 da madrugada:
    # captura restatements retroativos das plataformas — ex.: em 07/08/26 o Meta
    # corrigiu o gasto do AD322 dias depois, quando o dia já estava fora da
    # janela móvel curta. 18 dias (era 14) porque o Google Ads às vezes revisa
    # o custo de campanhas de Vídeo/Display mais de 14 dias depois (achado em
    # 02/09/26 no PI-AGO-26: ~R$18k de gasto revisado que ficou fora da janela
    # antiga e nunca foi capturado). O _job_lock garante que não sobrepõe a
    # carga horária.
    scheduler.add_job(
        partial(rodar_carga, dias_janela=18),
        trigger="cron",
        hour=3,
        minute=40,
        coalesce=True,
        misfire_grace_time=3600,
        id="etl_carga_profunda",
        name="ETL janela profunda diária (18 dias)",
    )

    # Trava da atribuição, 4h10 — depois da janela profunda das 3h40, pra
    # congelar já com a venda e o lead do dia anteriores atualizados.
    #
    # POR QUE DIÁRIO E POR QUE A PARTIR DA PRIMEIRA LIVE: a `leads` tem uma
    # linha por contato; quando a pessoa entra num lançamento novo, a linha é
    # reescrita e o lançamento antigo perde o comprador junto com a UTM que o
    # trouxe. Quando isso foi medido (07/10/26) todo lançamento fechado já
    # tinha perdido de 32% a 41%. A venda começa na primeira live — é dali em
    # diante que há o que travar, e cada dia sem travar é um dia de perda
    # possível. Ver docs/projetos/CONGELAR_ATRIBUICAO_LANCAMENTO.md.
    scheduler.add_job(
        rodar_congelamento_atribuicao,
        trigger="cron",
        hour=4,
        minute=10,
        coalesce=True,
        misfire_grace_time=3600,
        id="congelar_atribuicao",
        name="Trava da atribuição (diária, 4h10)",
    )

    # Lista de cadastrados do lançamento em captação (Meta + Google), 4h40 — a
    # exclusão da regra SEG-4. O público de site sozinho pegava 5–11 mil de 37,7
    # mil leads no PES-NOV-26 (MUDANCAS itens 107–108). Lançamentos e IDs em
    # scripts/ads/padroes.py::LISTAS_CADASTRADOS, cada um até a data 'ate'.
    scheduler.add_job(
        rodar_listas_cadastrados,
        trigger="cron",
        hour=4,
        minute=40,
        coalesce=True,
        misfire_grace_time=3600,
        id="listas_cadastrados",
        name="Listas de cadastrados Meta/Google (diária, 4h40)",
    )

    # Verba diária (Meta + Google), 00h05: planos config/orcamentos/*.json com aplicar_em = hoje.
    # Substitui o cron do GitHub Actions, que atrasava. Ver etl/verba_diaria.py.
    scheduler.add_job(
        rodar_verba_diaria,
        trigger="cron",
        hour=0,
        minute=5,
        coalesce=True,
        misfire_grace_time=3600,
        id="verba_diaria",
        name="Verba diária das campanhas (00h05)",
    )
    # Ações agendadas (pausar/ativar anúncio do Facebook numa hora certa): config/acoes/*.json.
    scheduler.add_job(
        rodar_acoes_agendadas,
        trigger="cron",
        minute="*/5",
        coalesce=True,
        misfire_grace_time=600,
        id="acoes_agendadas",
        name="Ações agendadas nos anúncios (5 min)",
    )
    scheduler.add_job(
        _catch_up_verba,
        trigger="date",
        run_date=datetime.now(timezone.utc) + timedelta(minutes=1),
        id="verba_diaria_catchup",
        name="Catch-up da verba diária (boot)",
    )

    # Chat das aulas ao vivo, a cada minuto. Fora da janela do evento não faz
    # chamada nenhuma; dentro dela procura live a cada 5 min e, com uma no ar,
    # lê o chat a cada minuto. coalesce + max_instances=1 (padrão): um minuto
    # lento não empilha tiques.
    scheduler.add_job(
        rodar_chat_ao_vivo,
        trigger="interval",
        minutes=1,
        coalesce=True,
        misfire_grace_time=30,
        id="youtube_chat_ao_vivo",
        name="Chat das aulas ao vivo (1 min)",
    )

    # Frescor da carga da Hotmart (conta Aprovasim e Brabo Editora), de 30 em 30 min.
    scheduler.add_job(
        rodar_frescor_hotmart,
        trigger="cron",
        minute="10,40",
        coalesce=True,
        misfire_grace_time=300,
        id="frescor_hotmart",
        name="Frescor da carga da Hotmart (30 min)",
    )

    # Alerta de orçamento (planejado x real), 3x/dia — minute=15 propositalmente
    # deslocado do :00/:30 do ETL horário (INTERVALO_MINUTOS) pra evitar as duas
    # rotinas baterem nas mesmas contas do Meta/Google ao mesmo tempo (rate limit).
    scheduler.add_job(
        rodar_alerta_orcamento,
        trigger="cron",
        hour="8,13,21",
        minute=15,
        coalesce=True,
        misfire_grace_time=1800,
        id="alerta_orcamento",
        name="Alerta de Orçamento (8h15/13h15/21h15)",
    )

    # Catch-up no boot: se o processo estava morto no último horário (deploy
    # reiniciou o container bem em cima de 8h15/13h15/21h15, cron não reagenda
    # o que perdeu), o last_sent no banco denuncia e o alerta sai agora.
    def _catch_up_alerta():
        if alerta_pendente():
            logger.info("Alerta de orçamento do último horário não foi enviado (deploy/queda?) — enviando agora.")
            rodar_alerta_orcamento()
        else:
            logger.info("Alerta de orçamento em dia — sem catch-up.")

    scheduler.add_job(
        _catch_up_alerta,
        trigger="date",
        run_date=datetime.now(timezone.utc) + timedelta(minutes=2),  # aware, mesmo motivo do job acima
        id="alerta_orcamento_catchup",
        name="Catch-up do Alerta de Orçamento (boot)",
    )

    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("Agendador encerrado pelo usuário.")
        scheduler.shutdown(wait=False)
        sys.exit(0)


if __name__ == "__main__":
    main()
