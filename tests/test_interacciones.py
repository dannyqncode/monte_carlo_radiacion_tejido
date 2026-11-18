import math

import numpy as np
import pytest
from scipy import stats

from interacciones import (COMPTON, ENERGIA_REPOSO_ELECTRON_KEV, FOTOELECTRICO, RAYLEIGH,
                           energia_compton, interactuar, klein_nishina_relativa,
                           muestrear_cos_compton, muestrear_cos_thomson, probabilidades,
                           rotar_direccion, seleccionar_proceso, validar_modelo_rayleigh)
from materiales import agua

MEC2 = ENERGIA_REPOSO_ELECTRON_KEV


def chi2_p(muestras, densidad, n_bins=40):
    """p-valor de chi^2 entre el histograma de cos(theta) y una densidad en [-1, 1]."""
    bordes = np.linspace(-1, 1, n_bins + 1)
    observados, _ = np.histogram(muestras, bordes)
    x = np.linspace(-1, 1, 20001)
    norma = np.trapezoid(densidad(x), x)
    esperados = np.array([np.trapezoid(densidad(np.linspace(a, b, 201)), np.linspace(a, b, 201))
                          for a, b in zip(bordes[:-1], bordes[1:])]) / norma * len(muestras)
    chi2 = np.sum((observados - esperados) ** 2 / esperados)
    return stats.chi2.sf(chi2, n_bins - 1)


# --- probabilidades y selección ----------------------------------------------

@pytest.mark.parametrize("energia", [1, 20, 60, 300])
def test_probabilidades_suman_uno(energia):
    mu = agua().coeficientes_lineales(energia)
    for incluir in (True, False):
        p = probabilidades(*mu, incluir_rayleigh=incluir)
        assert sum(p.values()) == pytest.approx(1)
    assert probabilidades(*mu, incluir_rayleigh=False)[RAYLEIGH] == 0


def test_probabilidades_agua_100kev():
    # XCOM agua 100 keV: coh 5.349e-3, inc 1.626e-1, foto 2.763e-3 cm2/g
    p = probabilidades(*agua().coeficientes_lineales(100))
    total = 5.349e-3 + 1.626e-1 + 2.763e-3
    assert p[COMPTON] == pytest.approx(1.626e-1 / total, rel=2e-3)
    assert p[FOTOELECTRICO] == pytest.approx(2.763e-3 / total, rel=2e-3)


def test_seleccion_reproduce_las_probabilidades():
    probs = {FOTOELECTRICO: 0.2, COMPTON: 0.7, RAYLEIGH: 0.1}
    rng = np.random.default_rng(3)
    n = 200_000
    elegidos = [seleccionar_proceso(probs, x) for x in rng.random(n)]
    for proceso, p in probs.items():
        f = elegidos.count(proceso) / n
        assert abs(f - p) < 5 * math.sqrt(p * (1 - p) / n)


def test_seleccion_extremos():
    probs = {FOTOELECTRICO: 0.5, COMPTON: 0.5, RAYLEIGH: 0.0}
    assert seleccionar_proceso(probs, 0.0) == FOTOELECTRICO
    assert seleccionar_proceso(probs, 0.999999999999) == COMPTON
    assert seleccionar_proceso(probs, 1.0) == COMPTON  # nunca un proceso con P = 0


# --- Compton -----------------------------------------------------------------

def test_energia_compton_casos_limite():
    assert energia_compton(100, 1) == 100                                  # theta = 0
    assert energia_compton(MEC2, -1) == pytest.approx(MEC2 / 3)            # retrodispersión, E = m_e c^2
    assert energia_compton(100, 0) == pytest.approx(100 / (1 + 100 / MEC2))  # 90 grados


def test_klein_nishina_limites():
    assert klein_nishina_relativa(100, 1) == pytest.approx(2)
    # E << m_e c^2: Klein-Nishina tiende a Thomson, 1 + cos^2
    for mu in (-1, -0.3, 0, 0.5):
        assert klein_nishina_relativa(1e-6, mu) == pytest.approx(1 + mu * mu, rel=1e-6)
    mus = np.linspace(-1, 1, 1001)
    assert max(klein_nishina_relativa(300, m) for m in mus) <= 2  # cota del rechazo


@pytest.mark.parametrize("energia", [1, 20, 100, 300])
def test_muestreo_klein_nishina(energia):
    rng = np.random.default_rng(10)
    muestras = np.array([muestrear_cos_compton(energia, rng) for _ in range(100_000)])
    densidad = np.vectorize(lambda m: klein_nishina_relativa(energia, m))
    assert chi2_p(muestras, densidad) > 1e-3
    # cos(theta) medio frente a la integral numérica
    x = np.linspace(-1, 1, 20001)
    media = np.trapezoid(x * densidad(x), x) / np.trapezoid(densidad(x), x)
    assert muestras.mean() == pytest.approx(media, abs=5 * muestras.std() / math.sqrt(len(muestras)))


def test_muestreo_no_es_uniforme():
    # a 300 keV Klein-Nishina favorece ángulos hacia delante: <cos theta> > 0
    rng = np.random.default_rng(11)
    assert np.mean([muestrear_cos_compton(300, rng) for _ in range(20_000)]) > 0.2


def test_muestreo_thomson():
    rng = np.random.default_rng(12)
    m = np.array([muestrear_cos_thomson(rng) for _ in range(100_000)])
    assert chi2_p(m, lambda x: 1 + x * x) > 1e-3
    assert np.mean(m * m) == pytest.approx(0.4, abs=0.005)  # <cos^2> = 0.4 para 1 + cos^2


# --- rotación ----------------------------------------------------------------

def test_rotacion_conserva_norma_y_angulo():
    rng = np.random.default_rng(5)
    dirs = [rng.normal(size=3) for _ in range(500)] + [np.array([0, 0, 1.0]), np.array([0, 0, -1.0])]
    for u in dirs:
        u = tuple(u / np.linalg.norm(u))
        cos_t, phi = 2 * rng.random() - 1, 2 * math.pi * rng.random()
        n = rotar_direccion(u, cos_t, phi)
        assert np.linalg.norm(n) == pytest.approx(1, abs=1e-12)
        assert np.dot(u, n) == pytest.approx(cos_t, abs=1e-9)


def test_azimut_uniforme():
    # promediando phi, la nueva dirección media es cos(theta) * u
    u = tuple(np.array([1, 2, 2]) / 3)
    phis = np.linspace(0, 2 * math.pi, 3600, endpoint=False)
    media = np.mean([rotar_direccion(u, 0.3, p) for p in phis], axis=0)
    assert media == pytest.approx(0.3 * np.array(u), abs=1e-9)


# --- interactuar -------------------------------------------------------------

def test_fotoelectrico_absorbe_todo():
    r = interactuar(FOTOELECTRICO, 40, (0, 0, 1), np.random.default_rng(0))
    assert r.absorbido and r.energia_final_kev == 0 and r.energia_transferida_kev == 40
    assert r.direccion_final is None


@pytest.mark.parametrize("energia", [1, 30, 300])
def test_compton_conserva_energia(energia):
    rng = np.random.default_rng(7)
    u = (0.0, 0.0, 1.0)
    for _ in range(2000):
        r = interactuar(COMPTON, energia, u, rng)
        assert r.energia_final_kev + r.energia_transferida_kev == pytest.approx(energia, rel=1e-14)
        assert energia / (1 + 2 * energia / MEC2) <= r.energia_final_kev <= energia
        # el ángulo de la dirección final es coherente con la energía final
        cos_t = r.direccion_final[2]
        assert r.energia_final_kev == pytest.approx(energia_compton(energia, cos_t), rel=1e-9)


def test_rayleigh_no_cambia_energia():
    r = interactuar(RAYLEIGH, 25, (1.0, 0.0, 0.0), np.random.default_rng(1))
    assert r.energia_final_kev == 25 and r.energia_transferida_kev == 0
    assert np.linalg.norm(r.direccion_final) == pytest.approx(1)


def test_modelos_rayleigh():
    validar_modelo_rayleigh("thomson")
    validar_modelo_rayleigh("omitir")
    with pytest.raises(NotImplementedError):
        validar_modelo_rayleigh("factor_forma")
    with pytest.raises(ValueError):
        validar_modelo_rayleigh("isotropico")
