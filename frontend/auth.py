"""
frontend/auth.py — Autenticação, sessão HMAC e rate limiting de login.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time as _time_module

from fastapi import Request
import bcrypt as _bcrypt

from frontend.models import Launch
from logger import get_logger

logger = get_logger("frontend")

# ── Constantes de auth ─────────────────────────────────────────────────────────
# Sem default: credencial não configurada desliga o fallback, em vez de abrir o
# sistema com um usuário/senha que está no código-fonte (e portanto no GitHub).
# Era o que acontecia até 18/09/26 — e como o .env não era carregado, valia
# sempre: o acesso de admin do dashboard era literalmente "brabo"/"pbb2026".
BRABO_USER = os.environ.get("ADMIN_USERNAME") or os.environ.get("BRABO_USER") or ""
BRABO_PASS = os.environ.get("ADMIN_PASSWORD") or os.environ.get("BRABO_PASS") or ""
SECRET_KEY = os.environ.get("SECRET_KEY", "brabo-dev-secret-change-me")
SESSION_MAX_AGE = int(os.environ.get("SESSION_MAX_AGE", str(86400 * 7)))
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").lower() == "true"

# bcrypt direto, sem passlib: o passlib 1.7.4 (último release, 2020) lê
# `bcrypt.__about__`, que sumiu no bcrypt 4.1+. Com o bcrypt 5.x instalado
# — o que qualquer build novo traz, já que o requirements não pinava — o
# hash E a verificação estouravam. Efeito em cadeia: bootstrap do admin
# falhava calado (tabela users vazia), create_user não funcionava e o
# login por banco recusava todo mundo, deixando só o fallback legado de pé.
# Hash gerado aqui é o mesmo formato $2b$, então hashes antigos continuam
# válidos.

# ── Permissões por rota ────────────────────────────────────────────────────────
_ALL   = ["admin", "analista", "trafego", "leitura"]
# "leitura" vê TUDO que admin/analista veem, só não escreve: nenhum endpoint
# de escrita (launch-config, lançamentos, usuários, ETL, seções globais) o
# aceita. Até 13/10/26 via só Início/Funil/Insights — virou o papel do time
# comercial, que precisa do sistema inteiro sem poder editar.
_MEDIA = ["admin", "analista", "trafego", "leitura"]
_ANLT  = ["admin", "analista", "leitura"]
_DTLD  = ["admin", "analista", "leitura"]
_ADM   = ["admin"]
# Time comercial: só enxerga /atendimento (qualquer rota fora da lista cai no
# default _ALL, que não inclui "comercial" — o marketing fica fechado pra ele).
_CMRC  = ["admin", "analista", "leitura", "comercial"]
# Área Comercial (comissões): mesmo grupo; a checagem fina é nivel_comercial() na rota.
_CMRC_AREA = ["admin", "analista", "leitura", "comercial"]

ROUTE_PERMISSIONS: dict[str, list[str]] = {
    "/":                  _ALL,
    "/funil":             _ANLT,
    "/insights":          _ANLT,
    "/comparativo":       _DTLD,
    "/comparativo-v1-v2": _DTLD,
    "/meta":              _MEDIA,
    "/google":            _MEDIA,
    "/criativos":         _MEDIA,
    "/criativos/score":   _MEDIA,
    "/criativos/score-conjuntos": _MEDIA,
    "/analise-copys":     _DTLD,
    "/instagram":         _MEDIA,
    "/meta-audiences":    _MEDIA,
    "/google-audiences":  _MEDIA,
    "/publicos":          _MEDIA,
    "/landing-pages":     _MEDIA,
    "/leads":             _DTLD,
    "/leads/score/resumo": _DTLD,
    "/leads/score.csv":   _DTLD,   # lista e-mail de lead com score: mesma faixa da /leads (o dict é por caminho exato)
    "/crm-campanhas":     _DTLD,
    "/pesquisas":         _DTLD,
    "/typeform":          _DTLD,  # link legado — redireciona pra /pesquisas
    "/vendas":            _DTLD,
    "/hotmart":           _DTLD,
    "/tmb":               _DTLD,
    # Mesma faixa das outras páginas de venda: sem esta linha o default é _ALL
    # e qualquer papel logado leria nome de afiliado e comissão, mesmo com o
    # item escondido do menu (o menu não é a trava).
    "/afiliados":         _DTLD,
    # Boas-vindas no carrinho: lista e-mail de comprador, então fica na faixa das páginas de venda.
    "/boas-vindas":       _DTLD,
    "/boas-vindas/compradores.csv": _DTLD,
    "/atendimento":       _CMRC,
    "/atendimento/conversas.csv": _CMRC,
    "/atendimento/atualizar": _CMRC,          # botão "Atualizar agora": só pede releitura, não edita dado
    "/atendimento/atualizar/status": _CMRC,
    # Área Comercial (comissões). Uma linha por rota (o dict é por caminho exato); quem passa
    # aqui ainda precisa de nível em comercial_acessos — a rota devolve 403 sem ele.
    "/comercial":                 _CMRC_AREA,
    "/comercial/comissoes":       _CMRC_AREA,
    "/comercial/comissoes.xlsx":  _CMRC_AREA,
    "/comercial/ranking":         _CMRC_AREA,
    "/comercial/desempenho":      _CMRC_AREA,
    "/comercial/recalcular":      _CMRC_AREA,   # POST; só master/coordenador (checado na rota)
    # Inconsistências (Task 6). POSTs: reivindicar = qualquer nível; o resto = pode("aprovar")
    "/comercial/inconsistencias":       _CMRC_AREA,
    "/comercial/reivindicar":           _CMRC_AREA,
    "/comercial/atribuicoes/aprovar":   _CMRC_AREA,
    "/comercial/atribuicoes/recusar":   _CMRC_AREA,
    "/comercial/atribuicoes/desfazer-recusa": _CMRC_AREA,
    "/comercial/atribuir":              _CMRC_AREA,
    "/comercial/reembolso":             _CMRC_AREA,
    "/comercial/ajuste":                _CMRC_AREA,
    # Regras e vendedores (Task 7a): só master/coordenador (pode("editar_regras"...) na rota)
    "/comercial/regras":                _CMRC_AREA,
    "/comercial/regras/vendedores":     _CMRC_AREA,
    "/comercial/regras/acessos":        _CMRC_AREA,
    "/comercial/regras/percentuais":    _CMRC_AREA,
    "/comercial/regras/participacoes":  _CMRC_AREA,
    "/comercial/regras/bases":          _CMRC_AREA,
    "/comercial/regras/ofertas":        _CMRC_AREA,
    "/comercial/regras/janelas":        _CMRC_AREA,
    "/comercial/regras/metas":          _CMRC_AREA,
    "/comercial/bonus":                 _CMRC_AREA,     # POST; pode("lancar_bonus")
    "/comercial/fechar-mes":            _CMRC_AREA,     # POST; pode("fechar_mes") — Task 7b
    "/comercial/reabrir-mes":           _CMRC_AREA,     # POST; pode("fechar_mes"), motivo obrigatório
    "/api/unnichat/status": _ADM,
    "/settings":          _ADM,
}

_PAGINA_403 = """<html><body style="font-family:Inter,sans-serif;display:flex;align-items:center;
            justify-content:center;height:100vh;background:#eef0f8">
            <div style="text-align:center"><h1 style="font-size:48px;color:#2f5ee3">403</h1>
            <p style="color:#6b7280">Você não tem permissão para acessar esta página.</p>
            <a href="/" style="color:#2f5ee3">← Voltar ao início</a></div></body></html>"""


def resposta_403():
    """A mesma página de 403 do middleware — usada também pela checagem fina das rotas."""
    from fastapi.responses import HTMLResponse  # noqa: PLC0415
    return HTMLResponse(content=_PAGINA_403, status_code=403)


# ── Hashing de senha ───────────────────────────────────────────────────────────

def _senha_bytes(plain: str) -> bytes:
    """bcrypt trunca em 72 bytes e a partir da 4.x levanta erro em vez de
    truncar sozinho — corta aqui, no limite de BYTES (não de caracteres, que
    difere em acento)."""
    return str(plain or "").encode("utf-8")[:72]


def _hash_password(plain: str) -> str:
    return _bcrypt.hashpw(_senha_bytes(plain), _bcrypt.gensalt()).decode("utf-8")


def _verify_password(plain: str, hashed: str) -> bool:
    """Senha confere com o hash. Hash inválido/corrompido devolve False em vez
    de estourar — um registro ruim no banco não pode derrubar a rota de login."""
    if not hashed:
        return False
    try:
        return _bcrypt.checkpw(_senha_bytes(plain), str(hashed).encode("utf-8"))
    except (ValueError, TypeError):
        logger.warning("Hash de senha inválido no banco; login recusado")
        return False

# ── Sessão HMAC ────────────────────────────────────────────────────────────────

def _sign_session(user_id: str, role: str, products: list[str], email: str) -> str:
    issued_at    = str(int(_time_module.time()))
    products_str = ",".join(products) if products else "ALL"
    email_b64    = base64.urlsafe_b64encode(email.encode()).decode()
    payload      = f"{user_id}|{role}|{products_str}|{email_b64}|{issued_at}"
    sig          = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(f"{payload}|{sig}".encode()).decode("ascii")


# ── Link de nova senha (11/11/26) ──────────────────────────────────────────────
# Sem tabela: o token leva user_id + validade e é assinado com SECRET_KEY E com o hash da
# senha atual. Trocou a senha, o hash muda e o link morre (uso único); vence em RESET_HORAS.
RESET_HORAS = 48


def _assinatura_reset(user_id: str, expira: int, password_hash: str) -> str:
    msg = f"senha|{user_id}|{expira}|{password_hash or ''}"
    return hmac.new(SECRET_KEY.encode(), msg.encode(), hashlib.sha256).hexdigest()[:40]


def gerar_token_senha(user_id: str, password_hash: str, horas: int = RESET_HORAS,
                      agora: float | None = None) -> str:
    expira = int((agora if agora is not None else _time_module.time()) + horas * 3600)
    return f"{user_id}.{expira}.{_assinatura_reset(user_id, expira, password_hash)}"


def ler_token_senha(token: str, buscar_usuario, agora: float | None = None) -> dict | None:
    """Usuário (dict de get_user_by_id) se o token vale; None se inválido, vencido ou já usado."""
    try:
        user_id, expira_txt, sig = (token or "").rsplit(".", 2)
        expira = int(expira_txt)
    except ValueError:
        return None
    if expira < (agora if agora is not None else _time_module.time()):
        return None
    user = buscar_usuario(user_id)
    if not user or not user.get("is_active"):
        return None
    if not hmac.compare_digest(sig, _assinatura_reset(user_id, expira, user.get("password_hash") or "")):
        return None
    return user


def _decode_session(token: str | None) -> dict | None:
    if not token:
        return None
    try:
        decoded = base64.urlsafe_b64decode(token.encode()).decode()
        payload, sig = decoded.rsplit("|", 1)
        expected = hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        parts = payload.split("|")
        if len(parts) != 5:
            return None
        user_id, role, products_str, email_b64, issued_at = parts
        if _time_module.time() - int(issued_at) > SESSION_MAX_AGE:
            return None
        email    = base64.urlsafe_b64decode(email_b64.encode()).decode()
        products = products_str.split(",")
        return {"user_id": user_id, "role": role, "products": products, "email": email}
    except Exception:
        logger.debug("Cookie de sessão inválido ou expirado")
        return None


def _set_session_cookie(response, user_id: str, role: str, products: list[str], email: str):
    response.set_cookie(
        key="session_token",
        value=_sign_session(user_id, role, products, email),
        httponly=True,
        max_age=SESSION_MAX_AGE,
        samesite="lax",
        secure=COOKIE_SECURE,
    )

# ── Helpers de usuário ─────────────────────────────────────────────────────────

def _get_current_user(request: Request) -> dict:
    return getattr(request.state, "user", {
        "user_id": "legacy",
        "role": "admin",
        "products": ["ALL"],
        "email": BRABO_USER,
    })


def _filter_launches_for_user(launches: list[Launch], user: dict) -> list[Launch]:
    products = user.get("products", ["ALL"])
    if "ALL" in products:
        return launches
    from src.constants import prefixo_produto  # PBC-JAN-27 (Projeto Bancário) é do produto PBB
    return [l for l in launches if prefixo_produto(l.code) in products]

# ── Rate limiting de login ─────────────────────────────────────────────────────
_LOGIN_ATTEMPTS: dict[str, list[float]] = {}
_LOGIN_MAX_ATTEMPTS = 10
_LOGIN_WINDOW_SECONDS = 300
_LOGIN_LAST_CLEANUP: float = 0.0


def _check_login_rate_limit(ip: str) -> bool:
    global _LOGIN_LAST_CLEANUP
    now = _time_module.time()
    if now - _LOGIN_LAST_CLEANUP > 300:
        stale = [k for k, v in list(_LOGIN_ATTEMPTS.items())
                 if not any(now - t < _LOGIN_WINDOW_SECONDS for t in v)]
        for k in stale:
            del _LOGIN_ATTEMPTS[k]
        _LOGIN_LAST_CLEANUP = now
    attempts = [t for t in _LOGIN_ATTEMPTS.get(ip, []) if now - t < _LOGIN_WINDOW_SECONDS]
    _LOGIN_ATTEMPTS[ip] = attempts
    return len(attempts) < _LOGIN_MAX_ATTEMPTS


def _record_login_attempt(ip: str) -> None:
    _LOGIN_ATTEMPTS.setdefault(ip, []).append(_time_module.time())
