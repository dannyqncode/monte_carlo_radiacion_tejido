
from __future__ import annotations

import csv
import math
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

import numpy as np

CARPETA_DATOS = Path(__file__).resolve().parent.parent / "datos"

PARCIALES = ("coherente", "incoherente", "fotoelectrico")
TOTALES = {"total": PARCIALES, "total_sin_coherente": ("incoherente", "fotoelectrico")}


class Material:
    """Material homogéneo con coeficientes tabulados.

    Cada proceso se interpola en log-log. Los totales se calculan sumando los
    procesos interpolados: la suma no es una recta en log-log y al interpolarla
    directamente el error llega a ~1 % cerca de 20 keV en agua.

    En un borde de absorción la tabla repite la energía (debajo y encima del
    borde). Justo en la energía del borde se usa el valor de encima.
    """

    def __init__(self, nombre: str, densidad: float, composicion: dict[int, float],
                 energias_kev, coef_masicos: dict[str, np.ndarray]):
        energias_kev = np.asarray(energias_kev, dtype=float)
        if densidad <= 0:
            raise ValueError("la densidad debe ser positiva")
        if abs(sum(composicion.values()) - 1) > 1e-3:
            raise ValueError("las fracciones de masa deben sumar 1")
        if len(energias_kev) < 2 or np.any(np.diff(energias_kev) < 0):
            raise ValueError("las energías deben estar en orden no decreciente")
        for p in PARCIALES:
            if len(coef_masicos[p]) != len(energias_kev) or np.any(coef_masicos[p] <= 0):
                raise ValueError(f"coeficientes inválidos para {p}")

        self.nombre = nombre
        self.densidad = float(densidad)      # g/cm3
        self.composicion = dict(composicion)  # Z -> fracción de masa
        self.energias_kev = energias_kev
        self.coef_masicos = coef_masicos      # tal como vienen de XCOM
        self._log_e = np.log(energias_kev)
        self._log_coef = {p: np.log(coef_masicos[p]) for p in PARCIALES}
        # copias en listas para la consulta escalar rápida del transporte
        self._log_e_lista = self._log_e.tolist()
        self._log_coef_listas = [self._log_coef[p].tolist() for p in PARCIALES]

    @property
    def intervalo_kev(self) -> tuple[float, float]:
        return float(self.energias_kev[0]), float(self.energias_kev[-1])

    def _validar_energia(self, e) -> None:
        e_min, e_max = self.intervalo_kev
        if np.any(~np.isfinite(e)) or np.any((e < e_min) | (e > e_max)):
            raise ValueError(f"energía fuera del intervalo {e_min:g}-{e_max:g} keV")

    def coef_masico(self, energia_kev, proceso: str = "total"):
        """mu/rho en cm2/g para un proceso o un total."""
        if proceso in TOTALES:
            return sum(self.coef_masico(energia_kev, p) for p in TOTALES[proceso])
        if proceso not in PARCIALES:
            raise ValueError(f"proceso desconocido: {proceso}")
        e = np.asarray(energia_kev, dtype=float)
        self._validar_energia(e)
        x = np.log(e)
        i = np.clip(np.searchsorted(self._log_e, x, side="right"), 1, len(self._log_e) - 1)
        x0, x1 = self._log_e[i - 1], self._log_e[i]
        y0, y1 = self._log_coef[proceso][i - 1], self._log_coef[proceso][i]
        mu = np.exp(y0 + (x - x0) * (y1 - y0) / (x1 - x0))
        return float(mu) if mu.ndim == 0 else mu

    def coef_lineal(self, energia_kev, proceso: str = "total"):
        """mu = (mu/rho) * rho, en 1/cm."""
        return self.coef_masico(energia_kev, proceso) * self.densidad

    def coeficientes_lineales(self, energia_kev: float) -> tuple[float, float, float]:
        """(mu_coherente, mu_incoherente, mu_fotoelectrico) en 1/cm para una energía.

        Misma interpolación que coef_masico, escrita para un solo valor porque
        el transporte la llama en cada paso.
        """
        e_min, e_max = self.intervalo_kev
        if not e_min <= energia_kev <= e_max:
            raise ValueError(f"energía fuera del intervalo {e_min:g}-{e_max:g} keV")
        le = self._log_e_lista
        x = math.log(energia_kev)
        i = min(max(bisect_right(le, x), 1), len(le) - 1)
        t = (x - le[i - 1]) / (le[i] - le[i - 1])
        return tuple(self.densidad * math.exp(c[i - 1] + t * (c[i] - c[i - 1]))
                     for c in self._log_coef_listas)

    def __repr__(self) -> str:
        return f"Material({self.nombre}, {self.densidad:g} g/cm3)"


def leer_tabla_xcom(archivo_csv: Path) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Lee un CSV de XCOM y devuelve (energías en keV, coeficientes en cm2/g)."""
    lineas = [l for l in Path(archivo_csv).read_text().splitlines() if not l.startswith("#")]
    tabla = np.genfromtxt(lineas, delimiter=",", names=True)
    energias_kev = tabla["energia_MeV"] * 1000
    return energias_kev, {p: tabla[p] for p in (*PARCIALES, *TOTALES)}


def _leer_registro() -> dict[str, dict]:
    with open(CARPETA_DATOS / "materiales.csv", newline="") as f:
        filas = csv.DictReader(l for l in f if not l.startswith("#"))
        return {fila["nombre"]: fila for fila in filas}


def materiales_disponibles(todos: bool = False) -> list[str]:
    """Materiales del menú de capas; con todos=True, también los que solo usan los casos de partes/."""
    return [n for n, fila in _leer_registro().items() if todos or fila.get("menu", "si") == "si"]


@lru_cache(maxsize=None)
def cargar_material(nombre: str) -> Material:
    registro = _leer_registro()
    if nombre not in registro:
        raise ValueError(f"material desconocido: {nombre}. Disponibles: {', '.join(registro)}")
    fila = registro[nombre]
    composicion = {int(z): float(w) for z, w in (par.split(":") for par in fila["composicion"].split(";"))}
    energias, coefs = leer_tabla_xcom(CARPETA_DATOS / fila["archivo_xcom"])
    return Material(nombre, float(fila["densidad_g_cm3"]), composicion, energias, coefs)


def agua() -> Material:
    return cargar_material("agua")
