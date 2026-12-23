from frontend.services import criativo_midia as cm


def test_codigo_do_anuncio_no_nome_do_arquivo():
    assert cm._codigo("AD387 - Ivan Carro + leg - PES-NOV-26 (Story).mp4") == "AD387"
    assert cm._codigo("AD123-PQ - INSS [PI-NOV-26] .mp4") == "AD123"
    assert cm._codigo("Card 2 - TJ-SP.jpg") is None
    assert cm._codigo("AD-TR35 - Black") == "AD-TR35"


def test_ordem_dos_quadros_do_carrossel():
    nomes = ["AD417 - Card 10.png", "AD417 - Card 2.png", "AD417 - Card 1.png", "AD417 - Cards - capa.png", "Card 3 - TJ-SP.jpg"]
    assert sorted(nomes, key=cm._ordem) == [
        "AD417 - Cards - capa.png", "AD417 - Card 1.png", "AD417 - Card 2.png", "Card 3 - TJ-SP.jpg", "AD417 - Card 10.png",
    ]


def test_mesma_arte_em_varios_tamanhos_nao_e_carrossel():
    for nome in ("AD210 - 1080X1350.jpg", "AD210 - 1200X628.jpg", "AD210 - 1080x1920.jpg"):
        assert cm._FORMATO_RE.search(nome)
    assert not cm._FORMATO_RE.search("AD417 - Card 3.png")


def test_tipo_do_arquivo():
    assert cm._tipo_arquivo({"mimeType": "image/png", "name": "a.png"}) == "image"
    assert cm._tipo_arquivo({"mimeType": "video/mp4", "name": "a.mp4"}) == "drive_video"
    assert cm._tipo_arquivo({"mimeType": "application/octet-stream", "name": "a.MOV"}) == "drive_video"
    assert cm._tipo_arquivo({"mimeType": "application/vnd.google-apps.document", "name": "prompt"}) is None


# ── Mesmo código, criativos diferentes no Meta e no Google (AD030 do PI-JAN-27, 23/12/26) ─────────────────────────────

def _fontes(monkeypatch, meta=None, google=None, drive=None):
    monkeypatch.setattr(cm, "_indexar_drive", lambda _l: {"AD030": drive} if drive else {})
    monkeypatch.setattr(cm, "_meta", lambda _l, _a: meta and {
        "nome": meta, "item": {"kind": "image", "src": "/meta.jpg", "nome": "Imagem do anúncio (Meta)"}})
    monkeypatch.setattr(cm, "_youtube", lambda _l, _a: google and {
        "nome": google, "item": {"kind": "youtube", "src": "https://www.youtube.com/embed/x", "nome": "Vídeo (YouTube)"}})


_META, _GOOGLE = "AD030 - PQ - CX M V4 - PI-JAN-27", "AD030 - PQ - INSS - PI-JAN-27"
_DRIVE = {"nome": _META, "imagens": [], "videos": [{"kind": "drive_video", "id": "abc", "nome": _META + " (Feed).mp4"}]}


def test_linha_do_meta_nao_mostra_o_video_do_google_com_outro_nome(monkeypatch):
    _fontes(monkeypatch, meta=_META, google=_GOOGLE)
    r = cm._montar("PI-JAN-27", "AD030")
    assert [i["kind"] for i in r["itens"]] == ["image"]
    assert r["nome"] == _META


def test_mesmo_anuncio_nas_duas_plataformas_continua_tocando_o_youtube(monkeypatch):
    _fontes(monkeypatch, meta=_META, google="AD030 -  pq - cx m v4 - PI-JAN-27")
    assert [i["kind"] for i in cm._montar("PI-JAN-27", "AD030")["itens"]] == ["youtube", "image"]


def test_anuncio_so_do_google_mostra_o_youtube(monkeypatch):
    _fontes(monkeypatch, google=_GOOGLE)
    assert [i["kind"] for i in cm._montar("PI-JAN-27", "AD030")["itens"]] == ["youtube"]


def test_linha_do_google_mostra_so_o_video_do_google(monkeypatch):
    _fontes(monkeypatch, meta=_META, google=_GOOGLE, drive=_DRIVE)
    r = cm._montar("PI-JAN-27", "AD030", "google")
    assert [i["kind"] for i in r["itens"]] == ["youtube"]
    assert r["nome"] == _GOOGLE
    assert [i["kind"] for i in cm._montar("PI-JAN-27", "AD030")["itens"]][0] == "drive_video"


def test_cache_separa_as_plataformas(monkeypatch):
    _fontes(monkeypatch, meta=_META, google=_GOOGLE)
    monkeypatch.setattr(cm, "_manifesto_cache", {})
    assert cm.resolver("PI-JAN-27", "AD030")["nome"] == _META
    assert cm.resolver("PI-JAN-27", "AD030", "google")["nome"] == _GOOGLE
