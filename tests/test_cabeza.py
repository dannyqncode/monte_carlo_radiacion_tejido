import math

import numpy as np
import pytest

from cabeza import CRISTALINO, OJO_X, OJO_Y, OJO_Z, construir_cabeza
from fuente_tc import HazTC


@pytest.fixture(scope="module")
def cabeza():
    return construir_cabeza(0.1)


def test_estructuras_en_su_lugar(cabeza):
    lente_y = OJO_Y + CRISTALINO["desplazamiento"]
    for lado in (-1, 1):
        assert cabeza.material_en(lado * OJO_X, lente_y, OJO_Z) == "cristalino"
        assert cabeza.material_en(lado * OJO_X, OJO_Y - 0.3, OJO_Z) == "agua"            # humor vítreo
        assert cabeza.material_en(lado * OJO_X, OJO_Y + 1.6, OJO_Z) == "aire"            # delante de la córnea
    assert cabeza.material_en(0, -1, 5) == "cerebro"
    assert cabeza.material_en(0, 0, 12.3) == "aire"
    assert cabeza.material_en(0, -0.6, 11.3) == "hueso_cortical"                         # bóveda craneal


def test_masas_de_los_organos(cabeza):
    m = dict(zip(cabeza.nombres_organos, 1000 * cabeza.masa_organos_kg()))   # g
    assert 0.25 < m["cristalino"] < 0.5        # dos cristalinos
    assert 6 < m["humor_vitreo"] < 10
    assert 1200 < m["cerebro"] < 1800


def test_simetria_izquierda_derecha(cabeza):
    assert np.array_equal(cabeza.organos, cabeza.organos[::-1])


def test_haz_fijo_de_frente():
    haz = HazTC(60, 0, 0, ancho_corte_cm=1.0, angulo_grados=0.0)
    rng = np.random.default_rng(0)
    for _ in range(200):
        r, u = haz.emitir(rng)
        assert math.isclose(math.hypot(*u), 1.0)
        assert r[1] == pytest.approx(54.0) and u[1] < 0
        t = -r[1] / u[1]                                   # cruce con el plano y = 0
        assert abs(r[0] + t * u[0]) <= 12 + 1e-9 and abs(r[2] + t * u[2]) <= 0.5 + 1e-9


def test_rotacion_cubre_todos_los_angulos():
    haz = HazTC(60, 0, 0)
    rng = np.random.default_rng(1)
    angulos = [math.degrees(math.atan2(*haz.emitir(rng)[0][:2])) % 360 for _ in range(4000)]
    conteo = np.histogram(angulos, bins=4, range=(0, 360))[0]
    assert conteo.min() > 900


def test_inclinacion_sube_el_lado_anterior():
    haz = HazTC(60, 0, 0, ancho_corte_cm=0.01, angulo_grados=90.0, inclinacion_grados=20)
    rng = np.random.default_rng(2)
    for _ in range(200):
        r, u = haz.emitir(rng)
        t = -r[0] / u[0]                                   # cruce con el plano medio x = 0
        y, z = r[1] + t * u[1], r[2] + t * u[2]
        assert z == pytest.approx(y * math.tan(math.radians(20)), abs=0.02)


def test_haz_invalido():
    with pytest.raises(ValueError):
        HazTC(500, 0, 0)
    with pytest.raises(ValueError):
        HazTC(60, 1, 0)
    with pytest.raises(ValueError):
        HazTC(60, 0, 0, inclinacion_grados=40)
