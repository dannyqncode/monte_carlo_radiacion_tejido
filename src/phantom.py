"""Phantom: caja dividida en capas perpendiculares al eje z (profundidad).

La capa i ocupa planos_z[i] <= z <= planos_z[i+1] en toda la sección x-y de la caja.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass

import numpy as np

from geometria import Caja
from materiales import Material, cargar_material


@dataclass(frozen=True)
class Capa:
    material: Material
    espesor_cm: float


class Phantom:
    def __init__(self, capas: list[Capa], lado_x_cm: float = 10.0, lado_y_cm: float = 10.0):
        if not capas:
            raise ValueError("el phantom necesita al menos una capa")
        for c in capas:
            if not (math.isfinite(c.espesor_cm) and c.espesor_cm > 0):
                raise ValueError(f"espesor inválido: {c.espesor_cm}")
        self.capas = list(capas)
        self.planos_z = np.concatenate([[0.0], np.cumsum([c.espesor_cm for c in capas])])
        self.caja = Caja(lado_x_cm, lado_y_cm, float(self.planos_z[-1]))
        self._planos = self.planos_z.tolist()

    @property
    def materiales(self) -> list[Material]:
        return [c.material for c in self.capas]

    def indice_capa(self, z: float, uz: float = 0.0) -> int:
        """Capa que contiene z. En un plano entre capas decide la dirección de avance."""
        if not self._planos[0] <= z <= self._planos[-1]:
            raise ValueError(f"z = {z} está fuera del phantom")
        i = bisect_right(self._planos, z) - 1          # z en [plano_i, plano_i+1)
        if z == self._planos[i] and uz < 0:
            i -= 1                                     # sobre el plano y avanzando hacia -z
        return min(max(i, 0), len(self.capas) - 1)

    def distancia_a_frontera_capa(self, z: float, uz: float, i: int) -> float:
        """Distancia (cm) a lo largo de u hasta el plano de la capa i hacia el que se avanza."""
        if uz > 0:
            return max((self._planos[i + 1] - z) / uz, 0.0)
        if uz < 0:
            return max((self._planos[i] - z) / uz, 0.0)
        return math.inf

    def masa_rebanadas_g_cm2(self, bordes_z) -> np.ndarray:
        """Masa por unidad de área (g/cm2) de cada rebanada [z_k, z_k+1].

        Si una rebanada cruza un plano entre capas, suma la contribución de cada capa.
        """
        bordes_z = np.asarray(bordes_z, dtype=float)
        masa = np.zeros(len(bordes_z) - 1)
        for capa, z0, z1 in zip(self.capas, self.planos_z[:-1], self.planos_z[1:]):
            solape = np.clip(np.minimum(bordes_z[1:], z1) - np.maximum(bordes_z[:-1], z0), 0, None)
            masa += capa.material.densidad * solape
        return masa

    def describir(self) -> str:
        return " | ".join(f"{c.material.nombre} {z0:g}-{z1:g} cm"
                          for c, z0, z1 in zip(self.capas, self.planos_z[:-1], self.planos_z[1:]))


def phantom_homogeneo(material: str = "agua", lado_x_cm: float = 10.0, lado_y_cm: float = 10.0,
                      lado_z_cm: float = 10.0) -> Phantom:
    return Phantom([Capa(cargar_material(material), lado_z_cm)], lado_x_cm, lado_y_cm)


def phantom_multicapa(capas: list[tuple[str, float]], lado_x_cm: float = 10.0, lado_y_cm: float = 10.0) -> Phantom:
    """capas: lista de (nombre del material, espesor en cm), desde z = 0 hacia +z."""
    return Phantom([Capa(cargar_material(m), e) for m, e in capas], lado_x_cm, lado_y_cm)


def leer_capas(texto: str) -> list[tuple[str, float]]:
    """'adiposo:1,musculo:4' -> [('adiposo', 1.0), ('musculo', 4.0)]."""
    capas = []
    for parte in texto.split(","):
        nombre, espesor = parte.split(":")
        capas.append((nombre.strip(), float(espesor)))
    return capas
