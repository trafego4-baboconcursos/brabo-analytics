"""Anúncio que só existe no Google não tem imagem em `drive_thumbnails` (só Meta/Drive): a miniatura e o player vêm do
`video_id` (AD200, AD201 e AD202 da pré-quali do PI-JAN-27, 23/12/26)."""
import pytest

from frontend.core import templates

THUMB_META = {"AD030": {"thumb": "/meta-thumb.jpg", "preview": "/meta.jpg", "name": "x"}}


def _linha(code, origem, video_id):
    return {"ad_code": code, "nome": f"{code} - PQ", "origem": origem, "video_id": video_id, "gasto": 10.0, "leads": 1,
            "cpl": 10.0, "views": 5, "views_50": 1, "cpv": 2.0, "pct_50": 1.0, "vendas": 0, "roas": 0.0, "ctr": 1.0}


def _bloco(linhas, thumbs, plataforma=None):
    return templates.env.from_string(
        '{% from "_macros_criativos.html" import bloco_criativos with context %}'
        "{{ bloco_criativos(rows, 't', 't', '', modo='video', plataforma=p) }}"
    ).render(rows=linhas, drive_thumbnails=thumbs, p=plataforma)


@pytest.mark.parametrize("thumbs", [THUMB_META, {}])
def test_bloco_mostra_o_video_de_anuncio_so_do_google(thumbs):
    html = _bloco([_linha("AD200", "Google", "vid200")], thumbs)
    assert "i.ytimg.com/vi/vid200/" in html
    assert 'data-preview="https://www.youtube.com/embed/vid200"' in html
    assert 'data-plataforma="google"' in html


def test_bloco_do_google_nao_usa_a_imagem_do_meta():
    html = _bloco([_linha("AD030", "Google", "vid030")], THUMB_META, "Google")
    assert "vid030" in html and "/meta-thumb.jpg" not in html


def test_linha_somada_das_duas_plataformas_continua_com_a_imagem_do_meta():
    html = _bloco([_linha("AD030", "Google + Meta", "vid030")], THUMB_META)
    assert "/meta-thumb.jpg" in html and "vid030" not in html
    assert "data-plataforma" not in html


def test_debriefing_mostra_o_video_do_google():
    html = templates.env.from_string(
        '{% from "debriefing/_macros.html" import thumb_td with context %}{{ thumb_td("AD200", {"plataforma": "google"}, "vid200") }}'
    ).render(has_thumbs=True, drive_thumbnails=THUMB_META)
    assert "i.ytimg.com/vi/vid200/" in html and "embed/vid200" in html
