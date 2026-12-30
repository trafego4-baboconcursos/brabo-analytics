"""Robô de CPA desejado do Google (captação): muda o CPA dos grupos pela regra `CPA-4` e avisa no Google Chat.

Regra de origem: `CPA-4` (REGRAS_DECISAO no brabo-brain, Murilo, 29/12/26). Se alguém do time já mexeu em CPA desejado
na janela da rodada, o robô não faz nada naquela conta. Se ninguém mexeu:
    manha     08h00  desfaz o corte automático da noite (combinado com o Michel, não está na CPA-4)
    meio_dia  12h00  grupo abaixo do CPA da campanha sobe 7%, acima baixa 8%   (janela desde 10h30)
    noite     18h30  idem                                                      (janela desde 17h30)
    madrugada 23h00  baixa 20% em todos os grupos                              (janela desde 22h30)
A noite roda antes da ponte da máquina do Murilo (19h00 e 23h30): ela vê a mudança do robô no histórico do Google, que
demora até 3 minutos, e não age. O Murilo confere e, se quiser, ajusta por cima. Não aproximar os horários dos dela.

Comparação das 12h e das 18h30: 5 horas, sem a última hora fechada (12h usa 6h-11h; 18h30 usa 12h-17h). A última hora
ainda recebe conversão, e somar desde a 0h mistura a madrugada cara. Com CPA calculável, exige diferença de 10% ou mais.

Volta das 8h, grupo a grupo: quem está bem ou sem conversões desde a 0h volta ao CPA desejado de antes do
corte; quem está caro volta com 8% a menos. Só desfaz corte com cara de automático (20%, ou parado no piso, das 23h às
24h). Mexida manual da noite e grupo alterado depois do corte ficam como estão.

Fora da regra, por segurança: não sobe grupo com CPA acima de SUBIR_ATE; piso e teto por produto (LIMITES), e não comparar
campanha com verba alterada há menos de 2h. Nunca mexe em verba, status, anúncio ou Facebook (Meta).

Toda rodada que grava entra no diário da captação do lançamento, no brabo-brain (BRAIN_GITHUB_TOKEN: token do GitHub
só com Contents: write nesse repositório). Se o registro falhar, a mensagem do Chat avisa para registrar à mão.

Só grava com GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA configurada (ninguém fica sem saber); sem ela, só calcula e põe no log.
ROBO_CPA_MODO=sugestao volta a só sugerir. ROBO_CPA_DESLIGADO=1 desliga.
"""
from __future__ import annotations

import base64
import datetime as dt
import logging
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRASILIA = dt.timezone(dt.timedelta(hours=-3))
logger = logging.getLogger("etl.robo_cpa")

RODADAS = {"manha": (8, 0), "meio_dia": (12, 0), "noite": (18, 30), "madrugada": (23, 0)}
JANELA_HUMANA = {"meio_dia": (10, 30), "noite": (17, 30), "madrugada": (22, 30)}
PASSO_SOBE, PASSO_BAIXA, CORTE_MADRUGADA = 0.07, 0.08, 0.20   # CPA-4
# Rodadas de comparação (12h e 18h30):
DIFERENCA_MINIMA, HORAS_COMPARADAS = 0.10, 5
DESCANSO_VERBA = dt.timedelta(hours=2)
# (piso, teto) do CPA desejado por produto, em R$: faixa praticada em 2026. O piso segura cortes noturnos seguidos.
# Produto fora desta lista (ex.: Black) não é alterado.
LIMITES = {"PI": (4.0, 11.0), "PBB": (4.0, 13.0), "PBC": (4.0, 13.0), "PES": (7.0, 22.0)}
# CPA máximo (R$) para o robô subir um grupo. PI: faixa proposta pelo Gustavo em 29/12/26. Sem valor = sem limite.
SUBIR_ATE = {"PI": 9.0}
LANCAMENTO = re.compile(r"\[((PI|PBB|PBC|PES)-[A-Z]{3}-\d{2})\]")
MAX_CHAT = 3800                 # o Google Chat recusa mensagem acima de 4.096 caracteres


@dataclass
class Grupo:
    id: str
    nome: str
    campanha_id: str
    campanha: str
    alvo: float
    custo: float = 0.0
    conv: float = 0.0


@dataclass
class Mudanca:
    quando: dt.datetime
    quem: str
    tipo: str                   # "cpa" | "verba"
    campanha_id: str
    grupo_id: str = ""          # vazio = mudança na campanha
    antes: float | None = None
    depois: float | None = None


@dataclass
class Decisao:
    grupo: Grupo
    acao: str                   # "baixar" | "subir" | "voltar" | "manter"
    novo: float
    motivo: str
    cpa: float | None = None
    cpa_campanha: float | None = None


@dataclass
class Resultado:
    rodada: str
    conta: str
    decisoes: list[Decisao] = field(default_factory=list)
    aviso: str = ""
    aplicado: bool = False
    diario: str = ""            # o que aconteceu com o registro no diário


def _reais(micros) -> float | None:
    return int(micros) / 1e6 if micros not in (None, "", 0, "0") else None


def janela(rodada: str, agora: dt.datetime) -> tuple[dt.datetime, dt.datetime]:
    """Horas que contam para o CPA: [início, fim). Nas de comparação, as 5 anteriores à última hora fechada."""
    fim = agora.replace(minute=0, second=0, microsecond=0)
    if rodada in ("meio_dia", "noite"):
        fim -= dt.timedelta(hours=1)
        return fim - dt.timedelta(hours=HORAS_COMPARADAS), fim
    return fim.replace(hour=0), fim


def corte_da_noite(g: Grupo, mudancas: list[Mudanca], agora: dt.datetime, piso: float) -> tuple[Mudanca | None, str]:
    """(corte automático a desfazer, motivo para não desfazer)."""
    zero = agora.replace(hour=0, minute=0, second=0, microsecond=0)
    # 65 min antes da meia-noite: a rodada das 23h00, com folga para diferença de relógio com o Google.
    do_grupo = sorted((m for m in mudancas if m.tipo == "cpa" and m.campanha_id == g.campanha_id
                       and m.grupo_id in ("", g.id)), key=lambda m: m.quando)
    cortes = [m for m in do_grupo if m.grupo_id and m.antes and m.depois and zero - dt.timedelta(minutes=65) <= m.quando < zero
              and (abs(m.depois / m.antes - (1 - CORTE_MADRUGADA)) <= 0.01
                   or (abs(m.depois - piso) < 0.001 and m.antes * (1 - CORTE_MADRUGADA) < piso < m.antes))]
    if not cortes:
        return None, "sem corte automático ontem à noite"
    corte = cortes[-1]
    if do_grupo[-1] is not corte or abs(g.alvo - corte.depois) > 0.001:
        return None, "CPA desejado mudou depois do corte"
    return corte, ""


def quem_mexeu(rodada: str, mudancas: list[Mudanca], agora: dt.datetime) -> str:
    """Quem mudou CPA desejado na janela da rodada (vazio = ninguém). Vale qualquer usuário, inclusive a API."""
    h, m = JANELA_HUMANA[rodada]
    desde = agora.replace(hour=h, minute=m, second=0, microsecond=0)
    return ", ".join(sorted({x.quem for x in mudancas if x.tipo == "cpa" and x.quando >= desde}))


def decidir(rodada: str, grupos: list[Grupo], mudancas: list[Mudanca], agora: dt.datetime) -> tuple[list[Decisao], str]:
    """Aplica a CPA-4. Devolve (decisões, aviso da rodada). Não fala com nenhuma plataforma."""
    # De manhã a conferência é por grupo: um ajuste isolado não pode deixar os outros presos no corte da noite.
    quem = "" if rodada == "manha" else quem_mexeu(rodada, mudancas, agora)
    if quem:
        return [], f"Otimização já feita por {quem} nesta janela. O robô não mexeu."

    soma = defaultdict(lambda: [0.0, 0.0])
    for g in grupos:
        soma[g.campanha_id][0] += g.custo
        soma[g.campanha_id][1] += g.conv
    verba_recente = {m.campanha_id for m in mudancas if m.tipo == "verba" and m.quando >= agora - DESCANSO_VERBA}
    saida = []
    for g in grupos:
        custo_c, conv_c = soma[g.campanha_id]
        cpa_c = custo_c / conv_c if conv_c else None
        cpa = g.custo / g.conv if g.conv else None

        def manter(motivo):
            saida.append(Decisao(g, "manter", g.alvo, motivo, cpa, cpa_c))

        lanc = LANCAMENTO.search(g.campanha)
        if not lanc:
            manter("produto sem piso e teto definidos")
            continue
        piso, teto = LIMITES[lanc.group(2)]
        subir_ate = SUBIR_ATE.get(lanc.group(2), float("inf"))
        if rodada == "manha":
            corte, impede = corte_da_noite(g, mudancas, agora, piso)
            if not corte:
                manter(impede)
                continue
            if cpa is None or cpa_c is None:
                novo, motivo = corte.antes, "sem CPA calculável, volta ao valor de antes"
            elif cpa > cpa_c * 1.005 or cpa > subir_ate:
                novo, motivo = corte.antes * (1 - PASSO_BAIXA), "caro; volta com 8% a menos"
            else:
                novo, motivo = corte.antes, "volta ao valor de antes"
            novo = round(min(max(novo, piso), teto), 2)
            if novo <= g.alvo:
                manter("já no valor da volta")
            else:
                saida.append(Decisao(g, "voltar", novo, motivo, cpa, cpa_c))
            continue
        if rodada == "madrugada":
            fator, motivo = 1 - CORTE_MADRUGADA, "freio da madrugada"
        elif g.campanha_id in verba_recente:
            manter("verba da campanha mudou há menos de 2h")
            continue
        elif cpa is None or not cpa_c:
            manter("sem CPA de grupo ou campanha para comparação")
            continue
        elif abs(cpa / cpa_c - 1) < DIFERENCA_MINIMA - 1e-9:
            manter(f"menos de {DIFERENCA_MINIMA:.0%} de diferença para a campanha")
            continue
        elif cpa > cpa_c:
            fator, motivo = 1 - PASSO_BAIXA, f"{cpa / cpa_c - 1:.0%} acima da campanha"
        elif cpa > subir_ate:
            manter(f"abaixo da campanha, mas com CPA acima de {_rs(subir_ate)}")
            continue
        else:
            fator, motivo = 1 + PASSO_SOBE, f"{1 - cpa / cpa_c:.0%} abaixo da campanha"

        novo = round(g.alvo * fator, 2)
        if fator < 1 and novo < piso:
            novo, motivo = piso, motivo + "; parou no piso"
        elif fator > 1 and novo > teto:
            novo, motivo = teto, motivo + "; parou no teto"
        if (novo >= g.alvo) if fator < 1 else (novo <= g.alvo):
            manter("já no piso" if fator < 1 else "já no teto")
            continue
        saida.append(Decisao(g, "baixar" if fator < 1 else "subir", novo, motivo, cpa, cpa_c))
    return saida, ""


# ------------------------------------------------------------------ leitura do Google
FILTRO = ("campaign.status = 'ENABLED' AND campaign.advertising_channel_type = 'DEMAND_GEN' "
          "AND campaign.bidding_strategy_type = 'TARGET_CPA' AND campaign.name LIKE '%cadastro%' "
          "AND campaign.name LIKE '%captação%'")


def ler_grupos(buscar, conta: str, ini: dt.datetime, fim: dt.datetime) -> list[Grupo]:
    grupos = {}
    for x in buscar(conta, "SELECT campaign.id, campaign.name, ad_group.id, ad_group.name, "
                           f"ad_group.effective_target_cpa_micros FROM ad_group WHERE {FILTRO} "
                           "AND ad_group.status = 'ENABLED'"):
        a, c = x["adGroup"], x["campaign"]
        alvo = _reais(a.get("effectiveTargetCpaMicros"))
        if alvo:
            grupos[a["id"]] = Grupo(a["id"], a["name"], c["id"], c["name"], alvo)
    if not grupos:
        return []
    for x in buscar(conta, "SELECT campaign.id, ad_group.id, segments.date, segments.hour, metrics.cost_micros, "
                           f"metrics.conversions FROM ad_group WHERE {FILTRO} AND ad_group.status = 'ENABLED' "
                           f"AND segments.date BETWEEN '{ini:%Y-%m-%d}' AND '{fim:%Y-%m-%d}'"):
        g = grupos.get(x["adGroup"]["id"])
        seg, m = x["segments"], x["metrics"]
        hora = dt.datetime.fromisoformat(seg["date"]).replace(hour=int(seg.get("hour", 0)), tzinfo=BRASILIA)
        if g and ini <= hora < fim:
            g.custo += int(m.get("costMicros", 0)) / 1e6
            g.conv += float(m.get("conversions", 0))
    return list(grupos.values())


def ler_mudancas(buscar, conta: str, agora: dt.datetime) -> list[Mudanca]:
    amanha = agora + dt.timedelta(days=1)
    ontem = agora - dt.timedelta(days=1)
    saida = []
    for x in buscar(conta, "SELECT change_event.change_date_time, change_event.user_email, "
                           "change_event.change_resource_type, change_event.changed_fields, "
                           "change_event.old_resource, change_event.new_resource, change_event.ad_group, "
                           "campaign.id FROM change_event "
                           f"WHERE change_event.change_date_time BETWEEN '{ontem:%Y-%m-%d}' AND '{amanha:%Y-%m-%d}' "
                           "AND change_event.change_resource_type IN ('CAMPAIGN', 'AD_GROUP', 'CAMPAIGN_BUDGET') "
                           "ORDER BY change_event.change_date_time LIMIT 10000"):
        e = x["changeEvent"]
        campos = e.get("changedFields", "").replace("_", "").lower()
        tipo = "cpa" if "targetcpa" in campos else "verba" if "amountmicros" in campos else None
        if not tipo:
            continue

        def alvo(lado):
            return _reais(((e.get(lado) or {}).get("adGroup") or {}).get("targetCpaMicros"))

        saida.append(Mudanca(
            dt.datetime.fromisoformat(e["changeDateTime"][:19]).replace(tzinfo=BRASILIA),
            e.get("userEmail", "?").split("@")[0], tipo, x.get("campaign", {}).get("id", ""),
            e.get("adGroup", "").split("/")[-1], alvo("oldResource"), alvo("newResource")))
    return saida


# ------------------------------------------------------------------ mensagem
def _rs(v: float | None) -> str:
    return "—" if v is None else f"R$ {v:.2f}".replace(".", ",")


def montar_mensagem(res: Resultado, agora: dt.datetime) -> str:
    h, m = RODADAS[res.rodada]
    mexer = [d for d in res.decisoes if d.acao != "manter"]
    linhas = [f"*Robô de CPA (Google) — rodada das {h}h{m:02d}* · {agora:%d/%m} · conta {res.conta}"]
    if res.aviso:
        return "\n".join([*linhas, res.aviso])
    ini, fim = janela(res.rodada, agora)
    linhas.append(f"CPA das {ini:%H}h às {fim:%H}h")
    if res.aplicado:
        linhas.append(f"_{len(mexer)} grupo(s) alterado(s) e conferido(s) na conta. {res.diario}_")
    else:
        linhas.append("_Só sugestão: nada foi alterado._")
    if not mexer:
        linhas.append("Nenhum grupo para mexer nesta rodada.")
    por_campanha = defaultdict(list)
    for d in mexer:
        por_campanha[(d.grupo.campanha_id, d.grupo.campanha, d.cpa_campanha)].append(d)
    for (cid, nome, cpa_c), ds in por_campanha.items():
        linhas.append(f"\n*{nome}* `{cid}` · CPA {_rs(cpa_c)}")
        for d in sorted(ds, key=lambda d: -d.grupo.custo):
            linhas.append(f"• {d.acao.upper()} {d.grupo.nome} `{d.grupo.id}`: {_rs(d.grupo.alvo)} → *{_rs(d.novo)}* "
                          f"(CPA {_rs(d.cpa)}, {d.motivo})")
    motivos = defaultdict(int)
    for d in res.decisoes:
        if d.acao == "manter":
            motivos[re.sub(r"^\d+% ", "", d.motivo)] += 1
    if motivos:
        linhas.append("\n*Sem mexer:* " + "; ".join(f"{n} {k}" for k, n in sorted(motivos.items(), key=lambda i: -i[1])))
    linhas.append("\nCPA informado pelo Google, não o do cadastro real. Regra CPA-4.")
    return "\n".join(linhas)


def partes(texto: str, limite: int = MAX_CHAT) -> list[str]:
    """Quebra em linhas inteiras para caber no limite do Google Chat."""
    saida, atual = [], ""
    for linha in texto.split("\n"):
        if atual and len(atual) + len(linha) + 1 > limite:
            saida.append(atual)
            atual = linha
        else:
            atual = f"{atual}\n{linha}" if atual else linha
    return [*saida, atual] if atual else saida


def enviar_chat(texto: str) -> bool:
    url = os.environ.get("GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA")
    if not url:
        logger.warning("GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA não configurada: resultado só no log.")
        return False
    import requests
    for p in partes(texto):
        r = requests.post(url, json={"text": p}, timeout=15)
        if r.status_code >= 400:
            # Sem raise_for_status: a mensagem dela traz a URL, que contém a chave do espaço.
            raise RuntimeError(f"Google Chat recusou a mensagem (HTTP {r.status_code})")
    return True


# ------------------------------------------------------------------ diário no brabo-brain
BRAIN = "https://api.github.com/repos/trafego4-baboconcursos/brabo-brain/contents/"


def entradas_diario(res: Resultado, agora: dt.datetime) -> dict[str, tuple[str, str]]:
    """{lançamento: (título, texto)} com o antes e o depois dos grupos alterados."""
    h, m = RODADAS[res.rodada]
    ini, fim = janela(res.rodada, agora)
    por_lanc = defaultdict(list)
    for d in res.decisoes:
        if d.acao != "manter":
            por_lanc[LANCAMENTO.search(d.grupo.campanha).group(1)].append(d)
    saida = {}
    for lanc, ds in por_lanc.items():
        contagem = ", ".join(f"{n} {rotulo}" for rotulo, n in (
            (r, sum(d.acao == a for d in ds)) for a, r in (("baixar", "baixaram"), ("subir", "subiram"), ("voltar", "voltaram"))) if n)
        titulo = (f"### ({agora:%d/%m/%y %Hh%M}) Robô de CPA do Google, rodada das {h}h{m:02d}: {len(ds)} grupos "
                  f"alterados ({contagem}) — autor: Michel Margoliner (robô)")
        linhas = [titulo,
                  "- **Regra:** `CPA-4`. Alteração automática pela API do Google Ads, conferida na conta depois de gravar. "
                  "Só o CPA desejado mudou.",
                  f"- **Fonte e recorte:** conta Google `{res.conta}`, CPA informado pelo Google das {ini:%H}h às {fim:%H}h "
                  "(não é o custo por cadastro real).", "",
                  "| Campanha do Google | Grupo | CPA desejado | CPA do grupo | CPA da campanha | Motivo |", "|---|---|---|---|---|---|"]
        for d in sorted(ds, key=lambda d: (d.grupo.campanha, d.grupo.nome)):
            linhas.append(f"| `{d.grupo.campanha_id}` {d.grupo.campanha} | `{d.grupo.id}` {d.grupo.nome.replace('|', '/')} | "
                          f"{_rs(d.grupo.alvo)} → {_rs(d.novo)} | {_rs(d.cpa)} | {_rs(d.cpa_campanha)} | {d.motivo} |")
        saida[lanc] = (titulo, "\n".join(linhas) + "\n")
    return saida


def registrar_diario(res: Resultado, agora: dt.datetime, http=None) -> str:
    """Acrescenta a rodada no fim do diário da captação. Nunca levanta erro: devolve a frase que vai para o Chat."""
    token = os.environ.get("BRAIN_GITHUB_TOKEN")
    if not token:
        return "Diário não gravado (falta BRAIN_GITHUB_TOKEN): registrar à mão."
    if http is None:
        import requests as http
    cab = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    falhas = []
    for lanc, (titulo, texto) in entradas_diario(res, agora).items():
        url = f"{BRAIN}performance/lancamentos/{lanc}/diario/DIARIO_{lanc}_2-CAPTACAO.md"
        motivo = "outra pessoa gravou ao mesmo tempo"
        for _ in range(4):
            try:
                r = http.get(url, headers=cab, params={"ref": "main"}, timeout=20)
                if r.status_code != 200:
                    motivo = f"leitura HTTP {r.status_code}"
                    break
                arq = r.json()
                atual = base64.b64decode(arq["content"]).decode("utf-8")
                if not atual.strip():
                    motivo = "o diário veio vazio"     # arquivo acima de 1 MB: gravar apagaria o conteúdo
                    break
                if titulo in atual:                    # a tentativa anterior gravou e só a resposta se perdeu
                    motivo = ""
                    break
                novo = atual.rstrip("\n") + "\n\n" + texto
                # O sha faz o GitHub recusar (409) se alguém mudou o arquivo depois da leitura.
                r = http.put(url, headers=cab, timeout=20, json={
                    "message": f"performance: {lanc} captacao, robo de CPA {agora:%d/%m %Hh%M}", "branch": "main",
                    "sha": arq["sha"], "content": base64.b64encode(novo.encode("utf-8")).decode()})
                if r.status_code in (200, 201):
                    motivo = ""
                    break
                if r.status_code != 409:
                    motivo = f"gravação HTTP {r.status_code}"
                    break
            except Exception as e:  # noqa: BLE001 — o CPA já mudou: o aviso no Chat tem que sair de qualquer jeito
                motivo = type(e).__name__
        if motivo:
            logger.error("Robô de CPA: diário de %s não gravado: %s", lanc, motivo)
            falhas.append(f"{lanc}: {motivo}")
    return f"Diário não gravado ({'; '.join(falhas)}): registrar à mão." if falhas else "Registrado no diário da captação."


def pode_aplicar() -> bool:
    return (os.environ.get("ROBO_CPA_MODO", "aplicar") == "aplicar"
            and bool(os.environ.get("GOOGLE_CHAT_WEBHOOK_URL_ROBO_CPA")))


def rodar(rodada: str, agora: dt.datetime | None = None, google=None, enviar=enviar_chat,
          aplicar: bool | None = None, registrar=registrar_diario) -> list[str]:
    """Uma rodada nas contas de lançamento. Devolve as mensagens (vazio = sem captação no ar ou robô desligado)."""
    if os.environ.get("ROBO_CPA_DESLIGADO") == "1":
        logger.info("Robô de CPA desligado por ROBO_CPA_DESLIGADO.")
        return []
    if str(RAIZ) not in sys.path:
        sys.path.insert(0, str(RAIZ))
    from scripts.ads import padroes as P
    if google is None:
        from scripts.ads.google import Google
        google = Google()
    agora = agora or dt.datetime.now(BRASILIA)
    aplicar = pode_aplicar() if aplicar is None else aplicar
    ini, fim = janela(rodada, agora)
    mensagens, erros = [], []
    for conta in P.GOOGLE_CONTAS.values():
        try:
            grupos = ler_grupos(google.buscar, conta, ini, fim)
            if not grupos:
                continue
            ids = {g.campanha_id for g in grupos}
            mudancas = [m for m in ler_mudancas(google.buscar, conta, agora) if m.campanha_id in ids]
            decisoes, aviso = decidir(rodada, grupos, mudancas, agora)
            mexer = [d for d in decisoes if d.acao != "manter"]
            res = Resultado(rodada, conta, decisoes, aviso)
            if aplicar and mexer:
                # O antes/depois vai para o log antes de gravar: se algo cair no meio, dá para desfazer.
                logger.info("Robô de CPA (%s), conta %s, vai gravar: %s", rodada, conta,
                            "; ".join(f"{d.grupo.id} {d.grupo.alvo:.2f}->{d.novo:.2f}" for d in mexer))
                google.definir_cpa_grupos(conta, {d.grupo.id: d.novo for d in mexer},
                                          {d.grupo.id: d.grupo.alvo for d in mexer})
                res.aplicado = True
                res.diario = registrar(res, agora)
            texto = montar_mensagem(res, agora)
            mensagens.append(texto)
            enviar(texto)
        except Exception as e:  # noqa: BLE001 — uma conta com erro não impede a outra
            erros.append(f"conta {conta}: {e}")
    if erros:
        raise RuntimeError("; ".join(erros))
    return mensagens


if __name__ == "__main__":
    # Prévia no terminal: python etl/robo_cpa.py noite   (nunca grava nem envia ao Chat)
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2 or sys.argv[1] not in RODADAS:
        raise SystemExit(f"uso: python etl/robo_cpa.py {{{'|'.join(RODADAS)}}}")
    print("\n\n".join(rodar(sys.argv[1], enviar=lambda t: False, aplicar=False)) or "Nenhuma captação no ar.")
