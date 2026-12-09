"""
scripts/lead_score_treino_contexto.py — EXPERIMENTO: treina o modelo da pesquisa COM produto e plataforma e
compara com o modelo atual (só pesquisa) deixando um lançamento de fora por vez.

O PAINEL NÃO USA ESTE MODELO. Resultado de 09/12/26 (PLANO_LEAD_SCORING_PLATAFORMA, "Retreino com produto e
plataforma"): corrige a escala (Google observado/previsto 1,39 -> 1,07), mas não muda a ordem dos leads dentro da
plataforma (AUC 0,637 -> 0,639 no Facebook, 0,619 -> 0,623 no Google), e a nota por anúncio/conjunto contra o CPA
final não melhorou de forma consistente. Decisão do Michel: manter o modelo atual. Guardado para repetir o teste
quando fecharem novos lançamentos. Se um dia for adotado, o painel precisa aprender a ler o JSON exportado
(produto e plataforma do lead) — essa leitura não existe no código.

Por que (09/12/26, PLANO_LEAD_SCORING_PLATAFORMA, "Validade do score"): fora da amostra o modelo só-pesquisa
superestimava a compra do lead do Facebook (observado/previsto 0,55–0,83) e subestimava a do Google (1,24–1,74),
e a mesma resposta não pesa igual no INSS e no TJ-SP. Literatura: recalibrar e atualizar o modelo por cenário
(Steyerberg; Van Calster et al., BMC Medicine 2019).

Treina SÓ em quem respondeu (é só nele que o score é calculado). Variáveis:
  - base: uma coluna por (pergunta, resposta) com 300+ respostas + uma por opção de preocupação;
  - efeitos: produto (PES/PI/PBB) e plataforma (meta/google; o resto é a referência);
  - interações "compartilhado + específico" (Daumé 2007): cada coluna da base repetida por produto e por
    plataforma. A regularização L2 puxa a parte específica para zero quando o dado não sustenta — é o
    encolhimento parcial de um modelo hierárquico, sem trocar de biblioteca.
A plataforma do lead é a do mesmo UTM que o score usa (o primeiro que traz ADxxx, depois o mais antigo),
classificada por `_classify_campaign`.

    python scripts/lead_score_dataset.py --saida <pasta>                        # base (1 vez por lançamento novo)
    python scripts/lead_score_treino_contexto.py --entrada <pasta> --validar    # deixa um lançamento de fora por vez
    python scripts/lead_score_treino_contexto.py --entrada <pasta> --exportar <arquivo.json>      # só para estudo
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import scipy.sparse as sp  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

import lead_score_treino as T  # noqa: E402

PRODUTOS = ["PES", "PI", "PBB"]
PLATAFORMAS = ["meta", "google"]          # "outro" (orgânico, e-mail, sem UTM) é a referência
C = 0.5
VARIANTES = {
    "atual (só pesquisa)": dict(efeitos=False, x_prod=False, x_plat=False),
    "+ produto e plataforma": dict(efeitos=True, x_prod=False, x_plat=False),
    "+ resposta × produto": dict(efeitos=True, x_prod=True, x_plat=False),
    "+ resposta × produto e × plataforma": dict(efeitos=True, x_prod=True, x_plat=True),
}


def plataforma_dos_leads(code: str) -> pd.DataFrame:
    """email → plataforma (meta|google|outro), pelo mesmo UTM que o score usa."""
    from sqlalchemy import text

    from frontend.db import _get_engine
    from frontend.services.classificadores import _classify_campaign
    from frontend.services.lead_score import _AD_SQL

    with _get_engine().connect() as c:
        c.execute(text("SET LOCAL statement_timeout = 300000"))
        rows = c.execute(text(
            "SELECT DISTINCT ON (email) email, utm_source, utm_medium, utm_campaign FROM lead_utm_lancamento "
            "WHERE lancamento_codigo = :c AND email <> '' ORDER BY email, (" + _AD_SQL + " IS NULL), primeiro_visto_em"),
            {"c": code}).fetchall()
    canal = {"Meta Ads": "meta", "Google Ads": "google"}
    return pd.DataFrame([(e, canal.get(_classify_campaign(cp or "", s or "", m or "")["channel"], "outro"))
                         for e, s, m, cp in rows], columns=["email", "plataforma"])


def carregar(pasta: Path) -> pd.DataFrame:
    """Respondentes de todos os lançamentos com pesquisa e venda suficientes, com produto e plataforma."""
    dfs = []
    for p in sorted(pasta.glob("*.pkl")):
        if p.stem.endswith(".plat"):
            continue
        d = pd.read_pickle(p)
        if d["respondeu"].sum() < 500 or d["comprou"].sum() < 100:
            continue
        code = p.stem
        cache = pasta / f"{code}.plat.pkl"
        if cache.exists():
            plat = pd.read_pickle(cache)
        else:
            plat = plataforma_dos_leads(code)
            plat.to_pickle(cache)
        d = d[d["respondeu"].astype(bool)].merge(plat, on="email", how="left")
        d["plataforma"] = d["plataforma"].fillna("outro")
        dfs.append(d)
        print(f"{code}: respondentes={len(d)} compradores={int(d['comprou'].sum())} "
              f"plataforma={d['plataforma'].value_counts().to_dict()}", flush=True)
    df = pd.concat(dfs, ignore_index=True)
    for q in T.PERGUNTAS:
        df[q] = df[q].map(T._limpa)
    df["preocup"] = df["preocup"].map(T._norm_txt) if "preocup" in df else ""
    df["y"] = df["comprou"].astype(int)
    df["produto"] = df["launch"].str.split("-").str[0]
    return df.reset_index(drop=True)


class ModeloContexto:
    def __init__(self, efeitos: bool, x_prod: bool, x_plat: bool, c: float = C):
        self.efeitos, self.x_prod, self.x_plat, self.c = efeitos, x_prod, x_plat, c

    def _base(self, df: pd.DataFrame) -> sp.csr_matrix:
        cols = []
        for q in T.PERGUNTAS:
            for v in self.vocab[q]:
                cols.append((df[q].to_numpy() == v).astype(np.float32))
        txt = df["preocup"].fillna("").astype(str)
        for o in T.OPCOES_PREOCUP:
            cols.append(txt.str.contains(o, regex=False).to_numpy().astype(np.float32))
        return sp.csr_matrix(np.column_stack(cols))

    def _x(self, df: pd.DataFrame) -> sp.csr_matrix:
        b = self._base(df)
        parts = [b]
        prod = {k: (df["produto"].to_numpy() == k).astype(np.float32) for k in PRODUTOS}
        plat = {k: (df["plataforma"].to_numpy() == k).astype(np.float32) for k in PLATAFORMAS}
        if self.efeitos:
            parts.append(sp.csr_matrix(np.column_stack([prod[k] for k in PRODUTOS] + [plat[k] for k in PLATAFORMAS])))
        if self.x_prod:
            parts += [sp.diags(prod[k]) @ b for k in PRODUTOS]
        if self.x_plat:
            parts += [sp.diags(plat[k]) @ b for k in PLATAFORMAS]
        return sp.hstack(parts).tocsr()

    def fit(self, df: pd.DataFrame) -> "ModeloContexto":
        self.vocab = {q: [v for v, n in df[q].value_counts().items() if v and n >= T.MIN_RESPOSTA] for q in T.PERGUNTAS}
        self.lr = LogisticRegression(C=self.c, max_iter=1000).fit(self._x(df), df["y"].values)
        return self

    def prever(self, df: pd.DataFrame) -> np.ndarray:
        return self.lr.predict_proba(self._x(df))[:, 1]

    def exportar(self) -> dict:
        """Coeficientes por bloco, com nome (quem ler o JSON não depende da posição das colunas)."""
        w = [float(x) for x in self.lr.coef_[0]]
        nb = sum(len(self.vocab[q]) for q in T.PERGUNTAS) + len(T.OPCOES_PREOCUP)
        i = nb
        out = {"base": w[:nb], "produto": {}, "plataforma": {}, "x_produto": {}, "x_plataforma": {}}
        if self.efeitos:
            for k in PRODUTOS:
                out["produto"][k] = w[i]; i += 1
            for k in PLATAFORMAS:
                out["plataforma"][k] = w[i]; i += 1
        if self.x_prod:
            for k in PRODUTOS:
                out["x_produto"][k] = w[i:i + nb]; i += nb
        if self.x_plat:
            for k in PLATAFORMAS:
                out["x_plataforma"][k] = w[i:i + nb]; i += nb
        assert i == len(w)
        return out


def _auc(y, p) -> float:
    y = np.asarray(y)
    return float(roc_auc_score(y, p)) if y.sum() >= 20 and (1 - y).sum() >= 20 else float("nan")


def validar(df: pd.DataFrame, testes: list[str] | None, c: float) -> pd.DataFrame:
    """Deixa um lançamento de fora por vez. AUC geral e dentro de cada plataforma; observado ÷ previsto por plataforma."""
    linhas = []
    for code in (testes or sorted(df["launch"].unique())):
        tr, te = df[df["launch"] != code], df[df["launch"] == code]
        for nome, kw in VARIANTES.items():
            p = ModeloContexto(**kw, c=c).fit(tr).prever(te)
            r = {"lançamento": code, "variante": nome, "auc": _auc(te["y"], p)}
            for pl in PLATAFORMAS:
                mk = (te["plataforma"] == pl).to_numpy()
                r[f"auc_{pl}"] = _auc(te["y"].to_numpy()[mk], p[mk])
                r[f"obs/prev_{pl}"] = te["y"].to_numpy()[mk].mean() / p[mk].mean() if mk.any() else float("nan")
            linhas.append(r)
        print(pd.DataFrame([x for x in linhas if x["lançamento"] == code]).round(3).to_string(index=False), flush=True)
    t = pd.DataFrame(linhas)
    print("\nMÉDIA (deixa um de fora)")
    print(t.groupby("variante", sort=False).mean(numeric_only=True).round(3).to_string())
    return t


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True, help="pasta dos .pkl de lead_score_dataset.py")
    ap.add_argument("--validar", action="store_true")
    ap.add_argument("--testes", help="só estes lançamentos na validação (vírgula)")
    ap.add_argument("--excluir", default="", help="fora do treino e da validação (vírgula), ex.: carrinho aberto")
    ap.add_argument("--variante", default="+ resposta × produto e × plataforma", choices=list(VARIANTES))
    ap.add_argument("--c", type=float, default=C)
    ap.add_argument("--exportar")
    a = ap.parse_args()
    df = carregar(Path(a.entrada))
    if a.excluir:
        df = df[~df["launch"].isin(a.excluir.split(","))]
    print("lançamentos:", ", ".join(sorted(df["launch"].unique())), flush=True)
    t = validar(df, a.testes.split(",") if a.testes else None, a.c) if a.validar else None
    if a.exportar:
        m = ModeloContexto(**VARIANTES[a.variante], c=a.c).fit(df)
        modelo = {
            "perguntas": T.PERGUNTAS,
            "vocab": m.vocab,
            "multi": {"preocup": T.OPCOES_PREOCUP},
            "produtos": PRODUTOS,
            "plataformas": PLATAFORMAS,
            "variante": a.variante,
            "intercepto": float(m.lr.intercept_[0]),
            "coef": m.exportar(),
            "lancamentos": sorted(df["launch"].unique().tolist()),
            "observacao": "treinado só em respondentes; p é a chance de compra de quem respondeu, por produto e plataforma",
        }
        if t is not None:
            mv = t[t["variante"] == a.variante].mean(numeric_only=True)
            modelo["validacao"] = {k: round(float(v), 4) for k, v in mv.items()}
        Path(a.exportar).write_text(json.dumps(modelo, ensure_ascii=False), encoding="utf-8")
        print("modelo exportado:", a.exportar)


if __name__ == "__main__":
    main()
