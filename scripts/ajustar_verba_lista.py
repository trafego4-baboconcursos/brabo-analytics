"""Ajusta verbas diárias por lista com prévia obrigatória.

python -m scripts.ajustar_verba_lista --arquivo plano.json --dry-run
Depois da revisão humana, repetir com --confirmar ASSINATURA no lugar de --dry-run.
--forcar ignora somente a data. Plano com aplicar_em (AAAA-MM-DD), total_aprovado
do lote e campanhas com plataforma, conta, id, nome exato, valor e
valor_atual em reais. Meta exige conta act_ e Google usa dígitos.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

BRASILIA = dt.timezone(dt.timedelta(hours=-3))


def ler_plano(caminho: str | Path) -> dict:
    """Lê e valida o plano. Levanta ValueError com a campanha problemática."""
    plano = json.loads(Path(caminho).read_text(encoding="utf-8"))
    if not plano.get("aplicar_em"):
        raise ValueError("plano sem 'aplicar_em'")
    dt.date.fromisoformat(plano["aplicar_em"])
    camps = plano.get("campanhas") or []
    if not camps:
        raise ValueError("plano sem campanhas")
    vistos = set()
    for c in camps:
        quem = f"{c.get('plataforma')}:{c.get('id')}"
        if c.get("plataforma") not in ("meta", "google"):
            raise ValueError(f"{quem}: plataforma inválida")
        if not str(c.get("id", "")).isdigit():
            raise ValueError(f"{quem}: id inválido")
        if c["plataforma"] == "google" and not str(c.get("conta", "")).isdigit():
            raise ValueError(f"{quem}: Google exige 'conta'")
        if not isinstance(c.get("valor"), (int, float)) or c["valor"] <= 0:
            raise ValueError(f"{quem}: valor inválido")
        if quem in vistos:
            raise ValueError(f"{quem}: repetida")
        c["id"] = str(c["id"])
        vistos.add(quem)
    return plano


def hoje_brasilia(agora: dt.datetime | None = None) -> dt.date:
    return (agora or dt.datetime.now(dt.timezone.utc)).astimezone(BRASILIA).date()


def deve_aplicar(plano: dict, hoje: dt.date, forcar: bool = False) -> bool:
    return forcar or dt.date.fromisoformat(plano["aplicar_em"]) == hoje


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arquivo", required=True)
    modo = ap.add_mutually_exclusive_group()
    modo.add_argument("--agendado", action="store_true", help="exige confirmacao_previa no plano do dia")
    modo.add_argument("--confirmar", help="assinatura da prévia aprovada")
    modo.add_argument("--dry-run", action="store_true", help="só lê as verbas atuais e compara; não grava")
    ap.add_argument("--forcar", action="store_true", help="ignora a data do plano")
    args = ap.parse_args(argv)

    plano = ler_plano(args.arquivo)
    hoje = hoje_brasilia()
    aceite = plano.pop("confirmacao_previa", None)
    if args.agendado:
        if args.forcar or not isinstance(aceite, str) or len(aceite) != 64:
            print("Agendamento sem confirmacao_previa válida ou data forçada", file=sys.stderr)
            return 1
        args.confirmar = aceite
    if args.confirmar is not None and not deve_aplicar(plano, hoje, args.forcar):
        print(f"Hoje é {hoje}; o plano é para {plano['aplicar_em']}. Nada a fazer (use --forcar para ignorar).")
        return 1 if args.agendado else 0

    from scripts.ads.google import Google
    from scripts.ads.meta import Meta

    from scripts.ads.verba import executar
    try:
        plataformas = {c["plataforma"] for c in plano["campanhas"]}
        executar(plano, Meta() if "meta" in plataformas else None,
                 Google() if "google" in plataformas else None, args.confirmar)
    except (ValueError, RuntimeError) as e:
        print(str(e) if type(e) in (ValueError, RuntimeError) else type(e).__name__, file=sys.stderr)
        return 1
    except Exception as e:
        print("Prévia interrompida:", type(e).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
