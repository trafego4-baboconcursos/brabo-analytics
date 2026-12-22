"""Campanha de captação de leads no site com conjuntos, sem criativos ou anúncios."""
import re

from scripts.ads import padroes as P
from scripts.ads.meta import targeting_padrao
from scripts.ads.publicacao import EXPERTS, centavos, exigir, horario, identificador
from scripts.ads.publicos import conferir_adset_meta, publicos_meta


def montar(api, p):
    campos = {"formato", "conta", "lancamento", "campanha", "inicio", "fim", "modo", "total_diario",
              "total_plano", "orcamento_ref", "categoria_especial", "posicionamento", "conjuntos",
              "autorizacao_abo", "pixel_id"}
    exigir(not set(p) - campos, "Captação sem anúncios: confira os campos do plano")
    codigo = p["lancamento"]
    exigir(re.fullmatch(r"(PI|PES|PBB|PBC)-(JAN|FEV|MAR|ABR|MAI|JUN|JUL|AGO|SET|OUT|NOV|DEZ)-[0-9]{2}", codigo),
           "Lançamento inválido")
    produto = codigo.split("-")[0]
    expert = EXPERTS[produto]
    config = P.META_EXPERTS[expert]
    exigir(p["conta"] == config["conta"] and p.get("pixel_id", config["pixel_id"]) == config["pixel_id"],
           "Conta ou pixel fora do plano do expert")
    inicio, fim = horario(p["inicio"]), horario(p["fim"])
    nome = p["campanha"]
    exigir(inicio < fim and nome.startswith("[MA][cadastro][captação]") and f"[{codigo}]" in nome
           and nome.endswith(inicio.strftime("[%d.%m.%y]")) and "[cbo]" not in nome.casefold(),
           "Confira campanha de cadastro, etapa, lançamento e datas")
    exigir(p["categoria_especial"] == "nenhuma" and p["orcamento_ref"].strip(), "Confira categoria e orçamento")
    reels = p["posicionamento"] == "reels"
    feed = p["posicionamento"] == "feed"
    exigir(p["posicionamento"] in ("feed_story", "reels", "feed", "feed_story_reels") and reels == ("[reels]" in nome.lower())
           and (not feed or "[carrossel]" in nome.lower()),
           "Posicionamento divergente")
    exigir(p["modo"] in ("CBO", "ABO") and isinstance(p["conjuntos"], list) and p["conjuntos"],
           "Informe modo e conjuntos")
    total = centavos(p["total_diario"])
    exigir(total == centavos(p["total_plano"]), "Diária diverge do orçamento")
    campanha = dict(name=nome, status="PAUSED", objective="OUTCOME_LEADS",
                    special_ad_categories=[], buying_type="AUCTION")
    cbo = p["modo"] == "CBO"
    if cbo:
        exigir(total >= centavos(P.META_CBO_MINIMO), "CBO abaixo do mínimo")
        campanha.update(daily_budget=str(total), bid_strategy="LOWEST_COST_WITHOUT_CAP")
    else:
        exigir(p.get("autorizacao_abo", "").strip(), "Informe autorização de ABO")
        exigir(sum(centavos(g["diaria"]) for g in p["conjuntos"]) == total, "Soma ABO divergente")
        campanha["is_adset_budget_sharing_enabled"] = False

    grupos = {}
    interesses = set()
    for g in p["conjuntos"]:
        permitidos = {"conjunto", "publico_ref", "incluir", "excluir"}
        if "interesse" in g:
            permitidos.update(("interesse", "advantage_audience"))
        if not cbo:
            permitidos.update(("diaria", "diaria_plano"))
        exigir(set(g) == permitidos, "Confira os campos do conjunto e o nível da verba")
        chave = g["conjunto"]
        exigir(chave.strip() and chave not in grupos and g["publico_ref"].strip(), "Conjunto repetido ou sem referência")
        inc, exc = g["incluir"], g["excluir"]
        exigir(isinstance(inc, list) and isinstance(exc, list) and exc, "Confira os públicos")
        exigir(len({identificador(i) for i in inc + exc}) == len(inc + exc), "Sobreposição de públicos")
        exigir(inc or "[frio]" in nome.casefold(), "Confira a inclusão do público")
        alvo = targeting_padrao(inc, exc, sao_paulo=expert == "ivan", reels=reels)
        if "interesse" in g:
            interesse, adv = g["interesse"], g["advantage_audience"]
            exigir("[frio]" in nome.casefold() and not inc, "Interesse exige Frio sem inclusões personalizadas")
            exigir(isinstance(interesse, dict) and set(interesse) == {"id", "name"}
                   and isinstance(interesse["name"], str) and interesse["name"].strip()
                   and type(adv) is int and adv in (0, 1), "Confira interesse e advantage_audience (0 ou 1)")
            par = (identificador(interesse["id"]), adv)
            exigir(par not in interesses, "Interesse repetido com o mesmo Advantage+")
            interesses.add(par)
            alvo["flexible_spec"] = [{"interests": [dict(interesse)]}]
            alvo["targeting_automation"] = {"advantage_audience": adv}
            if adv:
                # A Meta devolve a faixa sugerida separada do limite de idade.
                alvo.update(age_range=[alvo["age_min"], alvo["age_max"]], age_max=65)
        if feed or p["posicionamento"] == "feed_story_reels":
            alvo.update(P.POSICOES_FEED)
            if not feed:
                for campo in ("facebook_positions", "instagram_positions"):
                    alvo[campo] = P.POSICOES_FEED[campo] + P.POSICOES_REELS[campo]
        elif not reels:
            alvo.update(publisher_platforms=["facebook", "instagram"],
                        facebook_positions=["feed", "story"], instagram_positions=["stream", "story"])
        grupo = dict(name=chave, status="PAUSED", start_time=inicio.isoformat(), end_time=fim.isoformat(),
                     targeting=alvo, promoted_object=dict(pixel_id=config["pixel_id"], custom_event_type="LEAD"),
                     **P.ADSET_LEAD, **P.REGULACAO_BR)
        if not cbo:
            diaria = centavos(g["diaria"])
            exigir(diaria == centavos(g["diaria_plano"]), "Diária do conjunto divergente")
            grupo.update(daily_budget=str(diaria), bid_strategy="LOWEST_COST_WITHOUT_CAP")
        grupos[chave] = grupo
    publicos = publicos_meta(api, p["conta"])
    for grupo in grupos.values():
        problemas = conferir_adset_meta(grupo, nome, publicos)
        exigir(not problemas, "SEG-4: " + " | ".join(problemas))
    return expert, campanha, grupos, {k: {} for k in grupos}, {}
