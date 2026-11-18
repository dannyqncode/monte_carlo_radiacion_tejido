import numpy as np
import pytest

from materiales import CARPETA_DATOS, cargar_material, materiales_disponibles, agua

AGUA = agua()

# Valores de XCOM en energías que NO están en datos/agua_xcom.csv (consultado 2026-11-04).
# energía (keV): (coherente, incoherente, fotoeléctrico, total) en cm2/g
XCOM_FUERA_DE_MALLA = {
    1.1: (1.352, 1.564e-2, 3.165e3, 3.166e3),
    1.6: (1.247, 2.970e-2, 1.151e3, 1.152e3),
    2.3: (1.075, 5.090e-2, 4.139e2, 4.150e2),
    3.7: (7.629e-1, 8.785e-2, 1.034e2, 1.042e2),
    6.5: (4.061e-1, 1.313e-1, 1.883e1, 1.937e1),
    8.5: (2.863e-1, 1.472e-1, 8.216, 8.649),
    12.5: (1.709e-1, 1.639e-1, 2.446, 2.781),
    17.5: (1.074e-1, 1.742e-1, 8.359e-1, 1.118),
    22: (7.679e-2, 1.792e-1, 3.997e-1, 6.557e-1),
    33: (4.002e-2, 1.832e-1, 1.067e-1, 3.300e-1),
    47: (2.162e-2, 1.812e-1, 3.341e-2, 2.362e-1),
    77: (8.771e-3, 1.708e-1, 6.546e-3, 1.861e-1),
    123: (3.592e-3, 1.551e-1, 1.398e-3, 1.601e-1),
    177: (1.765e-3, 1.405e-1, 4.273e-4, 1.427e-1),
    255: (8.582e-4, 1.249e-1, 1.343e-4, 1.259e-1),
}

# Valores de la malla (XCOM): energía (keV) -> (total, total_sin_coherente) en cm2/g
XCOM_EN_MALLA = {
    1: (4.077e3, 4.076e3),
    2: (6.173e2, 6.162e2),
    5: (4.259e1, 4.203e1),
    10: (5.330, 5.099),
    15: (1.672, 1.539),
    20: (8.098e-1, 7.213e-1),
    100: (1.707e-1, 1.654e-1),
    300: (1.186e-1, 1.180e-1),
}


def test_datos_cargados():
    assert AGUA.densidad == 1.0  # NISTIR 5632, tabla 2
    assert AGUA.composicion == {1: 0.111898, 8: 0.888102}
    assert AGUA.intervalo_kev == (1.0, 300.0)
    assert AGUA.energias_kev[0] == pytest.approx(1)
    assert AGUA.energias_kev[-1] == pytest.approx(300)
    assert len(AGUA.energias_kev) == 62
    for coef in AGUA.coef_masicos.values():
        assert np.all(coef > 0)


@pytest.mark.parametrize("energia", XCOM_EN_MALLA)
def test_valores_en_la_malla(energia):
    total, sin_coherente = XCOM_EN_MALLA[energia]
    # los totales se calculan sumando procesos; difieren del publicado solo por redondeo
    assert AGUA.coef_masico(energia) == pytest.approx(total, rel=1e-3)
    assert AGUA.coef_masico(energia, "total_sin_coherente") == pytest.approx(sin_coherente, rel=1e-3)


def test_suma_de_procesos_igual_al_total():
    c = AGUA.coef_masicos
    # XCOM publica 4 cifras significativas
    assert c["coherente"] + c["incoherente"] + c["fotoelectrico"] == pytest.approx(c["total"], rel=1e-3)
    assert c["incoherente"] + c["fotoelectrico"] == pytest.approx(c["total_sin_coherente"], rel=1e-3)


@pytest.mark.parametrize("energia", [1.3, 7.2, 64])
def test_totales_calculados_son_suma_de_parciales(energia):
    coh, inc, foto = (AGUA.coef_masico(energia, p) for p in ("coherente", "incoherente", "fotoelectrico"))
    assert AGUA.coef_masico(energia) == pytest.approx(coh + inc + foto, rel=1e-12)
    assert AGUA.coef_masico(energia, "total_sin_coherente") == pytest.approx(inc + foto, rel=1e-12)


def test_total_decrece_con_la_energia():
    assert np.all(np.diff(AGUA.coef_masicos["total"]) < 0)


def test_interpolacion_log_log():
    # ln(mu) es lineal en ln(E): en el punto medio logarítmico entre dos nodos
    # el resultado es la media geométrica de los valores tabulados
    e1, e2 = AGUA.energias_kev[10:12]
    mu1, mu2 = AGUA.coef_masicos["fotoelectrico"][10:12]
    assert AGUA.coef_masico(np.sqrt(e1 * e2), "fotoelectrico") == pytest.approx(np.sqrt(mu1 * mu2), rel=1e-12)


@pytest.mark.parametrize("energia", XCOM_FUERA_DE_MALLA)
def test_interpolacion_contra_xcom(energia):
    esperados = XCOM_FUERA_DE_MALLA[energia]
    for proceso, valor in zip(("coherente", "incoherente", "fotoelectrico", "total"), esperados):
        assert AGUA.coef_masico(energia, proceso) == pytest.approx(valor, rel=5e-3)


@pytest.mark.parametrize("energia", [1, 10, 100])
def test_coef_lineal(energia):
    # mu [1/cm] = mu/rho [cm2/g] * rho [g/cm3]
    total = XCOM_EN_MALLA[energia][0]
    assert AGUA.coef_lineal(energia) == pytest.approx(total * 1.000, rel=1e-3)


def test_consulta_con_arreglo():
    energias = np.array([1, 10, 100, 300])
    mu = AGUA.coef_masico(energias)
    assert mu.shape == (4,)
    assert mu == pytest.approx([XCOM_EN_MALLA[e][0] for e in energias], rel=1e-3)


@pytest.mark.parametrize("energia", [0.999, 0.5, 300.001, 1000, [0.9, 50], [50, 400]])
def test_sin_extrapolacion(energia):
    for proceso in ("coherente", "total", "total_sin_coherente"):
        with pytest.raises(ValueError):
            AGUA.coef_masico(energia, proceso)
    with pytest.raises(ValueError):
        AGUA.coef_lineal(energia)


def test_proceso_desconocido():
    with pytest.raises(ValueError):
        AGUA.coef_masico(100, "pares")


# --- Tejidos ICRU-44 ---------------------------------------------------------

# densidad (g/cm3) de NISTIR 5632, tabla 2
TEJIDOS = {"adiposo": 0.950, "musculo": 1.050, "hueso_cortical": 1.920}


def leer_verificacion():
    lineas = [l for l in (CARPETA_DATOS / "xcom_verificacion.csv").read_text().splitlines()
              if not l.startswith("#")][1:]
    return [(m, float(e) * 1000, *map(float, v)) for m, e, *v in (l.split(",") for l in lineas)]


def test_materiales_disponibles():
    assert set(materiales_disponibles()) == {"agua", *TEJIDOS}
    with pytest.raises(ValueError):
        cargar_material("plomo")


@pytest.mark.parametrize("nombre", TEJIDOS)
def test_tejidos_cargados(nombre):
    m = cargar_material(nombre)
    assert m.densidad == TEJIDOS[nombre]
    assert sum(m.composicion.values()) == pytest.approx(1)
    assert m.intervalo_kev == (1.0, 300.0)
    c = m.coef_masicos
    assert c["coherente"] + c["incoherente"] + c["fotoelectrico"] == pytest.approx(c["total"], rel=1e-3)


@pytest.mark.parametrize("material, energia, coh, inc, foto, total", leer_verificacion())
def test_interpolacion_tejidos_contra_xcom(material, energia, coh, inc, foto, total):
    m = cargar_material(material)
    for proceso, valor in zip(("coherente", "incoherente", "fotoelectrico", "total"), (coh, inc, foto, total)):
        assert m.coef_masico(energia, proceso) == pytest.approx(valor, rel=5e-3)


def test_borde_k_del_calcio_en_hueso():
    # XCOM: fotoeléctrico 1.285e2 justo debajo y 3.320e2 cm2/g justo encima de 4.038 keV
    hueso = cargar_material("hueso_cortical")
    assert hueso.coef_masico(4.038 - 1e-6, "fotoelectrico") == pytest.approx(1.285e2, rel=1e-3)
    assert hueso.coef_masico(4.038, "fotoelectrico") == pytest.approx(3.320e2, rel=1e-3)
    assert hueso.coef_masico(4.038 + 1e-6, "fotoelectrico") == pytest.approx(3.320e2, rel=1e-3)


@pytest.mark.parametrize("nombre", ["agua", *TEJIDOS])
@pytest.mark.parametrize("energia", [1, 1.072, 2.5, 4.038, 17.3, 60, 300])
def test_consulta_rapida_coincide(nombre, energia):
    m = cargar_material(nombre)
    rapida = m.coeficientes_lineales(energia)
    general = [m.coef_lineal(energia, p) for p in ("coherente", "incoherente", "fotoelectrico")]
    assert rapida == pytest.approx(general, rel=1e-12)


@pytest.mark.parametrize("energia", [0.99, 300.5, float("nan")])
def test_consulta_rapida_fuera_de_intervalo(energia):
    with pytest.raises(ValueError):
        AGUA.coeficientes_lineales(energia)
