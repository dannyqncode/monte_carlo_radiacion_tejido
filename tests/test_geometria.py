"""
Pruebas de la geometría. Ejecutar desde la carpeta raíz del proyecto con:

    python -m pytest -v

Caja de prueba: 10 cm x 10 cm x 10 cm, es decir
    -5 <= x <= 5,  -5 <= y <= 5,  0 <= z <= 10   (cm)
"""

import numpy as np
import pytest

from geometria import (DENTRO, FRONTERA, FUERA, Caja, clasificar_punto,
                       clasificar_puntos, esta_dentro)

CAJA = Caja(lado_x_cm=10.0, lado_y_cm=10.0, lado_z_cm=10.0)


# 1. Límites --------------------------------------------------------------

def test_limites_de_la_caja():
    assert CAJA.limites_cm() == ((-5.0, 5.0), (-5.0, 5.0), (0.0, 10.0))


def test_limites_caja_no_cubica():
    caja = Caja(lado_x_cm=4.0, lado_y_cm=6.0, lado_z_cm=20.0)
    assert caja.limites_cm() == ((-2.0, 2.0), (-3.0, 3.0), (0.0, 20.0))


@pytest.mark.parametrize("lados", [(0, 10, 10), (10, -1, 10), (10, 10, float("nan"))])
def test_lados_invalidos_se_rechazan(lados):
    with pytest.raises(ValueError):
        Caja(*lados)


# 2. Puntos interiores ----------------------------------------------------

@pytest.mark.parametrize("punto", [
    (0.0, 0.0, 5.0),      # centro de la caja
    (4.9, -4.9, 0.1),     # cerca de una esquina, pero dentro
    (0.0, 0.0, 9.999),    # muy cerca de la cara posterior
])
def test_puntos_interiores(punto):
    assert clasificar_punto(CAJA, *punto) == DENTRO


# 3. Puntos exteriores ----------------------------------------------------

@pytest.mark.parametrize("punto", [
    (0.0, 0.0, -0.1),     # delante de la cara de entrada (z < 0)
    (0.0, 0.0, 10.1),     # detrás de la cara posterior
    (5.1, 0.0, 5.0),      # a la derecha (x > 5)
    (0.0, -5.1, 5.0),     # abajo (y < -5)
    (6.0, 6.0, 12.0),     # fuera en los tres ejes
    (0.0, 0.0, -5.0),     # |z| <= 5, pero z negativo: la caja NO está centrada en z
])
def test_puntos_exteriores(punto):
    assert clasificar_punto(CAJA, *punto) == FUERA


# 4. Puntos en la frontera ------------------------------------------------

@pytest.mark.parametrize("punto", [
    (0.0, 0.0, 0.0),      # centro de la cara de entrada
    (0.0, 0.0, 10.0),     # centro de la cara posterior
    (5.0, 0.0, 5.0),      # cara x = +5
    (-5.0, 0.0, 5.0),     # cara x = -5
    (0.0, 5.0, 5.0),      # cara y = +5
    (5.0, 5.0, 5.0),      # arista (dos caras a la vez)
    (5.0, -5.0, 10.0),    # vértice (tres caras a la vez)
])
def test_puntos_en_frontera(punto):
    assert clasificar_punto(CAJA, *punto) == FRONTERA


def test_redondeo_de_punto_flotante_en_frontera():
    # 0.1 + 0.2 = 0.30000000000000004 en punto flotante. En una caja de lado
    # 0.6 cm, x_max = 0.3; sin tolerancia este punto se clasificaría "fuera".
    caja = Caja(lado_x_cm=0.6, lado_y_cm=1.0, lado_z_cm=1.0)
    assert clasificar_punto(caja, 0.1 + 0.2, 0.0, 0.5) == FRONTERA


# 5. esta_dentro (respuesta sí/no) ---------------------------------------

def test_esta_dentro_caja_cerrada_y_abierta():
    assert esta_dentro(CAJA, 0, 0, 5) is True
    assert esta_dentro(CAJA, 0, 0, 0) is True                           # frontera, caja cerrada
    assert esta_dentro(CAJA, 0, 0, 0, incluir_frontera=False) is False  # frontera, interior estricto
    assert esta_dentro(CAJA, 0, 0, -1) is False


def test_coordenadas_no_finitas_se_rechazan():
    with pytest.raises(ValueError):
        clasificar_punto(CAJA, float("nan"), 0, 5)


# 6. Versión vectorizada coincide con la versión punto a punto -----------

def test_clasificar_puntos_coincide_con_clasificar_punto():
    rng = np.random.default_rng(12345)
    # Puntos aleatorios en una región mayor que la caja, más algunos de frontera.
    puntos = rng.uniform(low=[-8, -8, -3], high=[8, 8, 13], size=(1000, 3))
    puntos = np.vstack([puntos, [[0, 0, 0], [5, 5, 10], [-5, 0, 3]]])

    etiquetas = clasificar_puntos(CAJA, puntos)
    esperadas = [clasificar_punto(CAJA, *p) for p in puntos]
    assert list(etiquetas) == esperadas
    # La comprobación tiene sentido solo si aparecen las tres clases.
    assert set(esperadas) == {DENTRO, FRONTERA, FUERA}


def test_clasificar_puntos_forma_incorrecta():
    with pytest.raises(ValueError):
        clasificar_puntos(CAJA, [[1.0, 2.0]])
