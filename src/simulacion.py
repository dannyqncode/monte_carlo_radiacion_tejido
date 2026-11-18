"""Simulación Monte Carlo completa: fuente, transporte, tallies y balance de energía.

Fuente: haz circular de radio R, uniforme en el disco, en z = 0 con dirección +z.
Muestreo uniforme en el disco: rho = R sqrt(xi1), phi = 2 pi xi2.
Las dosis se expresan en Gy por fotón incidente.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from dosimetria import G_A_KG, KEV_A_J, MallaVoxeles
from estadistica import TallyHistorias
from fotones import RAZONES_TERMINACION, Foton
from interacciones import PROCESOS
from phantom import Phantom, phantom_multicapa
from transporte import OpcionesTransporte, transportar_foton

APROXIMACION = ("Deposición local: la energía transferida a electrones se deposita en el punto de "
                "interacción (sin transporte de electrones). La dosis calculada es aproximada.")


@dataclass
class ConfiguracionSimulacion:
    energia_kev: float = 60.0
    n_fotones: int = 10_000
    semilla: int = 12345
    capas: list[tuple[str, float]] = field(default_factory=lambda: [("agua", 10.0)])
    lado_x_cm: float = 10.0
    lado_y_cm: float = 10.0
    voxeles: tuple[int, int, int] = (20, 20, 50)
    radio_haz_cm: float = 1.0
    corte_kev: float = 1.0
    max_interacciones: int = 1000
    modelo_rayleigh: str = "thomson"
    n_trayectorias: int = 30          # historias cuya trayectoria se guarda

    def validar(self, phantom: Phantom) -> None:
        if self.n_fotones < 2:
            raise ValueError("se necesitan al menos 2 fotones para estimar incertidumbres")
        (x0, x1), (y0, y1), _ = phantom.caja.limites()
        if not 0 < self.radio_haz_cm <= min(x1, y1, -x0, -y0):
            raise ValueError("el haz debe caber en la cara de entrada")


class SimulacionCancelada(Exception):
    """El usuario interrumpió la simulación (por ejemplo, cerrando la ventana de progreso)."""


def muestrear_haz(rng, radio_cm: float) -> tuple[float, float]:
    rho = radio_cm * math.sqrt(rng.random())
    phi = 2 * math.pi * rng.random()
    return rho * math.cos(phi), rho * math.sin(phi)


@dataclass
class ResultadoSimulacion:
    config: ConfiguracionSimulacion
    phantom: Phantom
    malla: MallaVoxeles
    tally_voxel: TallyHistorias
    tally_z: TallyHistorias
    tally_xy: TallyHistorias
    tally_total: TallyHistorias
    balance_kev: dict
    eventos: dict
    terminaciones: dict
    fotones_dispersados: int
    escapes: dict
    z_primera_interaccion: np.ndarray
    trayectorias: list
    tiempo_s: float

    # --- dosis (Gy por fotón incidente) ---------------------------------------
    def dosis_3d(self) -> tuple[np.ndarray, np.ndarray]:
        """(D, sigma) por vóxel, forma (nx, ny, nz)."""
        masas = self.malla.masas_kg().ravel()
        d = self.tally_voxel.media() * KEV_A_J / masas
        s = self.tally_voxel.error_estandar() * KEV_A_J / masas
        return d.reshape(self.malla.forma), s.reshape(self.malla.forma)

    def perfil_z(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(z_centro, D, sigma) de cada rebanada completa (toda la sección x-y)."""
        area = self.phantom.caja.lx * self.phantom.caja.ly
        masas = self.phantom.masa_rebanadas_g_cm2(self.malla.bordes_z) * area * G_A_KG
        return (self.malla.centros[2], self.tally_z.media() * KEV_A_J / masas,
                self.tally_z.error_estandar() * KEV_A_J / masas)

    def mapa_xy(self) -> tuple[np.ndarray, np.ndarray]:
        """(D, sigma) de cada columna (ix, iy) que atraviesa todo el phantom, forma (nx, ny)."""
        nx, ny, _ = self.malla.forma
        masas = self.malla.masas_kg().sum(axis=2).ravel()
        d = self.tally_xy.media() * KEV_A_J / masas
        s = self.tally_xy.error_estandar() * KEV_A_J / masas
        return d.reshape(nx, ny), s.reshape(nx, ny)

    def resumen(self) -> dict:
        n = self.config.n_fotones
        total = self.tally_total
        e_media, e_err = float(total.media()[0]), float(total.error_estandar()[0])
        b = self.balance_kev
        masa_total = float(self.malla.masas_kg().sum())
        return {
            "configuracion": asdict(self.config),
            "phantom": self.phantom.describir(),
            "aproximacion": APROXIMACION,
            "n_fotones": n,
            "eventos": self.eventos,
            "terminaciones": self.terminaciones,
            "fotones_con_dispersion": self.fotones_dispersados,
            "escapes": self.escapes,
            "balance_kev": b,
            "balance_error_relativo": abs(b["incidente"] - b["depositada"] - b["escapada"] - b["no_contabilizada"]) / b["incidente"],
            "energia_depositada_media_por_foton_kev": e_media,
            "error_estandar_kev": e_err,
            "incertidumbre_relativa": e_err / e_media if e_media > 0 else None,
            "dosis_media_phantom_gy_por_foton": e_media * KEV_A_J / masa_total,
            "tiempo_s": self.tiempo_s,
        }

    def guardar(self, carpeta: Path) -> None:
        carpeta = Path(carpeta)
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "resumen.json").write_text(json.dumps(self.resumen(), indent=2, ensure_ascii=False), encoding="utf-8")
        z, d, s = self.perfil_z()
        np.savetxt(carpeta / "perfil_z.csv", np.column_stack([z, d, s]), delimiter=",",
                   header="z_cm,dosis_gy_por_foton,error_estandar_gy", comments="")
        d3, s3 = self.dosis_3d()
        dxy, sxy = self.mapa_xy()
        np.savez_compressed(carpeta / "dosis.npz", dosis_3d=d3, error_3d=s3, mapa_xy=dxy, error_xy=sxy,
                            bordes_x=self.malla.bordes_x, bordes_y=self.malla.bordes_y, bordes_z=self.malla.bordes_z)


def simular(config: ConfiguracionSimulacion, progreso=None) -> ResultadoSimulacion:
    """progreso(hechos, total), opcional: se llama ~200 veces durante la simulación (barra de avance)."""
    phantom = phantom_multicapa(config.capas, config.lado_x_cm, config.lado_y_cm)
    config.validar(phantom)
    opciones = OpcionesTransporte(config.corte_kev, config.max_interacciones, config.modelo_rayleigh)
    malla = MallaVoxeles(phantom, *config.voxeles)
    nx, ny, nz = malla.forma
    t_voxel, t_z, t_xy, t_total = (TallyHistorias(nx * ny * nz), TallyHistorias(nz),
                                   TallyHistorias(nx * ny), TallyHistorias(1))

    def depositar(r, energia):
        ix, iy, iz = malla.indice(*r)
        t_voxel.sumar((ix * ny + iy) * nz + iz, energia)
        t_z.sumar(iz, energia)
        t_xy.sumar(ix * ny + iy, energia)
        t_total.sumar(0, energia)

    rng = np.random.default_rng(config.semilla)
    balance = dict.fromkeys(("incidente", "depositada", "transferida_fotoelectrico", "transferida_compton",
                             "depositada_corte", "escapada", "no_contabilizada"), 0.0)
    eventos = dict.fromkeys(PROCESOS, 0)
    terminaciones = dict.fromkeys(RAZONES_TERMINACION, 0)
    escapes = {"transmitidos_z_max": 0, "retrodispersados_z0": 0, "laterales": 0, "primarios_sin_colision": 0}
    z_primera = np.empty(config.n_fotones)
    dispersados = 0
    trayectorias = []
    z_max = phantom.caja.lz

    paso = max(1, config.n_fotones // 200)
    inicio = time.perf_counter()
    for i in range(config.n_fotones):
        if progreso is not None and i % paso == 0:
            progreso(i, config.n_fotones)
        x, y = muestrear_haz(rng, config.radio_haz_cm)
        foton = Foton(config.energia_kev, (x, y, 0.0), (0.0, 0.0, 1.0),
                      registrar_trayectoria=i < config.n_trayectorias)
        h = transportar_foton(foton, phantom, rng, opciones, depositar)
        for t in (t_voxel, t_z, t_xy, t_total):
            t.cerrar_historia()

        balance["incidente"] += h.energia_inicial
        for clave in ("depositada", "transferida_fotoelectrico", "transferida_compton", "depositada_corte",
                      "escapada", "no_contabilizada"):
            balance[clave] += getattr(h, clave)
        for p, k in h.eventos.items():
            eventos[p] += k
        terminaciones[h.razon] += 1
        dispersados += (h.eventos["compton"] + h.eventos["rayleigh"]) > 0
        if h.z_salida is not None:
            if h.z_salida >= z_max - 1e-9:
                escapes["transmitidos_z_max"] += 1
                escapes["primarios_sin_colision"] += sum(h.eventos.values()) == 0
            elif h.z_salida <= 1e-9:
                escapes["retrodispersados_z0"] += 1
            else:
                escapes["laterales"] += 1
        z_primera[i] = h.z_primera_interaccion
        if foton.trayectoria is not None:
            trayectorias.append(foton.trayectoria)

    if progreso is not None:
        progreso(config.n_fotones, config.n_fotones)
    return ResultadoSimulacion(config, phantom, malla, t_voxel, t_z, t_xy, t_total, balance, eventos,
                               terminaciones, dispersados, escapes, z_primera, trayectorias,
                               time.perf_counter() - inicio)
