from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from frontend.services.capacidades_ia import relatorio_ia


def test_painel_e_acesso(tmp_path):
    admin = {"role":"admin"}
    for pessoa in (None, {"role":"leitura"}, {"role":"analista"}, {"role":"trafego"}):
        assert relatorio_ia(pessoa) is None
    fonte = Path(__file__).resolve().parents[1]/"frontend/templates"
    tpl = Environment(loader=FileSystemLoader(fonte), autoescape=True).get_template("capacidades_ia.html")
    dados = relatorio_ia(admin)
    assert dados and dados["perfis"] >= 7
    assert "Capacidades de IA" in tpl.render(current_user=admin, capacidades_ia=dados)
    assert not tpl.render(current_user={"role":"leitura"}, capacidades_ia=dados).strip()
    dados["pendencias"] = [dict(area="ia",tipo="aviso",operacao="<script>",detalhe="exemplo")]
    assert "<script>" not in tpl.render(current_user=admin, capacidades_ia=dados)
    arq = tmp_path/"invalido.json"
    assert relatorio_ia(admin, arq) is None
    for formato in ("{", "[]", '{"versao":1}'):
        arq.write_text(formato)
        assert relatorio_ia(admin, arq) is None
