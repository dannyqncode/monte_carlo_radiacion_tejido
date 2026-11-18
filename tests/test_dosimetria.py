import numpy as np
import pytest

from dosimetria import KEV_A_J, MallaVoxeles, dosis_gy
from phantom import phantom_homogeneo, phantom_multicapa


def test_conversion_kev_a_julios():
    assert KEV_A_J == 1.602176634e-16
    # 1 MeV depositado en 1 g: 1.602e-13 J / 1e-3 kg = 1.602e-10 Gy
    assert dosis_gy(1000, 1e-3) == pytest.approx(1.602176634e-10)


def test_malla_y_volumen():
    m = MallaVoxeles(phantom_homogeneo(), 20, 20, 50)
    assert m.tamano_cm == (0.5, 0.5, 0.2)
    assert m.volumen_voxel_cm3 == pytest.approx(0.05)
    assert m.centros[2][0] == pytest.approx(0.1)


def test_masas_agua():
    m = MallaVoxeles(phantom_homogeneo(), 10, 10, 10)
    masas = m.masas_kg()
    assert masas.shape == (10, 10, 10)
    assert masas == pytest.approx(np.full((10, 10, 10), 1e-3))  # 1 cm3 de agua = 1 g
    assert masas.sum() == pytest.approx(1.0)                   # 1000 cm3 = 1 kg


def test_masas_multicapa_con_voxel_mixto():
    p = phantom_multicapa([("adiposo", 1.5), ("hueso_cortical", 8.5)])
    m = MallaVoxeles(p, 1, 1, 5)  # vóxeles de 10 x 10 x 2 cm
    masa_z = m.masas_kg()[0, 0]
    assert masa_z[0] == pytest.approx(100 * (0.95 * 1.5 + 1.92 * 0.5) * 1e-3)
    assert masa_z[1] == pytest.approx(100 * 1.92 * 2 * 1e-3)


@pytest.mark.parametrize("punto, esperado", [
    ((0, 0, 0), (5, 5, 0)), ((-5, -5, 0), (0, 0, 0)), ((5, 5, 10), (9, 9, 9)), ((-0.01, 4.99, 9.99), (4, 9, 9)),
])
def test_indice(punto, esperado):
    assert MallaVoxeles(phantom_homogeneo(), 10, 10, 10).indice(*punto) == esperado


def test_indice_fuera():
    with pytest.raises(ValueError):
        MallaVoxeles(phantom_homogeneo(), 10, 10, 10).indice(0, 0, 13)
