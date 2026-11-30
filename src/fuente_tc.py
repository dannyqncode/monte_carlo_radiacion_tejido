"""Fuente de un tomógrafo: haz en abanico desde un foco que gira alrededor del eje z del paciente.

Ejes del paciente: x hacia su izquierda, y hacia adelante (anterior), z hacia arriba (superior).
Con ángulo 0 el foco está delante de la cara y el haz entra por la cara anterior.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class HazTC:
    energia_kev: float
    z_min_cm: float                      # rango del centro del corte, medido en el plano del gantry
    z_max_cm: float
    ancho_corte_cm: float = 1.0          # colimación en z, en el isocentro
    angulo_grados: float | None = None   # None: el tubo gira 360°; un número: haz fijo
    inclinacion_grados: float = 0.0      # inclinación del gantry; > 0 sube el lado anterior del corte
    ancho_abanico_cm: float = 24.0       # campo en el isocentro
    distancia_foco_cm: float = 54.0      # foco-isocentro
    isocentro_cm: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def __post_init__(self):
        if not 1 <= self.energia_kev <= 300:
            raise ValueError("la energía debe estar entre 1 y 300 keV")
        if self.z_max_cm < self.z_min_cm or self.ancho_corte_cm <= 0 or self.ancho_abanico_cm <= 0:
            raise ValueError("rango, ancho de corte o abanico inválidos")
        if self.distancia_foco_cm <= self.ancho_abanico_cm / 2:
            raise ValueError("el foco debe estar fuera del campo")
        if abs(self.inclinacion_grados) > 30:
            raise ValueError("la inclinación del gantry suele limitarse a ±30°")

    @property
    def longitud_barrido_cm(self) -> float:
        return self.z_max_cm - self.z_min_cm + self.ancho_corte_cm

    def emitir(self, rng):
        """(posición del foco, dirección) de un fotón."""
        th = (2 * math.pi * rng.random() if self.angulo_grados is None else math.radians(self.angulo_grados))
        zc = self.z_min_cm + (self.z_max_cm - self.z_min_cm) * rng.random()
        t = (rng.random() - 0.5) * self.ancho_abanico_cm
        dz = (rng.random() - 0.5) * self.ancho_corte_cm
        s, c = math.sin(th), math.cos(th)
        foco = (self.distancia_foco_cm * s, self.distancia_foco_cm * c, zc)
        destino = (t * c, -t * s, zc + dz)
        u = [b - a for a, b in zip(foco, destino)]
        n = math.sqrt(sum(v * v for v in u))
        u = [v / n for v in u]
        a = math.radians(self.inclinacion_grados)
        ca, sa = math.cos(a), math.sin(a)
        # giro alrededor de x: el lado anterior (y > 0) sube con a > 0, z' = y sen a + z cos a
        rot = lambda v: (v[0], v[1] * ca - v[2] * sa, v[1] * sa + v[2] * ca)  # noqa: E731
        return tuple(p + o for p, o in zip(rot(foco), self.isocentro_cm)), rot(u)
