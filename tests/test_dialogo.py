import tkinter as tk

import pytest

import dialogo
from dialogo import DialogoSimulacion


@pytest.fixture(scope="module")
def principal():
    try:
        r = tk.Tk()
    except tk.TclError:
        pytest.skip("no hay entorno gráfico")
    r.withdraw()
    yield r
    r.destroy()


@pytest.fixture
def raiz(principal):
    """Cada diálogo en su propia subventana; el diálogo la cierra al aceptar o cancelar."""
    ventana = tk.Toplevel(principal)
    yield ventana
    if ventana.winfo_exists():
        ventana.destroy()


def test_elegir_material_y_fotones(raiz):
    d = DialogoSimulacion(raiz)
    d.combo.current(d.materiales.index("hueso_cortical"))
    d.fotones.set("5000")
    d.aceptar()
    assert d.resultado == ("hueso_cortical", 5000)


def test_material_por_defecto_es_agua(raiz):
    d = DialogoSimulacion(raiz)
    d.aceptar()
    assert d.resultado == ("agua", 10_000)


def test_lista_con_todos_los_materiales(raiz):
    d = DialogoSimulacion(raiz)
    assert [v.split()[0] for v in d.combo.cget("values")] == ["agua", "adiposo", "musculo", "hueso_cortical"]


@pytest.mark.parametrize("texto", ["abc", "1", "0", "-5", "20000000", ""])
def test_fotones_invalidos_no_cierran(raiz, monkeypatch, texto):
    errores = []
    monkeypatch.setattr(dialogo.messagebox, "showerror", lambda *a, **k: errores.append(a))
    d = DialogoSimulacion(raiz)
    d.fotones.set(texto)
    d.aceptar()
    assert d.resultado is None and len(errores) == 1


def test_separador_de_miles(raiz):
    d = DialogoSimulacion(raiz)
    d.fotones.set("100 000")
    d.aceptar()
    assert d.resultado == ("agua", 100_000)


def test_solo_material(raiz):
    d = DialogoSimulacion(raiz, pedir_fotones=False)
    d.combo.current(d.materiales.index("musculo"))
    d.aceptar()
    assert d.resultado == ("musculo", None)


def test_cancelar(raiz):
    d = DialogoSimulacion(raiz)
    d.cancelar()
    assert d.resultado is None


# --- ventana de progreso -------------------------------------------------------

from dialogo import VentanaProgreso, miles  # noqa: E402
from simulacion import SimulacionCancelada  # noqa: E402


def test_miles():
    assert miles(1234567) == "1 234 567" and miles(42) == "42"


def test_progreso_avanza(raiz):
    v = VentanaProgreso("prueba", raiz)
    v.actualizar(250, 1000, 2.0)
    assert v.barra["value"] == 25
    assert v.texto.get().startswith("250 de 1 000 fotones")


def test_cerrar_ventana_cancela(raiz):
    v = VentanaProgreso("prueba", raiz)
    v._cerrar()  # equivale a pulsar la X de la ventana
    with pytest.raises(SimulacionCancelada):
        v.actualizar(1, 10, 0.1)


def test_mensajes_finales(raiz, principal):
    v = VentanaProgreso("prueba", raiz)
    v.exito("detalle", esperar=False)
    textos = [w.cget("text") for w in v.marco.winfo_children() if isinstance(w, tk.Label)]
    assert any("éxito" in t for t in textos)
    otra = VentanaProgreso("prueba", tk.Toplevel(principal))
    otra.error("algo salió mal", esperar=False)
    assert any("falló" in w.cget("text") for w in otra.marco.winfo_children() if isinstance(w, tk.Label))
    otra.raiz.destroy()


# --- ventana de configuración ---------------------------------------------------

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

from dialogo import DialogoConfiguracion, Eleccion, validar_configuracion  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import argumentos, carpeta_salida  # noqa: E402


@pytest.fixture
def errores(monkeypatch):
    lista = []
    monkeypatch.setattr(dialogo.messagebox, "showerror", lambda *a, **k: lista.append(a))
    return lista


def test_valida_y_convierte():
    e, err = validar_configuracion("62,5", "100 000", [("agua", "2,5")], "20", "15")
    assert not err and e == Eleccion(62.5, 100_000, [("agua", 2.5)], 20.0, 15.0)


@pytest.mark.parametrize("energia", ["", "abc", "0.99", "300.01", "-5", "nan", "inf"])
def test_energia_invalida(energia):
    e, err = validar_configuracion(energia, "1000", [("agua", 10)], 10, 10)
    assert e is None and len(err) == 1 and "energía" in err[0]


@pytest.mark.parametrize("energia", ["1", "300"])
def test_energia_en_los_limites(energia):
    assert validar_configuracion(energia, "1000", [("agua", 10)], 10, 10)[0] is not None


@pytest.mark.parametrize("espesor", ["0", "-1", "", "x", "inf"])
def test_espesor_invalido(espesor):
    e, err = validar_configuracion("60", "1000", [("agua", 1), ("musculo", espesor)], 10, 10)
    assert e is None and len(err) == 1 and "capa 2" in err[0]


@pytest.mark.parametrize("lx, ly", [("0", "10"), ("10", "-2"), ("", "10"), ("nan", "10")])
def test_lado_invalido(lx, ly):
    e, err = validar_configuracion("60", "1000", [("agua", 10)], lx, ly)
    assert e is None and len(err) == 1 and "tamaño" in err[0]


@pytest.mark.parametrize("lx, ly, valido", [("2", "2", True), ("1.9", "10", False), ("10", "1.9", False)])
def test_haz_contra_bloque(lx, ly, valido):
    e, err = validar_configuracion("60", "1000", [("agua", 10)], lx, ly, radio_haz=1.0)
    assert (e is not None) == valido and (valido or "haz" in err[0])


@pytest.mark.parametrize("radio", ["0", "-1", "", "x", "nan"])
def test_radio_invalido(radio):
    e, err = validar_configuracion("60", "1000", [("agua", 10)], 10, 10, radio_haz=radio)
    assert e is None and len(err) == 1 and "radio" in err[0]


def test_ventana_elige_radio(raiz):
    d = DialogoConfiguracion(raiz, energia=60.0, fotones=1000, capas=[("agua", 5.0)], lado=(16.5, 16.5))
    assert d.radio.get() == "1" and "diámetro 2 cm" in d.texto_radio.get()
    d.radio.set("2,5")
    assert "diámetro 5 cm" in d.texto_radio.get()
    d.aceptar()
    assert d.resultado.radio_haz_cm == 2.5


def test_ventana_rechaza_haz_mas_ancho_que_bloque(raiz, errores):
    d = DialogoConfiguracion(raiz, energia=60.0, fotones=1000, capas=[("agua", 5.0)], lado=(10.0, 10.0))
    d.radio.set("6")
    d.aceptar()
    assert d.resultado is None and "haz" in errores[0][1]


@pytest.mark.parametrize("radio, esperado", [(1.0, "materiales/agua/60keV_N100"), (2.0, "materiales/agua/R2cm_60keV_N100"),
                                             (0.5, "materiales/agua/R0.5cm_60keV_N100")])
def test_carpeta_incluye_radio_si_no_es_1(radio, esperado):
    assert carpeta_salida([("agua", 10.0)], 60.0, 100, None, 10, 10, radio) == esperado


def test_sin_capas():
    assert "capa" in validar_configuracion("60", "1000", [], 10, 10)[1][0]


def test_energia_sin_valor_por_defecto(raiz, errores):
    d = DialogoConfiguracion(raiz)
    assert d.energia.get() == ""
    d.aceptar()
    assert d.resultado is None and len(errores) == 1 and raiz.winfo_exists()


def test_ventana_homogenea(raiz):
    d = DialogoConfiguracion(raiz)
    d.energia.set("80")
    d.fotones.set("5000")
    d.combo.current(d.materiales.index("musculo"))
    d.espesor.set("4")
    d.lado_x.set("20")
    d.lado_y.set("15")
    d.aceptar()
    assert d.resultado == Eleccion(80.0, 5000, [("musculo", 4.0)], 20.0, 15.0)


def test_ventana_agregar_y_quitar_capas(raiz):
    d = DialogoConfiguracion(raiz)
    d.energia.set("60")
    d.tipo.set("capas")
    d._mostrar_tipo()
    for material, espesor in (("adiposo", "1"), ("hueso_cortical", "2"), ("musculo", "3")):
        d.combo_capa.current(d.materiales.index(material))
        d.espesor_capa.set(espesor)
        d.agregar_capa()
    assert len(d.tabla.get_children()) == 3 and "6 cm" in d.total_capas.get()
    d.tabla.selection_set("1")
    d.quitar_capa()
    d.aceptar()
    assert d.resultado.capas == [("adiposo", 1.0), ("musculo", 3.0)]


def test_capa_con_espesor_cero_no_se_agrega(raiz, errores):
    d = DialogoConfiguracion(raiz)
    d.espesor_capa.set("0")
    d.agregar_capa()
    assert d.lista_capas == [] and len(errores) == 1


def test_varias_capas_vacia_no_cierra(raiz, errores):
    d = DialogoConfiguracion(raiz)
    d.energia.set("60")
    d.tipo.set("capas")
    d.aceptar()
    assert d.resultado is None and len(errores) == 1


def test_ventana_respeta_valores_de_terminal(raiz):
    d = DialogoConfiguracion(raiz, energia=30.0, capas=[("agua", 5.0)], lado=(8.0, 6.0))
    d.fotones.set("2000")
    d.aceptar()
    assert d.resultado == Eleccion(30.0, 2000, [("agua", 5.0)], 8.0, 6.0)


def test_ventana_cancelar(raiz):
    d = DialogoConfiguracion(raiz)
    d.cancelar()
    assert d.resultado is None


@pytest.mark.parametrize("lx, ly, esperado", [
    (10, 10, "materiales/agua/60keV_N100"), (20, 20, "materiales/agua/lado20x20_60keV_N100"),
    (20, 15, "materiales/agua/lado20x15_60keV_N100")])
def test_carpeta_incluye_lado_si_no_es_10(lx, ly, esperado):
    assert carpeta_salida([("agua", 10.0)], 60.0, 100, None, lx, ly) == esperado


def test_carpeta_multicapa_con_lado():
    assert carpeta_salida([("agua", 1.0), ("musculo", 2.0)], 60.0, 100, None, 12.5, 12.5) == \
        "multicapa/lado12.5x12.5_agua1_musculo2_60keV_N100"


def test_carpeta_de_una_parte_del_cuerpo():
    from partes.muslo import CAPAS, LADO
    assert carpeta_salida(CAPAS, 60.0, 1_000_000, None, LADO, LADO) == "anatomia/muslo/60keV_N1000000"
    assert carpeta_salida(CAPAS, 60.0, 100, None, 10, 10).startswith("multicapa/")


@pytest.mark.parametrize("entrada, esperado", [(["--lado", "20"], (20.0, 20.0)), (["--lado", "20", "15"], (20.0, 15.0)), ([], None)])
def test_opcion_lado(entrada, esperado):
    assert argumentos(entrada).lado == esperado


@pytest.mark.parametrize("entrada", [["--lado", "1", "2", "3"], ["--lado", "0"], ["--lado", "nan"], ["--lado", "1"],
                                     ["--energia", "500"], ["--fotones", "1"], ["--radio-haz", "0"],
                                     ["--capas", "agua:0"], ["--capas", "agua"], ["--capas", "plomo:1"]])
def test_opciones_invalidas(entrada):
    with pytest.raises(SystemExit):
        argumentos(entrada)


def test_fotones_de_terminal_sobre_el_maximo(raiz):
    d = DialogoConfiguracion(raiz, energia=60.0, fotones=20_000_000)
    d.aceptar()
    assert d.resultado.n_fotones == 20_000_000
