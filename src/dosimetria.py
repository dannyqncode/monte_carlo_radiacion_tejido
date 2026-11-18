"""Malla de vóxeles, masas y conversión de energía depositada a dosis.

D [Gy] = E [J] / m [kg],  E [J] = E [keV] * 1.602176634e-16,  m [kg] = rho [g/cm3] * V [cm3] / 1000

Sin transporte de electrones, la "dosis" es energía transferida a electrones y
depositada en el punto de interacción (deposición local). Ver docs/07_calculo_de_dosis.md.
"""

from __future__ import annotations

import numpy as np

from phantom import Phantom

KEV_A_J = 1.602176634e-16  # 1 eV = 1.602176634e-19 J (valor exacto en el SI desde 2019)
G_A_KG = 1e-3


def dosis_gy(energia_kev, masa_kg):
    """D = E / m en Gy, con E en keV y m en kg."""
    return np.asarray(energia_kev) * KEV_A_J / np.asarray(masa_kg)


class MallaVoxeles:
    def __init__(self, phantom: Phantom, nx: int, ny: int, nz: int):
        if min(nx, ny, nz) < 1:
            raise ValueError("se necesita al menos un vóxel por eje")
        self.phantom = phantom
        self.forma = (nx, ny, nz)
        (x0, x1), (y0, y1), (z0, z1) = phantom.caja.limites()
        self.bordes_x = np.linspace(x0, x1, nx + 1)
        self.bordes_y = np.linspace(y0, y1, ny + 1)
        self.bordes_z = np.linspace(z0, z1, nz + 1)
        self._origen = (x0, y0, z0)
        self.tamano_cm = ((x1 - x0) / nx, (y1 - y0) / ny, (z1 - z0) / nz)

    @property
    def centros(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        return tuple((b[:-1] + b[1:]) / 2 for b in (self.bordes_x, self.bordes_y, self.bordes_z))

    @property
    def volumen_voxel_cm3(self) -> float:
        dx, dy, dz = self.tamano_cm
        return dx * dy * dz

    def indice(self, x: float, y: float, z: float) -> tuple[int, int, int]:
        """(ix, iy, iz) del vóxel que contiene el punto; un punto en la cara superior va al último vóxel."""
        idx = []
        for p, o, d, n in zip((x, y, z), self._origen, self.tamano_cm, self.forma):
            i = int((p - o) // d)
            if i < -1 or i > n:
                raise ValueError(f"punto fuera de la malla: {(x, y, z)}")
            idx.append(min(max(i, 0), n - 1))
        return tuple(idx)

    def masas_kg(self) -> np.ndarray:
        """Masa de cada vóxel (nx, ny, nz). Un vóxel que cruza capas suma la masa de cada parte."""
        dx, dy, _ = self.tamano_cm
        masa_z = self.phantom.masa_rebanadas_g_cm2(self.bordes_z) * dx * dy * G_A_KG
        return np.broadcast_to(masa_z, self.forma).copy()
