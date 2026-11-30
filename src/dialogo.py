
from __future__ import annotations

import math
import os
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

from fotones import ENERGIA_MAX_KEV, ENERGIA_MIN_KEV
from materiales import cargar_material, materiales_disponibles
from simulacion import SimulacionCancelada

try:  # texto nítido en pantallas con escala de Windows (125 %, 150 %, ...)
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except (AttributeError, OSError):
    pass

FOTONES_MIN = 2
FOTONES_MAX = 10_000_000
ESPESOR_CM = 10.0  # phantom homogéneo de 10 cm
LADO_CM = 10.0


def miles(n: int) -> str:
    """10000 -> '10 000' (separador de miles en español)."""
    return f"{n:,}".replace(",", " ")


class DialogoSimulacion:
    def __init__(self, raiz: tk.Tk | tk.Toplevel, pedir_material: bool = True, pedir_fotones: bool = True,
                 material: str = "agua", fotones: int = 10_000):
        self.raiz = raiz
        self.resultado: tuple[str | None, int | None] | None = None  # None si se cancela
        self.materiales = materiales_disponibles()
        self.pedir_material, self.pedir_fotones = pedir_material, pedir_fotones

        raiz.title("Monte Carlo de fotones")
        raiz.resizable(False, False)
        marco = ttk.Frame(raiz, padding=15)
        marco.grid()
        fila = 0

        if pedir_material:
            ttk.Label(marco, text=f"Material del phantom (homogéneo, {ESPESOR_CM:g} cm):").grid(row=fila, column=0, sticky="w")
            etiquetas = [f"{m}  ({cargar_material(m).densidad:.2f} g/cm³)" for m in self.materiales]
            self.combo = ttk.Combobox(marco, values=etiquetas, state="readonly", width=32)
            self.combo.current(self.materiales.index(material))
            self.combo.grid(row=fila + 1, column=0, pady=(2, 10), sticky="w")
            fila += 2

        if pedir_fotones:
            ttk.Label(marco, text="Número de fotones:").grid(row=fila, column=0, sticky="w")
            self.fotones = tk.StringVar(master=raiz, value=str(fotones))
            entrada = ttk.Entry(marco, textvariable=self.fotones, width=15)
            entrada.grid(row=fila + 1, column=0, pady=(2, 2), sticky="w")
            ttk.Label(marco, foreground="gray",
                      text="100: depuración · 1 000: prueba rápida\n10 000: ~1 s · 100 000: ~10 s (agua, 60 keV)"
                      ).grid(row=fila + 2, column=0, pady=(0, 10), sticky="w")
            entrada.focus_set()
            fila += 3

        botones = ttk.Frame(marco)
        botones.grid(row=fila, column=0, sticky="e")
        ttk.Button(botones, text="Simular", command=self.aceptar).grid(row=0, column=0, padx=4)
        ttk.Button(botones, text="Cancelar", command=self.cancelar).grid(row=0, column=1)
        raiz.bind("<Return>", lambda _: self.aceptar())
        raiz.bind("<Escape>", lambda _: self.cancelar())
        raiz.protocol("WM_DELETE_WINDOW", self.cancelar)

    def aceptar(self) -> None:
        material = self.materiales[self.combo.current()] if self.pedir_material else None
        n = None
        if self.pedir_fotones:
            try:
                n = int(self.fotones.get().replace(" ", "").replace(".", "").replace(",", ""))
            except ValueError:
                n = -1
            if not FOTONES_MIN <= n <= FOTONES_MAX:
                messagebox.showerror("Valor no válido",
                                     f"Escribe un número entero entre {FOTONES_MIN} y {miles(FOTONES_MAX)}.", parent=self.raiz)
                return
        self.resultado = (material, n)
        self.raiz.destroy()

    def cancelar(self) -> None:
        self.raiz.destroy()


@dataclass(frozen=True)
class Eleccion:
    energia_kev: float
    n_fotones: int
    capas: list[tuple[str, float]]
    lado_x_cm: float
    lado_y_cm: float
    radio_haz_cm: float = 1.0


def leer_numero(texto) -> float | None:
    try:
        valor = float(str(texto).strip().replace(",", "."))
    except ValueError:
        return None
    return valor if math.isfinite(valor) else None


def leer_entero(texto) -> int | None:
    try:
        return int(str(texto).replace(" ", "").replace(".", "").replace(",", ""))
    except ValueError:
        return None


def validar_configuracion(energia, fotones, capas, lado_x, lado_y, radio_haz=1.0,
                          fotones_max: int = FOTONES_MAX):
    """Devuelve (Eleccion, []) si todo es válido o (None, lista de errores)."""
    errores = []
    e = leer_numero(energia)
    if e is None or not ENERGIA_MIN_KEV <= e <= ENERGIA_MAX_KEV:
        errores.append(f"La energía debe estar entre {ENERGIA_MIN_KEV:g} y {ENERGIA_MAX_KEV:g} keV.")
    n = leer_entero(fotones)
    if n is None or not FOTONES_MIN <= n <= fotones_max:
        errores.append(f"El número de fotones debe ser un entero entre {FOTONES_MIN} y {miles(fotones_max)}.")
    if not capas:
        errores.append("Agrega al menos una capa.")
    leidas = [(m, leer_numero(t)) for m, t in capas]
    for i, (_, espesor) in enumerate(leidas, 1):
        if espesor is None or espesor <= 0:
            errores.append(f"El espesor de la capa {i} debe ser mayor que 0 cm.")
    lx, ly = leer_numero(lado_x), leer_numero(lado_y)
    for eje, lado in (("x", lx), ("y", ly)):
        if lado is None or lado <= 0:
            errores.append(f"El tamaño en {eje} debe ser mayor que 0 cm.")
    r = leer_numero(radio_haz)
    if r is None or r <= 0:
        errores.append("El radio del haz debe ser mayor que 0 cm.")
    elif lx and ly and lx > 0 and ly > 0 and r > min(lx, ly) / 2:
        errores.append(f"El haz (diámetro {2 * r:g} cm) es más ancho que el bloque "
                       f"(lado menor {min(lx, ly):g} cm).")
    return (None, errores) if errores else (Eleccion(e, n, leidas, lx, ly, r), [])


class DialogoConfiguracion:
    """Pide lo que no llegó por la terminal: un parámetro ya dado no se muestra."""

    def __init__(self, raiz: tk.Tk | tk.Toplevel, energia: float | None = None, fotones: int | None = None,
                 capas: list[tuple[str, float]] | None = None, lado: tuple[float, float] | None = None,
                 radio_haz: float | None = None):
        self.raiz, self.capas_fijas = raiz, capas
        self.fotones_max = max(fotones or 0, FOTONES_MAX)
        self.resultado: Eleccion | None = None
        self.materiales = materiales_disponibles()
        self.etiquetas = [f"{m}  ({cargar_material(m).densidad:.2f} g/cm³)" for m in self.materiales]
        self.lista_capas: list[tuple[str, float]] = []
        lx, ly = lado or (LADO_CM, LADO_CM)
        self.energia = tk.StringVar(master=raiz, value="" if energia is None else str(energia))
        self.fotones = tk.StringVar(master=raiz, value=str(fotones or 10_000))
        self.lado_x = tk.StringVar(master=raiz, value=f"{lx:g}" if lado is None else str(lx))
        self.lado_y = tk.StringVar(master=raiz, value=f"{ly:g}" if lado is None else str(ly))
        self.radio = tk.StringVar(master=raiz, value=f"{1.0 if radio_haz is None else radio_haz:g}")
        self.texto_radio = tk.StringVar(master=raiz)
        self.radio.trace_add("write", self._actualizar_diametro)
        self._actualizar_diametro()

        raiz.title("Monte Carlo de fotones")
        raiz.resizable(False, False)
        marco = ttk.Frame(raiz, padding=15)
        marco.grid()
        marco.columnconfigure(0, weight=1)
        fila = 0
        if energia is None or fotones is None or radio_haz is None:
            haz = ttk.LabelFrame(marco, text="Haz de fotones", padding=8)
            haz.grid(row=fila, column=0, sticky="ew", pady=(0, 8))
            fila += 1
            if energia is None:
                self.entrada_energia = self._campo(haz, 0, "Energía:", self.energia, "keV (1–300)")
                self.entrada_energia.focus_set()
            if fotones is None:
                self._campo(haz, 1, "Fotones:", self.fotones, "10 000: ~1 s · 100 000: ~10 s")
            if radio_haz is None:
                self._campo(haz, 2, "Radio:", self.radio, self.texto_radio)
        if capas is None:
            self._seccion_phantom(marco, fila)
            fila += 1
        if lado is None:
            caja = ttk.LabelFrame(marco, text="Tamaño lateral del bloque", padding=8)
            caja.grid(row=fila, column=0, sticky="ew", pady=(0, 8))
            fila += 1
            self._campo(caja, 0, "Lado x:", self.lado_x, "cm")
            self._campo(caja, 1, "Lado y:", self.lado_y, "cm")
            ttk.Label(caja, foreground="gray", text="Malla de 20 × 20 × 50 vóxeles"
                      ).grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))

        botones = ttk.Frame(marco)
        botones.grid(row=fila, column=0, sticky="e")
        ttk.Button(botones, text="Simular", command=self.aceptar).grid(row=0, column=0, padx=4)
        ttk.Button(botones, text="Cancelar", command=self.cancelar).grid(row=0, column=1)
        raiz.bind("<Return>", lambda _: self.aceptar())
        raiz.bind("<Escape>", lambda _: self.cancelar())
        raiz.protocol("WM_DELETE_WINDOW", self.cancelar)

    @staticmethod
    def _campo(padre, fila: int, texto: str, variable, unidad: str = "", ancho: int = 12) -> ttk.Entry:
        ttk.Label(padre, text=texto, width=10).grid(row=fila, column=0, sticky="w", pady=2)
        entrada = ttk.Entry(padre, textvariable=variable, width=ancho)
        entrada.grid(row=fila, column=1, sticky="w", pady=2)
        texto_unidad = {"textvariable": unidad} if isinstance(unidad, tk.StringVar) else {"text": unidad}
        ttk.Label(padre, foreground="gray", **texto_unidad).grid(row=fila, column=2, sticky="w", padx=(6, 0))
        return entrada

    def _actualizar_diametro(self, *_) -> None:
        r = leer_numero(self.radio.get())
        self.texto_radio.set(f"cm · diámetro {2 * r:g} cm" if r and r > 0 else "cm")

    def _combo(self, padre, ancho: int = 28) -> ttk.Combobox:
        combo = ttk.Combobox(padre, values=self.etiquetas, state="readonly", width=ancho)
        combo.current(self.materiales.index("agua"))
        return combo

    def _seccion_phantom(self, marco, fila: int) -> None:
        caja = ttk.LabelFrame(marco, text="Phantom", padding=8)
        caja.grid(row=fila, column=0, sticky="ew", pady=(0, 8))
        self.tipo = tk.StringVar(master=self.raiz, value="homogeneo")
        for col, (valor, texto) in enumerate((("homogeneo", "Homogéneo"), ("capas", "Varias capas"))):
            ttk.Radiobutton(caja, text=texto, value=valor, variable=self.tipo,
                            command=self._mostrar_tipo).grid(row=0, column=col, sticky="w", padx=(0, 12))

        self.marco_homogeneo = ttk.Frame(caja)
        self.marco_homogeneo.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Label(self.marco_homogeneo, text="Material:", width=10).grid(row=0, column=0, sticky="w")
        self.combo = self._combo(self.marco_homogeneo)
        self.combo.grid(row=0, column=1, columnspan=2, sticky="w", pady=2)
        self.espesor = tk.StringVar(master=self.raiz, value=f"{ESPESOR_CM:g}")
        self._campo(self.marco_homogeneo, 1, "Espesor:", self.espesor, "cm")

        self.marco_capas = ttk.Frame(caja)
        self.marco_capas.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.tabla = ttk.Treeview(self.marco_capas, columns=("n", "material", "espesor"), show="headings",
                                  height=5, selectmode="browse")
        for col, titulo, ancho in (("n", "#", 35), ("material", "Material", 180), ("espesor", "Espesor (cm)", 95)):
            self.tabla.heading(col, text=titulo)
            self.tabla.column(col, width=ancho, anchor="w" if col == "material" else "center")
        self.tabla.grid(row=0, column=0, columnspan=4, sticky="ew")
        self.combo_capa = self._combo(self.marco_capas, 22)
        self.combo_capa.grid(row=1, column=0, pady=(6, 0), sticky="w")
        self.espesor_capa = tk.StringVar(master=self.raiz)
        entrada = ttk.Entry(self.marco_capas, textvariable=self.espesor_capa, width=7)
        entrada.grid(row=1, column=1, padx=4, pady=(6, 0))
        entrada.bind("<Return>", lambda _: (self.agregar_capa(), "break")[1])
        ttk.Button(self.marco_capas, text="Agregar", width=8, command=self.agregar_capa).grid(row=1, column=2, pady=(6, 0))
        ttk.Button(self.marco_capas, text="Quitar", width=7, command=self.quitar_capa).grid(row=1, column=3, padx=(4, 0), pady=(6, 0))
        self.total_capas = tk.StringVar(master=self.raiz, value="Sin capas. La primera es la de entrada del haz (z = 0).")
        ttk.Label(self.marco_capas, textvariable=self.total_capas, foreground="gray").grid(
            row=2, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self._mostrar_tipo()

    def _mostrar_tipo(self) -> None:
        visible, oculto = self.marco_homogeneo, self.marco_capas
        if self.tipo.get() == "capas":
            visible, oculto = oculto, visible
        oculto.grid_remove()
        visible.grid()

    def _refrescar_tabla(self) -> None:
        self.tabla.delete(*self.tabla.get_children())
        for i, (m, e) in enumerate(self.lista_capas):
            self.tabla.insert("", "end", iid=str(i), values=(i + 1, m, f"{e:g}"))
        total = sum(e for _, e in self.lista_capas)
        self.total_capas.set(f"{len(self.lista_capas)} capa(s) · espesor total {total:g} cm" if self.lista_capas
                             else "Sin capas. La primera es la de entrada del haz (z = 0).")

    def agregar_capa(self) -> None:
        espesor = leer_numero(self.espesor_capa.get())
        if espesor is None or espesor <= 0:
            messagebox.showerror("Valor no válido", "El espesor de la capa debe ser mayor que 0 cm.", parent=self.raiz)
            return
        self.lista_capas.append((self.materiales[self.combo_capa.current()], espesor))
        self.espesor_capa.set("")
        self._refrescar_tabla()

    def quitar_capa(self) -> None:
        seleccion = self.tabla.selection()
        if seleccion:
            del self.lista_capas[int(seleccion[0])]
            self._refrescar_tabla()

    def aceptar(self) -> None:
        if self.capas_fijas is not None:
            capas = self.capas_fijas
        elif self.tipo.get() == "homogeneo":
            capas = [(self.materiales[self.combo.current()], self.espesor.get())]
        else:
            capas = self.lista_capas
        eleccion, errores = validar_configuracion(self.energia.get(), self.fotones.get(), capas,
                                                  self.lado_x.get(), self.lado_y.get(), self.radio.get(),
                                                  self.fotones_max)
        if errores:
            messagebox.showerror("Revisa los datos", "\n".join(f"• {e}" for e in errores), parent=self.raiz)
            return
        self.resultado = eleccion
        self.raiz.destroy()

    def cancelar(self) -> None:
        self.raiz.destroy()


def pedir_configuracion(energia: float | None = None, fotones: int | None = None,
                        capas: list[tuple[str, float]] | None = None, lado: tuple[float, float] | None = None,
                        radio_haz: float | None = None) -> Eleccion | None:
    """Abre la ventana y espera. Devuelve la Eleccion o None si se cancela."""
    raiz = tk.Tk()
    raiz.attributes("-topmost", True)
    dialogo = DialogoConfiguracion(raiz, energia, fotones, capas, lado, radio_haz)
    raiz.mainloop()
    return dialogo.resultado


class VentanaProgreso:
    """Barra de avance mientras se simula y mensaje final de éxito o de error."""

    def __init__(self, titulo: str, raiz: tk.Tk | tk.Toplevel | None = None):
        self.raiz = raiz or tk.Tk()
        self.cancelado = False
        self.raiz.title("Monte Carlo de fotones")
        self.raiz.resizable(False, False)
        self.raiz.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.marco = ttk.Frame(self.raiz, padding=15)
        self.marco.grid()
        ttk.Label(self.marco, text=titulo, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        self.barra = ttk.Progressbar(self.marco, length=360, maximum=100)
        self.barra.grid(row=1, column=0, pady=8)
        self.texto = tk.StringVar(master=self.raiz, value="Preparando ...")
        ttk.Label(self.marco, textvariable=self.texto).grid(row=2, column=0, sticky="w")
        self._refrescar()

    def _comprobar_cancelacion(self) -> None:
        if self.cancelado:
            raise SimulacionCancelada()

    def _refrescar(self) -> None:
        self.raiz.update()  # aquí se procesan los clics; si se pulsó la X, la ventana ya no existe
        self._comprobar_cancelacion()

    def _cerrar(self) -> None:
        self.cancelado = True
        self.raiz.destroy()

    def actualizar(self, hechos: int, total: int, segundos: float) -> None:
        self._comprobar_cancelacion()
        self.barra["value"] = 100 * hechos / total
        restante = segundos * (total - hechos) / hechos if hechos else 0
        self.texto.set(f"{miles(hechos)} de {miles(total)} fotones  ·  {segundos:.1f} s  ·  faltan ~{restante:.0f} s")
        self._refrescar()

    def estado(self, mensaje: str) -> None:
        self._comprobar_cancelacion()
        self.texto.set(mensaje)
        self._refrescar()

    def _final(self, titulo: str, color: str, detalle: str) -> ttk.Frame:
        self.barra.grid_remove()
        self.texto.set("")
        tk.Label(self.marco, text=titulo, fg=color, font=("Segoe UI", 12, "bold")).grid(row=3, column=0, pady=(0, 6))
        ttk.Label(self.marco, text=detalle, justify="left").grid(row=4, column=0, sticky="w")
        botones = ttk.Frame(self.marco)
        botones.grid(row=5, column=0, pady=(10, 0), sticky="e")
        return botones

    def exito(self, detalle: str, carpeta_figuras=None, esperar: bool = True) -> None:
        botones = self._final("✔ Simulación completada con éxito", "#1e7b34", detalle)
        if carpeta_figuras is not None and hasattr(os, "startfile"):
            ttk.Button(botones, text="Abrir figuras",
                       command=lambda: os.startfile(carpeta_figuras)).grid(row=0, column=0, padx=4)
        ttk.Button(botones, text="Cerrar", command=self.raiz.destroy).grid(row=0, column=1)
        if esperar:
            self.raiz.mainloop()

    def error(self, mensaje: str, esperar: bool = True) -> None:
        if self.cancelado:
            return
        botones = self._final("✘ La simulación falló", "#b00020", mensaje)
        ttk.Button(botones, text="Cerrar", command=self.raiz.destroy).grid(row=0, column=0)
        if esperar:
            self.raiz.mainloop()
