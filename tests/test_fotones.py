import numpy as np
import pytest

from fotones import ABSORBIDO, ACTIVO, ESCAPADO, Foton


def foton_base():
    return Foton(100, (0, 0, 0), (0, 0, 1))


def test_creacion():
    f = foton_base()
    assert f.energia_kev == 100
    assert np.array_equal(f.posicion, [0, 0, 0])
    assert np.array_equal(f.direccion, [0, 0, 1])


def test_tipos_y_dimensiones():
    f = foton_base()
    assert isinstance(f.energia_kev, float)
    for v in (f.posicion, f.direccion):
        assert v.shape == (3,)
        assert v.dtype == float


def test_direccion_se_normaliza():
    f = Foton(100, (0, 0, 0), (3, 0, 4))
    assert f.direccion == pytest.approx([0.6, 0, 0.8])
    assert np.linalg.norm(f.direccion) == pytest.approx(1)


@pytest.mark.parametrize("direccion", [(0, 0, 0), (1, 0), (np.nan, 0, 1), (np.inf, 0, 0)])
def test_direccion_invalida(direccion):
    with pytest.raises(ValueError):
        Foton(100, (0, 0, 0), direccion)


@pytest.mark.parametrize("energia", [0.999, 300.1, 0, -50, np.nan])
def test_energia_fuera_de_intervalo(energia):
    with pytest.raises(ValueError):
        Foton(energia, (0, 0, 0), (0, 0, 1))


@pytest.mark.parametrize("energia", [1, 300])
def test_energia_en_los_extremos(energia):
    assert Foton(energia, (0, 0, 0), (0, 0, 1)).energia_kev == energia


def test_actualizar_posicion():
    f = foton_base()
    f.posicion = (1.5, -2, 3)
    assert np.array_equal(f.posicion, [1.5, -2, 3])
    with pytest.raises(ValueError):
        f.posicion = (1, 2)


def test_actualizar_direccion():
    f = foton_base()
    f.direccion = (1, 1, 0)
    assert f.direccion == pytest.approx([1 / np.sqrt(2), 1 / np.sqrt(2), 0])
    with pytest.raises(ValueError):
        f.direccion = (0, 0, 0)
    assert f.direccion == pytest.approx([1 / np.sqrt(2), 1 / np.sqrt(2), 0])


def test_actualizar_energia():
    f = foton_base()
    f.energia_kev = 45.5
    assert f.energia_kev == 45.5
    with pytest.raises(ValueError):
        f.energia_kev = 0.5
    assert f.energia_kev == 45.5  # un valor rechazado no cambia el estado


def test_copias_no_modifican_el_estado():
    f = foton_base()
    r = f.posicion
    r[0] = 99
    assert f.posicion[0] == 0


def test_estado_inicial():
    f = foton_base()
    assert f.activo and f.estado == ACTIVO
    assert f.n_interacciones == 0
    assert f.trayectoria is None


def test_mover():
    f = Foton(100, (0, 0, 0), (0, 3, 4))
    f.mover(5)
    assert f.posicion == pytest.approx([0, 3, 4])
    for s in (-1, np.nan):
        with pytest.raises(ValueError):
            f.mover(s)


def test_terminado_no_se_puede_modificar():
    f = foton_base()
    f.terminar(ABSORBIDO)
    assert not f.activo and f.estado == ABSORBIDO
    with pytest.raises(RuntimeError):
        f.mover(1)
    with pytest.raises(RuntimeError):
        f.energia_kev = 50
    with pytest.raises(RuntimeError):
        f.terminar(ESCAPADO)


def test_razon_desconocida():
    with pytest.raises(ValueError):
        foton_base().terminar("perdido")


def test_registro_de_trayectoria():
    f = Foton(60, (0, 0, 0), (0, 0, 1), registrar_trayectoria=True)
    f.mover(2)
    f.registrar("compton")
    f.terminar(ESCAPADO)
    assert [p[4] for p in f.trayectoria] == ["inicio", "compton", ESCAPADO]
    assert f.trayectoria[1][:4] == (0, 0, 2, 60)
