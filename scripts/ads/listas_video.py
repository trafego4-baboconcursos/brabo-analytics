"""Listas de vídeo da distribuição (Facebook/Meta): todo anúncio de vídeo da distribuição precisa estar na regra
das listas "Viu X% - Distribuição <expert>" (padroes.LISTAS_VIDEO_DISTRIBUICAO). A lista só conta os vídeos que
estão na regra; anúncio novo fora dela = view comprada que não vira público (as do Ivan ficaram >1 ano com
menos de 1.000 pessoas por isso — diário da distribuição, 30/11/26).

    python -m scripts.ads.listas_video                    # confere todos os experts, só leitura
    python -m scripts.ads.listas_video --expert ivan      # um expert
    python -m scripts.ads.listas_video --aplicar          # acrescenta o que falta (edita no lugar)

Varre todas as campanhas [distribuição] do expert nas contas dele (ativas e pausadas), pega os IDs de vídeo de
cada anúncio (meta.ids_video_do_criativo) e compara com a regra de cada lista. Nunca tira ID da regra.
"""
from __future__ import annotations

import argparse
import json
import sys

from scripts.ads import padroes as P
from scripts.ads.meta import Meta, ids_que_faltam


def eh_distribuicao_do_expert(nome_campanha: str, expert: str) -> bool:
    n = nome_campanha.lower()
    return "distribui" in n and any(t in n for t in P.LISTAS_VIDEO_DISTRIBUICAO[expert]["nome"])


def ids_do_expert(m: Meta, expert: str) -> dict[str, str]:
    """{id de vídeo: 'campanha › anúncio'} de todas as campanhas de distribuição do expert."""
    out: dict[str, str] = {}
    for conta in P.LISTAS_VIDEO_DISTRIBUICAO[expert]["contas"]:
        for c in m.campanhas(conta, "istribui", campos="id,name"):
            if not eh_distribuicao_do_expert(c["name"], expert):
                continue
            for i, anuncio in m.ids_video_campanha(c["id"]).items():
                out.setdefault(i, f"{c['id']} › {anuncio}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--expert", choices=sorted(P.LISTAS_VIDEO_DISTRIBUICAO))
    ap.add_argument("--aplicar", action="store_true", help="acrescenta os IDs que faltam (sem isso, só confere)")
    a = ap.parse_args()
    m = Meta()
    faltas = 0
    for expert in [a.expert] if a.expert else sorted(P.LISTAS_VIDEO_DISTRIBUICAO):
        ids = ids_do_expert(m, expert)
        print(f"== {expert}: {len(ids)} IDs de vídeo nas campanhas de distribuição")
        for aud in P.LISTAS_VIDEO_DISTRIBUICAO[expert]["publicos"]:
            info = m.get(aud, fields="name,rule,approximate_count_lower_bound")
            falta = ids_que_faltam(json.loads(info["rule"]), ids)
            tam = info.get("approximate_count_lower_bound")
            if not falta:
                print(f"  [OK] {aud} {info['name']} (~{tam})")
                continue
            if a.aplicar:
                novos = m.acrescentar_videos_publico(aud, falta)
                print(f"  [corrigido] {aud} {info['name']}: +{len(novos)} IDs")
            else:
                faltas += len(falta)
                anuncios = sorted({ids[i].split(" › ", 1)[1] for i in falta})
                print(f"  [!!] {aud} {info['name']} (~{tam}): faltam {len(falta)} IDs — {', '.join(anuncios)}")
    if faltas:
        print(f"\n{faltas} IDs faltando. Rodar com --aplicar para acrescentar.")
    return 1 if faltas else 0


if __name__ == "__main__":
    sys.exit(main())
