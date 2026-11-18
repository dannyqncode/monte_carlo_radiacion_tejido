import math

import numpy as np
import pytest

from phantom import leer_capas, phantom_homogeneo, phantom_multicapa

MULTI = phantom_multicapa([("adiposo", 1), ("musculo", 3), ("hueso_cortical", 1), ("musculo", 5)])


def test_homogeneo():
    p = phantom_homogeneo()
    assert p.caja.limites() == ((-5, 5), (-5, 5), (0, 10))
    assert [m.nombre for m in p.materiales] == ["agua"]


def test_multicapa_planos():
    assert MULTI.planos_z.tolist() == [0, 1, 4, 5, 10]
    assert MULTI.caja.lz == 10
    assert [m.nombre for m in MULTI.materiales] == ["adiposo", "musculo", "hueso_cortical", "musculo"]


@pytest.mark.parametrize("z, uz, capa", [
    (0, 1, 0), (0.5, 0, 0), (1, 1, 1), (1, -1, 0), (4.5, 0, 2), (5, 1, 3), (5, -1, 2), (10, 1, 3), (10, -1, 3),
])
def test_indice_capa(z, uz, capa):
    assert MULTI.indice_capa(z, uz) == capa


def test_fuera_del_phantom():
    with pytest.raises(ValueError):
        MULTI.indice_capa(-0.1)


@pytest.mark.parametrize("z, uz, capa, distancia", [
    (0, 1, 0, 1), (0.5, -1, 0, 0.5), (2, 0.5, 1, 4), (2, -0.5, 1, 2), (4.5, 0, 2, math.inf),
])
def test_distancia_a_frontera_capa(z, uz, capa, distancia):
    assert MULTI.distancia_a_frontera_capa(z, uz, capa) == pytest.approx(distancia)


def test_masa_rebanadas():
    # rebanadas de 2 cm: [0,2] = 1 cm adiposo + 1 cm músculo, [4,6] = 1 cm hueso + 1 cm músculo
    masa = MULTI.masa_rebanadas_g_cm2(np.arange(0, 11, 2))
    assert masa == pytest.approx([0.95 + 1.05, 2 * 1.05, 1.92 + 1.05, 2 * 1.05, 2 * 1.05])
    assert masa.sum() == pytest.approx(0.95 * 1 + 1.05 * 8 + 1.92 * 1)


def test_espesor_invalido():
    with pytest.raises(ValueError):
        phantom_multicapa([("agua", 0)])
    with pytest.raises(ValueError):
        phantom_multicapa([("plomo", 1)])


def test_leer_capas():
    assert leer_capas("adiposo:1, musculo:4.5") == [("adiposo", 1.0), ("musculo", 4.5)]
