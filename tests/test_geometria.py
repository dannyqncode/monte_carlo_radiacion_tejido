import numpy as np
import pytest

from geometria import (DENTRO, FRONTERA, FUERA, Caja, clasificar_punto,
                       clasificar_puntos, distancia_a_salida, distancia_borde,
                       esta_dentro)

# -5 <= x <= 5, -5 <= y <= 5, 0 <= z <= 10
CAJA = Caja(10, 10, 10)


def test_limites():
    assert CAJA.limites() == ((-5, 5), (-5, 5), (0, 10))
    assert Caja(4, 6, 20).limites() == ((-2, 2), (-3, 3), (0, 20))


@pytest.mark.parametrize("lados", [(0, 10, 10), (10, -1, 10), (10, 10, np.nan)])
def test_lados_invalidos(lados):
    with pytest.raises(ValueError):
        Caja(*lados)


@pytest.mark.parametrize("punto", [
    (0, 0, 5),
    (4.9, -4.9, 0.1),
    (0, 0, 9.999),
])
def test_dentro(punto):
    assert clasificar_punto(CAJA, *punto) == DENTRO


@pytest.mark.parametrize("punto", [
    (0, 0, -0.1),
    (0, 0, 10.1),
    (5.1, 0, 5),
    (0, -5.1, 5),
    (6, 6, 12),
    (0, 0, -5),  # la caja no está centrada en z
])
def test_fuera(punto):
    assert clasificar_punto(CAJA, *punto) == FUERA


@pytest.mark.parametrize("punto", [
    (0, 0, 0),
    (0, 0, 10),
    (5, 0, 5),
    (-5, 0, 5),
    (0, 5, 5),
    (5, 5, 5),     # arista
    (5, -5, 10),   # vértice
])
def test_frontera(punto):
    assert clasificar_punto(CAJA, *punto) == FRONTERA


def test_redondeo():
    # 0.1 + 0.2 = 0.30000000000000004
    assert clasificar_punto(Caja(0.6, 1, 1), 0.1 + 0.2, 0, 0.5) == FRONTERA


def test_distancia_borde():
    assert distancia_borde(CAJA, [3, -2, 7.5]) == 2
    assert distancia_borde(CAJA, [0, 0, -2]) == -2


def test_esta_dentro():
    assert esta_dentro(CAJA, 0, 0, 5)
    assert esta_dentro(CAJA, 0, 0, 0)
    assert not esta_dentro(CAJA, 0, 0, 0, incluir_frontera=False)
    assert not esta_dentro(CAJA, 0, 0, -1)


def test_varios_puntos():
    puntos = [[0, 0, 5], [5, 0, 5], [0, 0, -2]]
    assert list(clasificar_puntos(CAJA, puntos)) == [DENTRO, FRONTERA, FUERA]


@pytest.mark.parametrize("puntos", [[np.nan, 0, 5], [[1, 2]]])
def test_entrada_invalida(puntos):
    with pytest.raises(ValueError):
        clasificar_puntos(CAJA, puntos)


@pytest.mark.parametrize("punto, direccion, esperada", [
    ((0, 0, 0), (0, 0, 1), 10),             # entra por z = 0 y cruza toda la caja
    ((0, 0, 5), (0, 0, -1), 5),
    ((0, 0, 5), (1, 0, 0), 5),
    ((4, 0, 5), (1, 0, 0), 1),
    ((0, 0, 5), (0.6, 0.8, 0), 5 / 0.8),     # sale por y = 5 antes que por x = 5
    ((0, 0, 0), (0, 0, -1), 0),              # en la cara, saliendo
])
def test_distancia_a_salida(punto, direccion, esperada):
    assert distancia_a_salida(CAJA, punto, direccion) == pytest.approx(esperada)


def test_punto_de_salida_esta_en_la_frontera():
    rng = np.random.default_rng(1)
    for _ in range(200):
        p = rng.uniform([-5, -5, 0], [5, 5, 10])
        u = rng.normal(size=3)
        u /= np.linalg.norm(u)
        salida = p + distancia_a_salida(CAJA, p, u) * u
        assert clasificar_punto(CAJA, *salida, tol=1e-9) == FRONTERA
