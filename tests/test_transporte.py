import math

import numpy as np
import pytest

from fotones import ABSORBIDO, CORTE, ESCAPADO, LIMITE_EVENTOS, Foton
from materiales import cargar_material
from phantom import phantom_homogeneo, phantom_multicapa
from transporte import OpcionesTransporte, transportar_foton

AGUA = phantom_homogeneo()


class RNGFijo:
    """Generador que devuelve siempre el mismo número (para casos deterministas)."""
    def __init__(self, valor):
        self.valor = valor

    def random(self):
        return self.valor


def correr(phantom, energia, n, semilla=0, opciones=OpcionesTransporte(), x0=0.0):
    rng = np.random.default_rng(semilla)
    depositos = []
    historias = []
    for _ in range(n):
        f = Foton(energia, (x0, 0, 0), (0, 0, 1))
        historias.append(transportar_foton(f, phantom, rng, opciones, lambda r, e: depositos.append((r, e))))
    return historias, depositos


def test_escape_sin_interaccion():
    # xi ~ 1 -> tau = 27.6 -> s >> 10 cm: el fotón atraviesa la caja sin interactuar
    f = Foton(100, (0, 0, 0), (0, 0, 1))
    h = transportar_foton(f, AGUA, RNGFijo(1 - 1e-12), OpcionesTransporte(), lambda r, e: None)
    assert h.razon == ESCAPADO and h.escapada == 100 and h.depositada == 0
    assert h.z_salida == pytest.approx(10)
    assert f.posicion == pytest.approx([0, 0, 10])


def test_escape_lateral():
    f = Foton(100, (4, 0, 5), (1, 0, 0))
    h = transportar_foton(f, AGUA, RNGFijo(1 - 1e-12), OpcionesTransporte(), lambda r, e: None)
    assert h.razon == ESCAPADO and f.posicion == pytest.approx([5, 0, 5])


def test_retroceso_en_la_cara_de_entrada_escapa():
    f = Foton(100, (0, 0, 0), (0, 0, -1))
    h = transportar_foton(f, AGUA, RNGFijo(0.5), OpcionesTransporte(), lambda r, e: None)
    assert h.razon == ESCAPADO and h.z_salida == 0


@pytest.mark.parametrize("energia", [20, 60, 300])
def test_balance_energetico_por_historia(energia):
    historias, depositos = correr(AGUA, energia, 300, semilla=energia)
    for h in historias:
        assert h.depositada + h.escapada + h.no_contabilizada == pytest.approx(energia, rel=1e-12)
        assert h.depositada == pytest.approx(h.transferida_fotoelectrico + h.transferida_compton + h.depositada_corte)
    assert sum(e for _, e in depositos) == pytest.approx(sum(h.depositada for h in historias))


def test_depositos_dentro_del_phantom():
    _, depositos = correr(AGUA, 60, 300, semilla=4)
    for r, e in depositos:
        assert -5 <= r[0] <= 5 and -5 <= r[1] <= 5 and 0 <= r[2] <= 10 and e > 0


@pytest.mark.parametrize("energia", [30, 100])
def test_primarios_sin_colision_beer_lambert(energia):
    n = 4000
    historias, _ = correr(AGUA, energia, n, semilla=1)
    mu = cargar_material("agua").coef_lineal(energia)
    for z in (1, 3, 6):
        sobreviven = sum(h.z_primera_interaccion > z for h in historias) / n
        p = math.exp(-mu * z)
        assert abs(sobreviven - p) < 5 * math.sqrt(p * (1 - p) / n)


def test_interfaz_no_vuelve_a_muestrear_tau():
    # agua dividida en dos capas iguales: misma secuencia aleatoria -> mismas historias
    dividido = phantom_multicapa([("agua", 3.7), ("agua", 6.3)])
    h1, d1 = correr(AGUA, 60, 200, semilla=9)
    h2, d2 = correr(dividido, 60, 200, semilla=9)
    for a, b in zip(h1, h2):
        assert a.razon == b.razon
        assert a.z_primera_interaccion == pytest.approx(b.z_primera_interaccion, abs=1e-9)
    assert sum(e for _, e in d1) == pytest.approx(sum(e for _, e in d2))


def test_atenuacion_en_dos_materiales():
    # P(primera interacción más allá de z) = exp(-mu1 z1 - mu2 (z - z1)) para z > z1
    p = phantom_multicapa([("adiposo", 2), ("hueso_cortical", 8)])
    n, energia = 4000, 60
    historias, _ = correr(p, energia, n, semilla=2)
    mu1 = cargar_material("adiposo").coef_lineal(energia)
    mu2 = cargar_material("hueso_cortical").coef_lineal(energia)
    for z in (1, 2.5, 4):
        tau = mu1 * min(z, 2) + mu2 * max(z - 2, 0)
        esperado = math.exp(-tau)
        observado = sum(h.z_primera_interaccion > z for h in historias) / n
        assert abs(observado - esperado) < 5 * math.sqrt(esperado * (1 - esperado) / n)


def test_limite_de_eventos():
    historias, _ = correr(AGUA, 100, 200, semilla=3, opciones=OpcionesTransporte(max_interacciones=1))
    limitadas = [h for h in historias if h.razon == LIMITE_EVENTOS]
    assert limitadas
    for h in limitadas:
        assert sum(h.eventos.values()) == 1 and h.no_contabilizada > 0


def test_corte_de_energia():
    historias, _ = correr(AGUA, 300, 300, semilla=5, opciones=OpcionesTransporte(corte_kev=250))
    cortadas = [h for h in historias if h.razon == CORTE]
    assert cortadas
    for h in cortadas:
        assert 0 < h.depositada_corte < 250


def test_rayleigh_omitido_no_produce_eventos():
    historias, _ = correr(AGUA, 20, 300, semilla=6, opciones=OpcionesTransporte(modelo_rayleigh="omitir"))
    assert sum(h.eventos["rayleigh"] for h in historias) == 0
    assert any(h.razon == ABSORBIDO for h in historias)


def test_opciones_invalidas():
    with pytest.raises(ValueError):
        OpcionesTransporte(corte_kev=0.5)
    with pytest.raises(ValueError):
        OpcionesTransporte(max_interacciones=0)
    with pytest.raises(ValueError):
        OpcionesTransporte(modelo_rayleigh="isotropico")
