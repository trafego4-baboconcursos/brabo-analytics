"""Estrutura pausada de aulas, replay e live conforme o histórico do PI-NOV-26."""
import re

from scripts.ads.meta import targeting_padrao
from scripts.ads.publicacao import EXPERTS, P, centavos, exigir, horario, identificador
from scripts.ads.publicos import publicos_meta


POSICIONAMENTOS = {
    "todos": dict(facebook_positions=["feed", "story", "facebook_reels"], instagram_positions=["stream", "story", "reels"]),
    "feed": dict(facebook_positions=["feed"], instagram_positions=["stream"]),
}


def montar(api, p):
    campos = {"formato", "conta", "lancamento", "campanha", "inicio", "fim", "modo", "total_vitalicio",
              "total_plano", "orcamento_ref", "categoria_especial", "conjuntos", "autorizacao_abo"}
    # Opcional: "posicionamento" "todos" (Feed + Story + Reels, padrão) ou "feed" (só Feed, para carrossel).
    posicao = p.get("posicionamento", "todos")
    exigir(posicao in POSICIONAMENTOS, "Posicionamento deve ser todos ou feed")
    exigir(set(p) - {"posicionamento"} == campos and p["modo"] == "ABO" and p["autorizacao_abo"].strip()
           and p["orcamento_ref"].strip() and p["categoria_especial"] == "nenhuma",
           "Informe apenas o plano de tráfego com verba vitalícia por conjunto")
    live = p["formato"] == "live_instagram"
    exigir(not live or posicao == "todos", "Live do Instagram tem posicionamento próprio")
    codigo = p["lancamento"]
    exigir(re.fullmatch(r"(PI|PES|PBB|PBC)-[A-Z]{3}-[0-9]{2}", codigo), "Confira o lançamento")
    expert = EXPERTS[codigo.split("-")[0]]
    e = P.META_EXPERTS[expert]
    nome = p["campanha"]
    inicio, fim = horario(p["inicio"]), horario(p["fim"])
    exigir(p["conta"] == e["conta"] and inicio < fim and nome.startswith("[MA][tráfego]")
           and f"[{codigo}]" in nome and nome.endswith(inicio.strftime("[%d.%m.%y]"))
           and live == ("[live instagram]" in nome.casefold()), "Confira conta, campanha e horário")
    campanha = dict(name=nome, objective="OUTCOME_TRAFFIC", status="PAUSED", special_ad_categories=[],
                    buying_type="AUCTION", is_adset_budget_sharing_enabled=False)
    total = centavos(p["total_vitalicio"])
    exigir(total == centavos(p["total_plano"]) == sum(centavos(g["vitalicio"]) for g in p["conjuntos"]),
           "Confira a verba total e sua distribuição")
    grupos = {}
    disponiveis = publicos_meta(api, p["conta"])
    for g in p["conjuntos"]:
        base = {"conjunto", "publico_ref", "incluir", "excluir", "vitalicio", "vitalicio_plano"}
        exigir(base <= set(g) and not set(g) - base - {"inicio", "fim"}
               and g["publico_ref"].strip() and g["conjunto"].strip(), "Confira o conjunto e o público aprovado")
        # Janela própria do conjunto (ex.: "é amanhã" só no domingo), sempre dentro da janela da campanha.
        exigir(("inicio" in g) == ("fim" in g), "Informe início e fim do conjunto juntos")
        ini_g, fim_g = (horario(g["inicio"]), horario(g["fim"])) if "inicio" in g else (inicio, fim)
        exigir(inicio <= ini_g < fim_g <= fim, "Janela do conjunto fora da campanha")
        inc, exc = g["incluir"], g["excluir"]
        exigir(isinstance(inc, list) and isinstance(exc, list) and inc and exc
               and len({identificador(i) for i in inc + exc}) == len(inc + exc)
               and set(inc + exc) <= disponiveis.keys(), "Confira públicos e exclusões")
        valor = centavos(g["vitalicio"])
        exigir(valor == centavos(g["vitalicio_plano"]) and g["conjunto"] not in grupos,
               "Verba divergente ou conjunto repetido")
        alvo = targeting_padrao(inc, exc, sao_paulo=expert == "ivan")
        if live:
            alvo.update(publisher_platforms=["instagram"], instagram_positions=["stream", "story"])
            destino = dict(destination_type="INSTAGRAM_LIVE", promoted_object={"page_id": e["page_id"]})
        else:
            alvo.update(publisher_platforms=["facebook", "instagram"], **POSICIONAMENTOS[posicao])
            destino = dict(destination_type="WEBSITE", attribution_spec=[{"event_type": "CLICK_THROUGH", "window_days": 1}])
        grupos[g["conjunto"]] = dict(name=g["conjunto"], status="PAUSED", targeting=alvo,
            optimization_goal="LINK_CLICKS", billing_event="IMPRESSIONS", bid_strategy="LOWEST_COST_WITHOUT_CAP",
            start_time=ini_g.isoformat(), end_time=fim_g.isoformat(), lifetime_budget=str(valor), **destino, **P.REGULACAO_BR)
    return expert, campanha, grupos, {k: {} for k in grupos}, {}
