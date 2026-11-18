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
