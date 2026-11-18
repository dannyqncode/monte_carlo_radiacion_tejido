import numpy as np
import pytest

from estadistica import TallyHistorias


def test_media_y_error_contra_numpy():
    rng = np.random.default_rng(0)
    x = rng.exponential(2.0, size=1000)
    t = TallyHistorias(1)
    for v in x:
        t.sumar(0, v)
        t.cerrar_historia()
    assert t.media()[0] == pytest.approx(x.mean())
    assert t.error_estandar()[0] == pytest.approx(x.std(ddof=1) / np.sqrt(len(x)))


def test_historia_agrupa_varias_contribuciones():
    # dos depósitos de 1 en la misma historia cuentan como una muestra de 2, no como dos de 1
    t = TallyHistorias(1)
    t.sumar(0, 1.0)
    t.sumar(0, 1.0)
    t.cerrar_historia()
    t.cerrar_historia()  # historia sin depósitos: contribución 0
    assert t.suma2[0] == 4
    assert t.media()[0] == 1
    assert t.error_estandar()[0] == pytest.approx(np.std([2, 0], ddof=1) / np.sqrt(2))


def test_error_decrece_como_raiz_de_n():
    rng = np.random.default_rng(1)
    errores = []
    for n in (1_000, 16_000):
        t = TallyHistorias(1)
        for v in rng.random(n):
            t.sumar(0, v)
            t.cerrar_historia()
        errores.append(t.error_estandar()[0])
    assert errores[0] / errores[1] == pytest.approx(4, rel=0.05)


def test_bins_vacios_e_incertidumbre_relativa():
    t = TallyHistorias(3)
    for v in (1.0, 3.0):
        t.sumar(1, v)
        t.cerrar_historia()
    assert t.media().tolist() == [0, 2, 0]
    r = t.incertidumbre_relativa()
    assert np.isnan(r[0]) and np.isnan(r[2])
    assert r[1] == pytest.approx(np.std([1, 3], ddof=1) / np.sqrt(2) / 2)


def test_usos_invalidos():
    t = TallyHistorias(2)
    with pytest.raises(IndexError):
        t.sumar(2, 1.0)
    with pytest.raises(RuntimeError):
        t.media()
    t.sumar(0, 1.0)
    with pytest.raises(RuntimeError):
        t.media()  # historia abierta
