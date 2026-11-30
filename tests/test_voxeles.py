import math

import numpy as np
import pytest

from voxeles import Lienzo, PhantomVoxel


def test_masas_y_volumen():
    ph = PhantomVoxel(["agua", "hueso_cortical"], np.array([[[0, 1]]]), 1.0)
    assert ph.volumen_voxel_cm3 == 1.0
    assert ph.masas_kg().ravel().tolist() == pytest.approx([1e-3, 1.92e-3])


def test_tamano_distinto_por_eje():
    ph = PhantomVoxel(["agua"], np.zeros((2, 3, 4)), (0.5, 1.0, 2.0), (-1, -1, 0))
    assert ph.maximos.tolist() == [0.0, 2.0, 8.0]
    assert ph.volumen_voxel_cm3 == 1.0


def test_indice_dentro_y_fuera():
    ph = PhantomVoxel(["agua"], np.zeros((4, 4, 4)), 0.5, (-1, -1, -1))
    assert ph.indice(-0.99, 0.0, 0.99) == (0, 2, 3)
    assert ph.indice(1.0, 0.0, 0.0) is None
    assert ph.indice(0.0, -1.01, 0.0) is None
    assert ph.material_en(0, 0, 0) == "agua" and ph.material_en(5, 0, 0) is None


@pytest.mark.parametrize("kwargs", [
    dict(materiales=["agua"], indices=np.array([[[1]]]), tamano_cm=1.0),
    dict(materiales=["agua"], indices=np.zeros((2, 2)), tamano_cm=1.0),
    dict(materiales=["agua"], indices=np.zeros((1, 1, 1)), tamano_cm=0.0),
    dict(materiales=["agua"], indices=np.zeros((1, 1, 1)), tamano_cm=1.0, organos=np.ones((1, 1, 1))),
])
def test_datos_invalidos(kwargs):
    with pytest.raises(ValueError):
        PhantomVoxel(**kwargs)


def test_volumen_de_esfera_y_cascara():
    L = Lienzo((-3, -3, -3), (3, 3, 3), 0.05)
    L.pintar(L.elipsoide((0, 0, 0), (2, 2, 2)), "agua", "esfera")
    ph = L.phantom()
    v = (ph.organos == 1).sum() * ph.volumen_voxel_cm3
    assert v == pytest.approx(4 / 3 * math.pi * 8, rel=0.01)
    _, m = L.elipsoide((0, 0, 0), (2, 2, 2), grosor=0.5)
    assert m.sum() * ph.volumen_voxel_cm3 == pytest.approx(4 / 3 * math.pi * (8 - 1.5 ** 3), rel=0.02)


def test_masa_por_organo():
    L = Lienzo((-2, -2, -2), (2, 2, 2), 0.1)
    L.pintar(L.elipsoide((0, 0, 0), (1, 1, 1)), "hueso_cortical", "hueso")
    ph = L.phantom()
    m = ph.masa_organos_kg()
    assert ph.nombres_organos == ["ninguno", "hueso"]
    assert m[1] == pytest.approx(4 / 3 * math.pi * 1.92e-3, rel=0.02)
    assert m.sum() == pytest.approx(ph.masas_kg().sum())


def test_rotacion_intercambia_ejes():
    L = Lienzo((-3, -3, -1), (3, 3, 1), 0.1)
    _, sin_girar = L.elipsoide((0, 0, 0), (2.5, 0.5, 0.5))
    _, girado = L.elipsoide((0, 0, 0), (2.5, 0.5, 0.5), rot_z=90)
    assert np.array_equal(girado, np.transpose(sin_girar, (1, 0, 2)))


def test_orden_de_pintado_y_restricciones():
    L = Lienzo((-2, -2, -2), (2, 2, 2), 0.1)
    L.pintar(L.elipsoide((0, 0, 0), (1.5, 1.5, 1.5)), "agua", "grande")
    L.pintar(L.elipsoide((0, 0, 0), (0.5, 0.5, 0.5)), "hueso_cortical")
    L.pintar(L.elipsoide((1.8, 0, 0), (0.5, 0.5, 0.5)), "adiposo", solo_sobre=["agua"])
    ph = L.phantom()
    assert ph.material_en(0, 0, 0) == "hueso_cortical"
    assert ph.organos[ph.indice(0, 0, 0)] == 0                 # el hueso quitó la etiqueta del órgano
    assert ph.material_en(1.45, 0, 0) == "adiposo"             # dentro del agua
    assert ph.material_en(1.9, 0, 0) == "aire"                 # fuera del agua no se pintó
    assert ph.material_en(0, 0, 1.0) == "agua"


def test_condicion_recorta():
    L = Lienzo((-2, -2, -2), (2, 2, 2), 0.1)
    L.pintar(L.elipsoide((0, 0, 0), (1, 1, 1), condicion=lambda x, y, z: z > 0), "agua")
    ph = L.phantom()
    assert ph.material_en(0, 0, 0.5) == "agua" and ph.material_en(0, 0, -0.5) == "aire"
