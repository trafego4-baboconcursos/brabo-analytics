"""Valida o modelo local dos Correios. Saída sem valores ou nomes de clientes."""
import argparse
from datetime import date
from pathlib import Path
import re
import warnings

from openpyxl import load_workbook

COLUNAS = ("RASTREIOS", "NOME", "CPF", "ENDEREÇO", "NÚMERO", "COMPLEMENTO", "BAIRRO", "CIDADE",
           "ESTADO", "CEP", "SERVIÇO", "ÍTÉM", "QUANTIDADE", "DATA DE COMPRA", "DATA DE ENVIO",
           "TELEFONE", "EMAIL", "CÓDIGO DA VENDA", "CHAVE NFE")
UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
FORMATOS = {
    "CPF": r"[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}",
    "CEP": r"[0-9]{5}-[0-9]{3}",
    "TELEFONE": r"\([0-9]{2}\) [0-9]{5}-[0-9]{4}",
    "EMAIL": r"[^@\s]+@[^@\s]+\.[^@\s]+",
}


def vazio(valor):
    return valor is None or (isinstance(valor, str) and not valor.strip())


def validar_linha(linha):
    erros = []
    for campo, celula in zip(COLUNAS, linha):
        valor = celula.value
        if celula.data_type in {"f", "e"}:
            erros.append(campo+" contém fórmula ou erro")
        elif campo == "RASTREIOS":
            if not vazio(valor):
                erros.append("RASTREIOS deve ficar em branco")
        elif vazio(valor):
            if campo not in {"COMPLEMENTO", "CHAVE NFE"}:
                erros.append(campo+" ausente")
        elif campo in FORMATOS:
            if not isinstance(valor, str) or not re.fullmatch(FORMATOS[campo], valor):
                erros.append(campo+" fora do formato de texto")
        elif campo == "NÚMERO" and not isinstance(valor, str):
            erros.append("NÚMERO deve ser texto")
        elif campo == "ESTADO" and valor not in UFS:
            erros.append("ESTADO inválido")
        elif campo == "SERVIÇO" and valor not in {"PAC", "SEDEX"}:
            erros.append("SERVIÇO inválido")
        elif campo == "QUANTIDADE" and (type(valor) is not int or valor < 1):
            erros.append("QUANTIDADE deve ser inteiro positivo")
        elif campo.startswith("DATA DE "):
            if not isinstance(valor, date) or celula.number_format.lower().replace("\\", "") != "dd/mm/yyyy":
                erros.append(campo+" deve ser data no formato dd/mm/aaaa")
    return erros


def conferir(arquivo):
    if arquivo.suffix.lower() != ".xlsx":
        raise ValueError("Use o modelo .xlsx")
    livro = load_workbook(arquivo, read_only=True, data_only=False, keep_links=False)
    try:
        if "Reenvios" not in livro.sheetnames:
            raise ValueError("Aba Reenvios ausente")
        aba = livro["Reenvios"]
        linhas = aba.iter_rows()
        cabecalho = tuple(c.value for c in next(linhas, ()))
        if cabecalho[:len(COLUNAS)] != COLUNAS or any(not vazio(v) for v in cabecalho[len(COLUNAS):]):
            raise ValueError("Cabeçalho ou ordem das 19 colunas divergente")
        problemas = {}
        total = 0
        for i, linha in enumerate(linhas, 2):
            if all(vazio(c.value) for c in linha):
                continue
            total += 1
            erros = validar_linha(linha)
            if any(not vazio(c.value) for c in linha[len(COLUNAS):]):
                erros.append("dados após a última coluna")
            if erros:
                problemas[i] = erros
        if not total:
            raise ValueError("Planilha sem pedidos")
        return total, problemas
    finally:
        livro.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("arquivo", type=Path)
    args = ap.parse_args()
    try:
        # Avisos e exceções do leitor podem conter valores de células.
        with warnings.catch_warnings():
            warnings.simplefilter("error", UserWarning)
            total, problemas = conferir(args.arquivo)
    except Exception:
        print("Não foi possível validar. Confira arquivo .xlsx, aba Reenvios e ordem das 19 colunas.")
        return 1
    print(total, "pedidos,", len(problemas), "linhas com pendência")
    for n, erros in problemas.items():
        print("Linha", n, " | ".join(erros))
    return 2 if problemas else 0


if __name__ == "__main__":
    raise SystemExit(main())
