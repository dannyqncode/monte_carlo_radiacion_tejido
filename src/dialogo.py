"""Ventanas (tkinter, incluido en Python): elegir material y fotones, y progreso de la simulación."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox, ttk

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


def pedir_configuracion(pedir_material: bool = True, pedir_fotones: bool = True):
    """Abre la ventana y espera. Devuelve (material, n_fotones) o None si se cancela."""
    raiz = tk.Tk()
    raiz.attributes("-topmost", True)
    dialogo = DialogoSimulacion(raiz, pedir_material, pedir_fotones)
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
