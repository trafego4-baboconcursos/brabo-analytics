"""Conferência de verbas em centavos. A prévia vincula escopo, base e destino."""
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json


def centavos(valor):
    try:
        n = Decimal(str(valor))
        if n.is_finite() and 0 < n < 10**12 and n == n.quantize(Decimal("0.01")):
            return int(n * 100)
    except InvalidOperation:
        pass
    raise ValueError("Verba deve ser positiva com no máximo duas casas")


def assinatura(dados):
    return sha256(json.dumps(dados, sort_keys=True, allow_nan=False).encode()).hexdigest()


def conferir(c, meta, google):
    alvo = centavos(c["valor"])
    cli = meta if c["plataforma"] == "meta" else google
    antes = cli.ler_verba(c, alvo)
    if "valor_atual" in c and antes != centavos(c["valor_atual"]):
        raise ValueError(f"{c['id']}: valor_atual diverge do plano")
    return antes, alvo


def executar(plano, meta, google, confirmar=None):
    campanhas = plano["campanhas"]
    pares = [conferir(c, meta, google) for c in campanhas]
    chave = assinatura([plano, pares])
    for c, (antes, alvo) in zip(campanhas, pares):
        print(f"{c['plataforma']} {c['id']} {c['nome']} {antes/100:.2f} -> {alvo/100:.2f}")
    total = sum(b for _, b in pares)
    print(f"Subtotal diário do lote R$ {sum(a for a, _ in pares)/100:.2f} -> {total/100:.2f}")
    if "total_aprovado" in plano and total != centavos(plano["total_aprovado"]):
        raise ValueError("Subtotal diverge do total aprovado para o lote")
    if confirmar is None:
        print("Simulação. Após aprovação explícita use --confirmar", chave)
        return
    if "total_aprovado" not in plano or any("valor_atual" not in c for c in campanhas):
        raise ValueError("Registre total_aprovado e valor_atual de cada campanha e refaça a prévia")
    if chave != confirmar:
        raise ValueError("Plano ou plataforma mudou desde a prévia. Nenhuma alteração.")
    concluidas = []
    for c, (antes, alvo) in zip(campanhas, pares):
        if antes == alvo:
            continue
        try:
            if c["plataforma"] == "meta":
                meta.definir_verba_diaria(c["id"], c["valor"], plano=c, antes=antes)
            else:
                google.definir_verba_diaria(c["conta"], c["id"], c["valor"], plano=c, antes=antes)
            concluidas.append(c["id"])
        except Exception as e:
            raise RuntimeError(f"Interrompido em {c['id']} ({type(e).__name__}). "
                               f"Verifique esse ID antes de retomar. Confirmadas: {concluidas}") from None
    print("Alterações confirmadas por ID:", concluidas)
