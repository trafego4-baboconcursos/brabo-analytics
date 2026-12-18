from datetime import date
import pytest
from scripts.comparar_etapas import completos, media, metricas, planos, segmento


def test_alinha_dias_e_alias():
    cal = {
        "PBC-JAN-27": (date(2026, 12, 14), date(2027, 1, 1)),
        "PBB-NOV-26": (date(2026, 10, 12), date(2026, 11, 1)),
        "PI-NOV-26": (date(2026, 10, 12), date(2026, 11, 1)),
    }
    ini, fim, refs = planos(cal, "PBC-JAN-27", date(2026, 12, 15), 1, 3, date(2026, 12, 18))
    assert refs == [("PBB-NOV-26", date(2026, 10, 13), date(2026, 10, 15))]
    with pytest.raises(ValueError):
        planos(cal, "PBC-JAN-27", None, 1, 5, date(2026, 12, 18))


def test_referencia():
    assert not completos([(1, 10), (1, 20), (2, 0)], 2)
    assert media([[2, None], [4, 2]]) == [3, None]
    assert metricas([(1, 10, 100, 5, 0, 20, 10, 5, 50)]) == [10, 100, 2, 5, 0.5, 1, 10, None]


def test_tags():
    a = segmento("[MA][frio][reels][PI-JAN-27][14.12.26]", "Frio")
    assert a == segmento("[MA][frio][reels][PI-NOV-26][12.10.26]", "Frio")
    assert a != segmento("[MA][frio][principal][PI-NOV-26]", "Frio")
