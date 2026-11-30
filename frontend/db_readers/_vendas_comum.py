"""
frontend/db_readers/_vendas_comum.py — Peças usadas por mais de um leitor de venda.

Não é um "utils" genérico: cada coisa aqui está aqui porque é consultada de dois
ou três lugares diferentes (``sales``, ``hotmart``, ``tmb``) e duplicá-la já
causaria divergência entre o número da Hotmart e o do consolidado.

O caso mais delicado é ``_parcela_unica_info``, que decide se uma linha da
Hotmart é venda à vista, parcelada ou assinatura recorrente — critério usado
tanto na contagem de vendas quanto no faturamento e no dia 1.
"""
from __future__ import annotations

import math
import re
from typing import Any

import pandas as pd

from frontend.utils import _norm_text


def parse_ts_brt(valor: Any):
    """Instante de uma venda como datetime NAIVE no horário de Brasília, ou None.

    Aceita os formatos que a Hotmart/TMB misturam: `DD/MM/YYYY [HH:MM:SS]` (já em
    Brasília), epoch em segundos ou milissegundos e ISO/datetime (com fuso é convertido;
    sem fuso é tratado como Brasília).
    """
    from datetime import datetime, timedelta, timezone  # noqa: PLC0415

    brt = timezone(timedelta(hours=-3))
    if valor is None:
        return None
    try:
        if isinstance(valor, float) and math.isnan(valor):
            return None
    except Exception:  # noqa: BLE001
        pass
    if isinstance(valor, (datetime, pd.Timestamp)):
        d = pd.Timestamp(valor)
        if pd.isna(d):
            return None
        return d.tz_convert(brt).tz_localize(None).to_pydatetime() if d.tzinfo else d.to_pydatetime()
    s = str(valor).strip().strip('"')
    if not s:
        return None
    if re.fullmatch(r"\d{10,13}", s):
        n = int(s)
        if len(s) == 13:
            n //= 1000
        return datetime.fromtimestamp(n, brt).replace(tzinfo=None)
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})(?:[ T](\d{2}):(\d{2})(?::(\d{2}))?)?", s)
    if m:
        d, mo, y, hh, mi, ss = m.groups()
        return datetime(int(y), int(mo), int(d), int(hh or 0), int(mi or 0), int(ss or 0))
    try:
        d = pd.Timestamp(s)
        if pd.isna(d):
            return None
        return d.tz_convert(brt).tz_localize(None).to_pydatetime() if d.tzinfo else d.to_pydatetime()
    except Exception:  # noqa: BLE001
        return None


# Produtos Hotmart do PERPÉTUO, por vertical. Venda desses produtos é SEMPRE perpétuo — mesmo
# que caia dentro do carrinho de um lançamento do mesmo projeto (o nome do produto tem "INSS",
# "TJ" ou "BB", e o filtro por projeto dos lançamentos o pegava). Os leitores de lançamento
# excluem estes IDs; `perpetuo.py` monta as verticais a partir daqui.
HOTMART_IDS_PERPETUO_POR_VERTICAL: dict[str, list[str]] = {
    "pmq-tjsp": ["6857217", "6024397", "6030870"],
    "pmq-inss": ["6859776"],
    "pmq-pbb": ["6859789"],
    "planner": ["5334881", "4924116", "7040689", "5004680"],
}
HOTMART_IDS_PERPETUO: list[str] = sorted({i for ids in HOTMART_IDS_PERPETUO_POR_VERTICAL.values() for i in ids})

# Mesmos produtos do perpétuo vendidos pela conta "Brabo Editora Ltda" (apostilas físicas, Planner, combos), que tem
# IDs próprios e vive em `hotmart_editora_clean_oficial` (não na `hotmart_clean_oficial`, que é da Aprovasim). Só linhas com
# `produtor_a = PRODUTOR_EDITORA`: a tabela também traz algumas da Aprovasim, que já estão na principal (dobraria).
# Fora de propósito: Mentoria Correios, apostilas/livros dos Correios, Livro Improvável, COMBO INSS 8073438 e KIT TJSP
# 8073703 (1 venda cada, sem vertical clara). Conferido contra o relatório da conta em 19/11/26.
PRODUTOR_EDITORA = "Brabo Editora Ltda"
HOTMART_EDITORA_IDS_PERPETUO_POR_VERTICAL: dict[str, list[str]] = {
    "pmq-tjsp": ["5150278", "5146580"],
    "pmq-inss": ["5150260", "5146472"],
    "pmq-pbb": ["6239843", "6474104"],
    "planner": ["5150092"],
}


def editora_padroes(cfg: dict | None) -> list[str]:
    """Padrões ILIKE (campo `produto`) dos produtos da conta Brabo Editora que pertencem ao lançamento — vêm de
    `launch_config.hotmart_editora_nomes` (ex.: ["black vital"] na BV-26). Sem `%` no padrão, envolve com `%...%`.
    Lista vazia = o lançamento não usa a conta Editora (comportamento de sempre)."""
    out: list[str] = []
    for n in (cfg or {}).get("hotmart_editora_nomes") or []:
        n = str(n).strip()
        if n:
            out.append(n if "%" in n else f"%{n}%")
    return out


def _hm_data_sql(col: str) -> str:
    """Fragmento SQL que extrai a data (fuso America/Sao_Paulo) de uma coluna
    de data da Hotmart — aceita os 3 formatos que a tabela mistura (DD/MM/YYYY,
    epoch em segundos ou milissegundos, ISO timestamptz).

    ÚNICA fonte dessa lógica: usado via COALESCE(_hm_data_sql("data_da_transacao"),
    _hm_data_sql("confirmacao_do_pagamento")) em toda consulta que filtra
    vendas Hotmart por data — antes essa lógica estava duplicada em 2 lugares
    (_query_hotmart e read_hotmart_details) e só um deles tinha a conversão de
    fuso horário corrigida, então via e voltava a divergir. Não duplicar de
    novo — sempre chamar essa função.

    BUG CORRIGIDO (2026-09-11): os ramos de epoch e timestamptz faziam
    `::date` direto, que extrai a data em UTC. Uma venda às 22h39 (Brasília)
    de 24/08 é 01h39 UTC de 25/08 — caía fora da janela do carrinho
    (10-24/08) mesmo tendo acontecido dentro dela. Confirmado comparando
    contra o export oficial da Hotmart: 3 vendas de PI-AGO-26 sumiam por
    causa disso. Agora converte pro fuso de Brasília ANTES de extrair a data.
    """
    return (
        "CASE WHEN NULLIF(" + col + ",'') ~ '^\\d{2}/\\d{2}/\\d{4}' THEN to_date(" + col + ",'DD/MM/YYYY')\n"
        "     WHEN NULLIF(" + col + ",'') ~ '^\\d{10,13}$' THEN (to_timestamp(\n"
        "         CASE WHEN length(NULLIF(" + col + ",'')) = 13\n"
        "              THEN " + col + "::bigint / 1000\n"
        "              ELSE " + col + "::bigint END) AT TIME ZONE 'America/Sao_Paulo')::date\n"
        "     WHEN NULLIF(" + col + ",'') IS NOT NULL THEN (" + col + "::timestamptz AT TIME ZONE 'America/Sao_Paulo')::date END"
    )


# Ofertas que a regra geral de `_parcela_unica_info` classifica errado. Chave: codigo_do_produto.
#   total_se_parcelado — o webhook grava `quantidade_de_cobrancas = 1` em TODA venda do
#     produto, inclusive no cartão 12x que grava o TOTAL do contrato; sem isto a regra geral
#     lê o total como "valor da parcela" e multiplica por 12.
#   drp_parcelas — ofertas cujo código de preço termina em "DRP" são a cobrança MENSAL
#     recorrente; o payload manda `quantidade_total_de_parcelas = 1`, mas o plano tem N parcelas.
# 8743334 = "Black Vitalícia 2026 - AC": 12x no cartão de R$ 1.198,80 (total) e DRP de R$ 99,90
# por mês em 24x (confirmado pelo time em 20/10/26).
_REGRAS_POR_PRODUTO: dict[str, dict] = {
    "8743334": {"total_se_parcelado": True, "drp_parcelas": 24},
}


def _parcela_unica_info(row) -> tuple[bool, bool, int, int]:
    """Identifica vendas do Hotmart gravadas com o VALOR DA PARCELA em vez do total,
    e separa isso de "é retentativa de cobrança" (que é sempre indicado por
    quantidade_de_cobrancas > 1, independente do tipo_de_cobranca).

    Duas origens gravam com o valor da PARCELA (não o total):
    - CSV do Hotmart: tipo_de_cobranca = "Recuperador Inteligente"
    - Webhook/API (tipo_de_cobranca vazio): o payload só traz recurrence_number
      (gravado em quantidade_de_cobrancas) nesse tipo de compra — a presença do
      campo é o marcador. Validado contra o PI-AGO-26 inteiro comparando cada
      valor com o preço padrão da mesma oferta: 5.436 linhas, separação exata.

    BUG CORRIGIDO (2026-09-11): quantidade_de_cobrancas > 1 sempre indica que
    não é a primeira cobrança desse contrato — isso vale mesmo quando
    tipo_de_cobranca tem um valor normal preenchido (não vazio, não
    "Recuperador Inteligente"). A versão antiga só tratava como retentativa
    quando eh_por_parcela também era verdadeiro, contando cobranças repetidas
    de outros tipos como venda nova (inflou PI-AGO-26 de 1.641 pra 1.960
    matrículas — confirmado comparando contra o export oficial da Hotmart
    filtrado por Quantidade de cobranças=1).

    Retorna (eh_por_parcela, eh_repeticao, cobrancas, parcelas).
    - eh_por_parcela: valor gravado é o da PARCELA, precisa multiplicar por
      `parcelas` pra virar faturamento real.
    - eh_repeticao: linha é retentativa/cobrança subsequente de um contrato já
      contado — nunca é venda nova, independente do tipo_de_cobranca.
    """
    tipo_raw = row.get("tipo_de_cobranca")
    tipo_vazio = (
        tipo_raw is None
        or (isinstance(tipo_raw, float) and math.isnan(tipo_raw))
        or str(tipo_raw).strip() == ""
    )
    tipo = "" if tipo_vazio else _norm_text(str(tipo_raw))

    cobr_raw = row.get("quantidade_de_cobrancas")
    tem_cobrancas = not (
        cobr_raw is None
        or (isinstance(cobr_raw, float) and math.isnan(cobr_raw))
        or str(cobr_raw).strip() == ""
    )
    try:
        cobrancas = int(float(cobr_raw)) if tem_cobrancas else 1
    except (ValueError, TypeError):
        cobrancas, tem_cobrancas = 1, False

    parc_raw = row.get("quantidade_total_de_parcelas")
    try:
        parcelas = 1 if (
            parc_raw is None
            or (isinstance(parc_raw, float) and math.isnan(parc_raw))
            or str(parc_raw).strip() == ""
        ) else int(float(parc_raw))
    except (ValueError, TypeError):
        parcelas = 1

    eh_por_parcela = tipo == "recuperador inteligente" or (tipo_vazio and tem_cobrancas)
    eh_repeticao = tem_cobrancas and cobrancas != 1

    regra = _REGRAS_POR_PRODUTO.get(str(row.get("codigo_do_produto") or "").strip())
    if regra:
        if regra.get("drp_parcelas") and str(row.get("codigo_do_preco") or "").endswith("DRP"):
            return True, eh_repeticao, cobrancas, int(regra["drp_parcelas"])
        if regra.get("total_se_parcelado") and parcelas > 1:
            eh_por_parcela = False
    return eh_por_parcela, eh_repeticao, cobrancas, parcelas


_UF_POR_NOME = {
    "acre": "AC", "alagoas": "AL", "amapa": "AP", "amazonas": "AM", "bahia": "BA",
    "ceara": "CE", "distrito federal": "DF", "espirito santo": "ES", "goias": "GO",
    "maranhao": "MA", "mato grosso": "MT", "mato grosso do sul": "MS", "minas gerais": "MG",
    "para": "PA", "paraiba": "PB", "parana": "PR", "pernambuco": "PE", "piaui": "PI",
    "rio de janeiro": "RJ", "rio grande do norte": "RN", "rio grande do sul": "RS",
    "rondonia": "RO", "roraima": "RR", "santa catarina": "SC", "sao paulo": "SP",
    "sergipe": "SE", "tocantins": "TO",
}
_UFS_VALIDAS = set(_UF_POR_NOME.values())


def _norm_uf(value: Any) -> str | None:
    """Normaliza estado pra sigla (UF), aceitando sigla, nome completo (com/sem
    acento) ou o formato do Meta Ads ("Acre (state)"). None se não reconhecer
    (ex: "Florida" — comprador fora do Brasil)."""
    import unicodedata
    s = str(value or "").strip()
    if not s:
        return None
    s = re.sub(r"\s*\(state\)\s*$", "", s, flags=re.IGNORECASE).strip()
    if len(s) == 2 and s.upper() in _UFS_VALIDAS:
        return s.upper()
    s_norm = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().strip()
    return _UF_POR_NOME.get(s_norm)


def _canal_venda(sck: Any, utm_source: Any) -> str:
    """Comercial × IA × Orgânico. Hotmart marca o comercial no codigo_sck
    (ana, HOTMART_SALES_AGENT, agente_ia); TMB no utm_source (COMERCIAL, IA).
    Sem marcação conta como Orgânico."""
    s = str(sck or "").strip().lower()
    u = str(utm_source or "").strip().lower()
    if "comercial" in u or "comercial" in s or s in ("ana", "hotmart_sales_agent"):
        return "Comercial"
    if s == "agente_ia" or u in ("ia", "agente_ia") or u.startswith("ia"):
        return "IA"
    return "Orgânico"


def _hm_parse_date(v: Any):
    s = str(v or "").strip()
    try:
        if re.match(r"^\d{2}/\d{2}/\d{4}", s):
            return pd.to_datetime(s[:10], format="%d/%m/%Y")
        if re.match(r"^\d{10,13}$", s):
            return pd.Timestamp(int(s) / 1000 if len(s) == 13 else int(s), unit="s")
        x = pd.to_datetime(s, errors="coerce", utc=True)
        return x.tz_convert(None) if pd.notna(x) else pd.NaT
    except Exception:
        return pd.NaT


def _hm_metodo_label(metodo: Any, tipo_cobranca: Any = None) -> str:
    m = _norm_text(str(metodo or ""))
    t = _norm_text(str(tipo_cobranca or ""))
    recorrente = "recurr" in t or "subscri" in t or "recorr" in t
    if "boleto" in m or "billet" in m:
        return "Boleto"
    if "pix" in m:
        return "Pix"
    if "installment" in m or "parcel" in m:
        return "Recorrência"
    if "cart" in m or "credit" in m or "card" in m:
        return "Cartão Recorrente" if recorrente else "Cartão de Crédito"
    return str(metodo or "Outro").strip() or "Outro"


# Rótulo de exibição do método de pagamento da Hotmart.
#
# O banco guarda os mesmos métodos em dois dialetos: português (export CSV da
# época em que o projeto começou) e inglês maiúsculo (API atual). "Cartão de
# Crédito" e "CREDIT_CARD" são a mesma coisa e apareciam como dois cards
# separados no debriefing — 612 num, 1 no outro (achado 17/09/26). São 6 pares
# nessa situação: cartão, pix, boleto, apple pay, paypal e pix automático.
#
# Não dá pra reusar o _hm_metodo_label aqui: ele classifica qualquer
# "installment" como Recorrência, mas HOTMART_INSTALLMENTS é o parcelado da
# própria Hotmart, não assinatura. Ele continua servindo a "Forma de pagamento
# de entrada", que é outra pergunta.
_METODO_PAGAMENTO_PT = {
    "credit_card": "Cartão de Crédito",
    "cartao de credito": "Cartão de Crédito",
    "dois cartoes de credito": "Dois Cartões de Crédito",
    "pix": "Pix",
    "pix_automatic": "Pix Automático",
    "pix automatico": "Pix Automático",
    "billet": "Boleto Bancário",
    "boleto": "Boleto Bancário",
    "boleto bancario": "Boleto Bancário",
    "hotmart_installments": "Parcelado Hotmart",
    "apple_pay": "Apple Pay",
    "apple pay": "Apple Pay",
    "google_pay": "Google Pay",
    "google pay": "Google Pay",
    "paypal": "PayPal",
    "nupay": "NuPay",
    "wallet": "Saldo Hotmart",
    "conta hotmart (saldo hotmart)": "Saldo Hotmart",
    "conta hotmart (cartao)": "Conta Hotmart (Cartão)",
    "conta hotmart (cartao + saldo)": "Conta Hotmart (Cartão + Saldo)",
}


def _metodo_pagamento_pt(metodo: Any) -> str:
    """Nome em português do método de pagamento, unificando os dois dialetos.
    Valor desconhecido volta como veio — aparecer cru na tela é o sinal de que
    entrou um método novo pra mapear aqui."""
    bruto = str(metodo or "").strip()
    if not bruto or bruto.lower() == "nan":
        return "Não informado"
    return _METODO_PAGAMENTO_PT.get(_norm_text(bruto), bruto)


def _bucket_metodo_pagamento(metodo: Any) -> str:
    s = str(metodo or "").strip().lower()
    if not s:
        return "Outro"
    if "boleto" in s or s == "billet":
        return "Boleto"
    if "pix" in s:
        return "Pix"
    if "cart" in s or "credit" in s or "nupay" in s:
        return "Cartão de Crédito"
    return "Outro"



# Hora a hora do dia 1 do carrinho. 14h e 23h entraram em 12/11/26 (faltavam, e a tabela pulava
# de 13h para 15h e acabava em 22h). Só o rótulo "9h" é lido fora daqui ("Vendas na 1ª Hora").
_DIA1_CHECKPOINTS = [
    ("8h30", 8 * 60 + 30), ("9h", 9 * 60), ("10h", 10 * 60), ("11h", 11 * 60),
    ("12h", 12 * 60), ("13h", 13 * 60), ("14h", 14 * 60), ("15h", 15 * 60),
    ("16h", 16 * 60), ("17h", 17 * 60), ("18h", 18 * 60), ("19h", 19 * 60),
    ("20h", 20 * 60), ("21h", 21 * 60), ("22h", 22 * 60), ("23h", 23 * 60),
]

_HOTMART_STATUS_APROVADO = (
    "Completa", "Aprovada", "Paga", "Completo", "Aprovado", "Pago",
    "approved", "complete", "APPROVED", "COMPLETED",
)
