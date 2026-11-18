"""Geometría inicial: caja rectangular, longitudes en cm.

-Lx/2 <= x <= Lx/2,  -Ly/2 <= y <= Ly/2,  0 <= z <= Lz   (z = profundidad)
"""

import math
from dataclasses import dataclass

import numpy as np

TOL = 1e-9  # cm, margen para errores de redondeo

DENTRO = "dentro"
FRONTERA = "frontera"
FUERA = "fuera"


@dataclass(frozen=True)
class Caja:
    lx: float
    ly: float
    lz: float

    def __post_init__(self):
        for lado in (self.lx, self.ly, self.lz):
            if not np.isfinite(lado) or lado <= 0:
                raise ValueError(f"lado inválido: {lado}")

    @property
    def minimos(self):
        return np.array([-self.lx / 2, -self.ly / 2, 0.0])

    @property
    def maximos(self):
        return np.array([self.lx / 2, self.ly / 2, self.lz])

    def limites(self):
        return tuple(zip(self.minimos.tolist(), self.maximos.tolist()))


def distancia_borde(caja, puntos):
    """Distancia con signo a la cara más cercana (>0 dentro, 0 borde, <0 fuera)."""
    p = np.asarray(puntos, dtype=float)
    if p.shape[-1] != 3 or not np.all(np.isfinite(p)):
        raise ValueError("cada punto debe ser (x, y, z) con valores finitos")
    d = np.minimum(p - caja.minimos, caja.maximos - p)
    return d.min(axis=-1)


def clasificar_puntos(caja, puntos, tol=TOL):
    d = distancia_borde(caja, puntos)
    return np.where(d > tol, DENTRO, np.where(d < -tol, FUERA, FRONTERA))


def clasificar_punto(caja, x, y, z, tol=TOL):
    return str(clasificar_puntos(caja, [x, y, z], tol))


def esta_dentro(caja, x, y, z, incluir_frontera=True, tol=TOL):
    clase = clasificar_punto(caja, x, y, z, tol)
    return clase == DENTRO or (incluir_frontera and clase == FRONTERA)


def distancia_a_salida(caja, punto, direccion):
    """Distancia (cm) desde un punto interior hasta la pared, avanzando en la dirección u.

    Para cada eje con u_i != 0, la cara alcanzada está en t_i = (límite - p_i) / u_i;
    el fotón sale por la primera cara que encuentra: t = min(t_i).
    """
    t = math.inf
    for p, u, lo, hi in zip(punto, direccion, caja.minimos, caja.maximos):
        if u > 0:
            t = min(t, (hi - p) / u)
        elif u < 0:
            t = min(t, (lo - p) / u)
    return max(t, 0.0)
