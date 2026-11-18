import json
import math

import numpy as np
import pytest

from dosimetria import KEV_A_J
from materiales import cargar_material
from simulacion import ConfiguracionSimulacion, muestrear_haz, simular


@pytest.fixture(scope="module")
def resultado():
    return simular(ConfiguracionSimulacion(energia_kev=60, n_fotones=2000, semilla=7, voxeles=(10, 10, 20)))


def test_haz_uniforme_en_el_disco():
    rng = np.random.default_rng(0)
    p = np.array([muestrear_haz(rng, 1.0) for _ in range(50_000)])
    r2 = (p ** 2).sum(axis=1)
    assert r2.max() <= 1
    # uniforme en área: P(r < 0.5) = 0.25 y <x> = <y> = 0
    assert np.mean(r2 < 0.25) == pytest.approx(0.25, abs=0.01)
    assert abs(p.mean(axis=0)).max() < 0.01


def test_balance_energetico(resultado):
    b = resultado.balance_kev
    assert b["incidente"] == pytest.approx(2000 * 60)
    assert b["depositada"] + b["escapada"] + b["no_contabilizada"] == pytest.approx(b["incidente"], rel=1e-12)
    assert b["depositada"] == pytest.approx(b["transferida_fotoelectrico"] + b["transferida_compton"] + b["depositada_corte"])
    assert resultado.resumen()["balance_error_relativo"] < 1e-12


def test_contadores_consistentes(resultado):
    assert sum(resultado.terminaciones.values()) == 2000
    assert sum(resultado.escapes[k] for k in ("transmitidos_z_max", "retrodispersados_z0", "laterales")) \
        == resultado.terminaciones["escapado"]
    assert resultado.eventos["fotoelectrico"] == resultado.terminaciones["absorbido"]


def test_tallies_coherentes(resultado):
    # la energía total es la misma sumada por vóxel, por rebanada z, por columna x-y y en el total
    total = resultado.tally_total.suma[0]
    for t in (resultado.tally_voxel, resultado.tally_z, resultado.tally_xy):
        assert t.suma.sum() == pytest.approx(total)
    assert total == pytest.approx(resultado.balance_kev["depositada"])


def test_dosis_y_unidades(resultado):
    d3, s3 = resultado.dosis_3d()
    masas = resultado.malla.masas_kg()
    energia_j = (d3 * masas).sum()
    assert energia_j == pytest.approx(resultado.tally_total.media()[0] * KEV_A_J)
    z, dz, sz = resultado.perfil_z()
    assert len(z) == 20 and np.all(dz >= 0) and np.all(sz >= 0)
    # perfil z: la suma de D * masa de las rebanadas vuelve a dar la energía
    masa_reb = resultado.phantom.masa_rebanadas_g_cm2(resultado.malla.bordes_z) * 100 * 1e-3
    assert (dz * masa_reb).sum() == pytest.approx(energia_j)


def test_primarios_sin_colision(resultado):
    mu = cargar_material("agua").coef_lineal(60)
    p = math.exp(-mu * 10)
    observado = resultado.escapes["primarios_sin_colision"] / 2000
    assert abs(observado - p) < 5 * math.sqrt(p * (1 - p) / 2000)


def test_reproducible_con_semilla():
    c = ConfiguracionSimulacion(energia_kev=40, n_fotones=200, semilla=3, voxeles=(5, 5, 5))
    a, b = simular(c), simular(c)
    assert np.array_equal(a.tally_voxel.suma, b.tally_voxel.suma)
    c2 = ConfiguracionSimulacion(energia_kev=40, n_fotones=200, semilla=4, voxeles=(5, 5, 5))
    assert not np.array_equal(a.tally_voxel.suma, simular(c2).tally_voxel.suma)


def test_trayectorias_limitadas(resultado):
    assert len(resultado.trayectorias) == 30
    assert all(t[0][4] == "inicio" for t in resultado.trayectorias)


def test_guardar(resultado, tmp_path):
    resultado.guardar(tmp_path)
    resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    assert resumen["n_fotones"] == 2000 and "Deposición local" in resumen["aproximacion"]
    assert np.loadtxt(tmp_path / "perfil_z.csv", delimiter=",", skiprows=1).shape == (20, 3)
    assert np.load(tmp_path / "dosis.npz")["dosis_3d"].shape == (10, 10, 20)


def test_configuracion_invalida():
    with pytest.raises(ValueError):
        simular(ConfiguracionSimulacion(radio_haz_cm=6))
    with pytest.raises(ValueError):
        simular(ConfiguracionSimulacion(n_fotones=1))


def test_aviso_de_progreso():
    llamadas = []
    simular(ConfiguracionSimulacion(n_fotones=1000, voxeles=(2, 2, 2), n_trayectorias=0),
            progreso=lambda hechos, total: llamadas.append((hechos, total)))
    assert llamadas[0] == (0, 1000) and llamadas[-1] == (1000, 1000)
    assert len(llamadas) > 100  # ~200 avisos
    assert all(a[0] <= b[0] for a, b in zip(llamadas, llamadas[1:]))


def test_progreso_puede_cancelar():
    from simulacion import SimulacionCancelada

    def cancelar(hechos, total):
        if hechos >= 100:
            raise SimulacionCancelada()
    with pytest.raises(SimulacionCancelada):
        simular(ConfiguracionSimulacion(n_fotones=1000, voxeles=(2, 2, 2), n_trayectorias=0), progreso=cancelar)
