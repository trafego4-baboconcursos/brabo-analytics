"""Leitura do último relatório publicado pelo Tools, sem acesso a repositórios externos."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path


def relatorio_ia(usuario, arquivo=None):
    if not usuario or usuario.get("role") != "admin":
        return None
    local = arquivo or Path(__file__).resolve().parents[1] / "capacidades_ia.json"
    try:
        dados = json.loads(local.read_text(encoding="utf8"))
        if not isinstance(dados, dict) or dados.get("versao") != 1:
            return None
        for key in ("processos", "perfis"):
            if type(dados[key]) is not int or dados[key] < 0:
                return None
        campos = ("area", "operacao", "tipo", "detalhe")
        if not isinstance(dados["pendencias"], list) or not all(
            isinstance(item, dict) and all(isinstance(item.get(k), str) for k in campos)
            for item in dados["pendencias"]
        ):
            return None
        data = datetime.fromisoformat(dados["gerado_em"])
        if data.tzinfo is None:
            return None
        dados["data_br"] = data.astimezone(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y às %H:%M")
        return dados
    except (OSError, ValueError, TypeError, KeyError):
        return None
