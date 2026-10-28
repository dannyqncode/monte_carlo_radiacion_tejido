"""
Geometría inicial del proyecto: una caja rectangular homogénea.

Sistema de coordenadas (todas las longitudes en centímetros, cm):

    - El eje z es la profundidad. La cara de entrada de la caja está en z = 0
      y la cara posterior en z = L_z.
    - Los ejes x e y son transversales y la caja está centrada en ellos:
          -L_x/2 <= x <= L_x/2
          -L_y/2 <= y <= L_y/2
           0     <= z <= L_z

Esta elección facilita, en etapas posteriores, expresar magnitudes como
funciones de la profundidad D(z) o de un plano transversal D(x, y), que son
las salidas que menciona la guía del Proyecto 16.

En este módulo solo hay geometría: no hay material, ni partículas, ni física.
"""

from dataclasses import dataclass

import numpy as np

# Tolerancia geométrica (cm). Dos coordenadas que difieren menos que esto se
# consideran iguales. Es necesaria porque los números de punto flotante no son
# exactos: por ejemplo, 0.1 + 0.2 da 0.30000000000000004 en Python.
TOLERANCIA_CM = 1e-9

# Etiquetas posibles al clasificar un punto.
DENTRO = "dentro"
FRONTERA = "frontera"
FUERA = "fuera"


@dataclass(frozen=True)
class Caja:
    """Caja rectangular alineada con los ejes, definida por sus tres lados (cm)."""

    lado_x_cm: float
    lado_y_cm: float
    lado_z_cm: float

    def __post_init__(self):
        # Una caja con un lado nulo, negativo o no numérico no tiene sentido físico.
        for nombre, valor in (("lado_x_cm", self.lado_x_cm),
                              ("lado_y_cm", self.lado_y_cm),
                              ("lado_z_cm", self.lado_z_cm)):
            if not np.isfinite(valor) or valor <= 0:
                raise ValueError(f"{nombre} debe ser un número positivo; se recibió {valor!r}")

    # Límites de la caja --------------------------------------------------

    @property
    def x_min_cm(self):
        return -self.lado_x_cm / 2

    @property
    def x_max_cm(self):
        return self.lado_x_cm / 2

    @property
    def y_min_cm(self):
        return -self.lado_y_cm / 2

    @property
    def y_max_cm(self):
        return self.lado_y_cm / 2

    @property
    def z_min_cm(self):
        return 0.0

    @property
    def z_max_cm(self):
        return self.lado_z_cm

    def limites_cm(self):
        """Devuelve ((x_min, x_max), (y_min, y_max), (z_min, z_max)) en cm."""
        return ((self.x_min_cm, self.x_max_cm),
                (self.y_min_cm, self.y_max_cm),
                (self.z_min_cm, self.z_max_cm))


def clasificar_punto(caja, x_cm, y_cm, z_cm, tolerancia_cm=TOLERANCIA_CM):
    """
    Indica si el punto (x, y, z) está DENTRO, en la FRONTERA o FUERA de la caja.

    Para cada eje se calcula la distancia con signo a la cara más cercana:
        d = min(coordenada - mínimo, máximo - coordenada)
    d > 0 : el punto está entre las dos caras de ese eje.
    d = 0 : el punto está sobre una de las dos caras.
    d < 0 : el punto está más allá de una de las caras.

    El punto está dentro de la caja solo si lo está en los tres ejes a la vez,
    así que lo que decide es el eje "peor", es decir, el mínimo de las tres d.
    """
    if not np.all(np.isfinite([x_cm, y_cm, z_cm])):
        raise ValueError("Las coordenadas deben ser números finitos")

    d_x = min(x_cm - caja.x_min_cm, caja.x_max_cm - x_cm)
    d_y = min(y_cm - caja.y_min_cm, caja.y_max_cm - y_cm)
    d_z = min(z_cm - caja.z_min_cm, caja.z_max_cm - z_cm)
    d_min = min(d_x, d_y, d_z)

    if d_min > tolerancia_cm:
        return DENTRO
    if d_min < -tolerancia_cm:
        return FUERA
    return FRONTERA


def esta_dentro(caja, x_cm, y_cm, z_cm, incluir_frontera=True, tolerancia_cm=TOLERANCIA_CM):
    """
    Respuesta de sí/no: ¿pertenece el punto a la caja?

    Con incluir_frontera=True la caja se considera cerrada (las caras forman
    parte de ella). Con False solo cuenta el interior estricto.
    """
    clase = clasificar_punto(caja, x_cm, y_cm, z_cm, tolerancia_cm)
    if clase == DENTRO:
        return True
    if clase == FRONTERA:
        return incluir_frontera
    return False


def clasificar_puntos(caja, puntos_cm, tolerancia_cm=TOLERANCIA_CM):
    """
    Versión para muchos puntos a la vez con NumPy.

    puntos_cm: arreglo de forma (N, 3); cada fila es (x, y, z) en cm.
    Devuelve un arreglo de N etiquetas ("dentro", "frontera" o "fuera").
    Aplica la misma regla que clasificar_punto, pero sobre columnas completas.
    """
    puntos_cm = np.asarray(puntos_cm, dtype=float)
    if puntos_cm.ndim != 2 or puntos_cm.shape[1] != 3:
        raise ValueError("puntos_cm debe tener forma (N, 3)")
    if not np.all(np.isfinite(puntos_cm)):
        raise ValueError("Las coordenadas deben ser números finitos")

    minimos = np.array([caja.x_min_cm, caja.y_min_cm, caja.z_min_cm])
    maximos = np.array([caja.x_max_cm, caja.y_max_cm, caja.z_max_cm])

    # Distancias con signo por eje: forma (N, 3). Luego el mínimo por fila.
    d_por_eje = np.minimum(puntos_cm - minimos, maximos - puntos_cm)
    d_min = d_por_eje.min(axis=1)

    etiquetas = np.full(len(puntos_cm), FRONTERA, dtype=object)
    etiquetas[d_min > tolerancia_cm] = DENTRO
    etiquetas[d_min < -tolerancia_cm] = FUERA
    return etiquetas
