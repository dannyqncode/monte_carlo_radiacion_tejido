import math

import numpy as np
import pytest

from fotones import Foton
from materiales import cargar_material
from phantom import phantom_multicapa
from transporte import OpcionesTransporte, transportar_foton
from voxeles import PhantomVoxel
from woodcock import TallyVoxel, Transporte, distancia_entrada

CAPAS = [("adiposo", 1.0), ("musculo", 2.9), ("hueso_cortical", 0.75), ("adiposo", 1.4),
         ("hueso_cortical", 0.75), ("musculo", 3.2)]   # el muslo con el músculo posterior recortado
DZ = 0.05


def capas_en_voxeles(capas, lado=10.0):
    nombres = list(dict.fromkeys(m for m, _ in capas))
    indices, organos = [], []
    for i, (m, e) in enumerate(capas):
        n = round(e / DZ)
        indices += [nombres.index(m)] * n
        organos += [i + 1] * n
    forma = (1, 1, len(indices))
    return PhantomVoxel(nombres, np.reshape(indices, forma), (lado, lado, DZ), (-lado / 2, -lado / 2, 0),
                        np.reshape(organos, forma), [f"capa{i}" for i in range(len(capas))])


def test_distancia_entrada():
    lo, hi = (0, 0, 0), (1, 1, 1)
    assert distancia_entrada(lo, hi, (0.5, 0.5, -2), (0, 0, 1)) == pytest.approx(2)
    assert distancia_entrada(lo, hi, (0.5, 0.5, 0.5), (0, 0, 1)) == 0.0
    assert distancia_entrada(lo, hi, (0.5, 0.5, -2), (0, 0, -1)) is None
    assert distancia_entrada(lo, hi, (2, 0.5, -2), (0, 0, 1)) is None
    s = 1 / math.sqrt(2)
    assert distancia_entrada(lo, hi, (-1, 0.5, -1), (s, 0, s)) == pytest.approx(math.sqrt(2))


def test_fraccion_sin_interactuar():
    """P(atravesar sin interactuar) = exp(-sum mu_i L_i), también con colisiones ficticias."""
    ph = capas_en_voxeles([("agua", 2.0), ("hueso_cortical", 1.0), ("adiposo", 2.0)])
    tr, ta, rng = Transporte(ph), TallyVoxel(ph, mapa=False), np.random.default_rng(3)
    n, libres = 20000, 0
    for _ in range(n):
        antes = sum(ta.eventos.values())
        tr.foton(60.0, (0, 0, -1), (0, 0, 1), rng, ta)
        libres += sum(ta.eventos.values()) == antes
    mu = lambda m: sum(cargar_material(m).coeficientes_lineales(60.0))  # noqa: E731
    p = math.exp(-(2 * mu("agua") + mu("hueso_cortical") + 2 * mu("adiposo")))
    assert libres / n == pytest.approx(p, abs=4 * math.sqrt(p * (1 - p) / n))


def test_balance_de_energia():
    ph = capas_en_voxeles(CAPAS)
    tr, ta, rng = Transporte(ph), TallyVoxel(ph), np.random.default_rng(0)
    for _ in range(2000):
        tr.foton(80.0, (0, 0, 0), (0, 0, 1), rng, ta)
    assert ta.error_balance() < 1e-12
    assert ta.energia.sum() == pytest.approx(ta.depositada)
    assert ta.historias == 2000


def test_no_entra():
    ph = capas_en_voxeles(CAPAS)
    ta = TallyVoxel(ph)
    assert Transporte(ph).foton(60.0, (0, 0, -1), (0, 0, -1), np.random.default_rng(0), ta) == "no_entra"
    assert ta.escapada == 60.0 and ta.historias == 1


def test_coincide_con_el_motor_de_capas():
    """Misma geometría y haz: la energía depositada por capa debe coincidir dentro del error estadístico."""
    n, energia, radio = 30000, 60.0, 1.0
    ph = capas_en_voxeles(CAPAS)
    tr, ta, rng = Transporte(ph), TallyVoxel(ph, mapa=False), np.random.default_rng(11)
    for _ in range(n):
        rho, phi = radio * math.sqrt(rng.random()), 2 * math.pi * rng.random()
        tr.foton(energia, (rho * math.cos(phi), rho * math.sin(phi), 0.0), (0, 0, 1), rng, ta)
    media_w, error_w = ta.energia_organos()

    capas = phantom_multicapa(CAPAS)
    planos = capas.planos_z
    rng = np.random.default_rng(12)
    por_capa = np.zeros((n, len(CAPAS)))
    for h in range(n):
        rho, phi = radio * math.sqrt(rng.random()), 2 * math.pi * rng.random()

        def depositar(r, e, h=h):
            i = min(int(np.searchsorted(planos, r[2], side="right")) - 1, len(CAPAS) - 1)
            por_capa[h, i] += e

        transportar_foton(Foton(energia, (rho * math.cos(phi), rho * math.sin(phi), 0.0), (0, 0, 1)), capas, rng,
                          OpcionesTransporte(), depositar)
    media_c, error_c = por_capa.mean(axis=0), por_capa.std(axis=0, ddof=1) / math.sqrt(n)

    for i in range(len(CAPAS)):
        assert media_w[i + 1] == pytest.approx(media_c[i], abs=4.5 * math.hypot(error_w[i + 1], error_c[i]))


def test_grabar_el_recorrido_no_cambia_el_resultado():
    ph = capas_en_voxeles(CAPAS)
    tr, a, b = Transporte(ph), TallyVoxel(ph), TallyVoxel(ph)
    r1, r2 = np.random.default_rng(5), np.random.default_rng(5)
    for _ in range(500):
        recorrido = []
        fin = tr.foton(60.0, (0, 0, -1), (0, 0, 1), r1, a, recorrido)
        assert fin == tr.foton(60.0, (0, 0, -1), (0, 0, 1), r2, b)
        assert recorrido[0] == (0, 0, 0, 60.0, "inicio")
        p = np.array([q[:3] for q in recorrido])
        assert np.all(p >= ph.minimos - 1e-9) and np.all(p <= ph.maximos + 1e-9)
        if fin == "escapado":
            assert min(abs(p[-1] - ph.minimos).min(), abs(p[-1] - ph.maximos).min()) < 1e-9
    assert np.array_equal(a.energia, b.energia)
