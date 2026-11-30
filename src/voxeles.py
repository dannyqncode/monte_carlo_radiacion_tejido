from __future__ import annotations

import math

import numpy as np

from dosimetria import G_A_KG
from materiales import Material, cargar_material


class PhantomVoxel:
    """Fantoma de vóxeles: cada vóxel guarda el índice de su material y el de su órgano (0 = ninguno)."""

    def __init__(self, materiales, indices, tamano_cm, origen_cm=(0.0, 0.0, 0.0), organos=None,
                 nombres_organos=()):
        indices = np.ascontiguousarray(indices, dtype=np.uint8)
        if indices.ndim != 3 or min(indices.shape) < 1:
            raise ValueError("los índices deben formar una matriz 3D no vacía")
        self.materiales: list[Material] = [cargar_material(m) if isinstance(m, str) else m for m in materiales]
        if int(indices.max()) >= len(self.materiales):
            raise ValueError("hay índices de material sin material asociado")
        tam = np.broadcast_to(np.asarray(tamano_cm, dtype=float), (3,)).copy()
        if not np.all(np.isfinite(tam) & (tam > 0)):
            raise ValueError(f"tamaño de vóxel inválido: {tamano_cm}")
        self.indices = indices
        self.forma = indices.shape
        self.tamano_cm = tuple(tam.tolist())
        self.minimos = np.asarray(origen_cm, dtype=float)
        self.maximos = self.minimos + tam * self.forma
        self.organos = (np.zeros_like(indices) if organos is None
                        else np.ascontiguousarray(organos, dtype=np.uint8))
        if self.organos.shape != self.forma:
            raise ValueError("la matriz de órganos debe tener la misma forma que la de materiales")
        self.nombres_organos = ["ninguno", *nombres_organos]
        if int(self.organos.max()) >= len(self.nombres_organos):
            raise ValueError("hay índices de órgano sin nombre")

    @property
    def volumen_voxel_cm3(self) -> float:
        return math.prod(self.tamano_cm)

    def centros(self):
        return tuple(m + (np.arange(n) + 0.5) * d for m, n, d in zip(self.minimos, self.forma, self.tamano_cm))

    def densidades(self) -> np.ndarray:
        return np.array([m.densidad for m in self.materiales])[self.indices]

    def masas_kg(self) -> np.ndarray:
        return self.densidades() * self.volumen_voxel_cm3 * G_A_KG

    def masa_organos_kg(self) -> np.ndarray:
        return np.bincount(self.organos.ravel(), weights=self.masas_kg().ravel(), minlength=len(self.nombres_organos))

    def indice(self, x: float, y: float, z: float):
        """(i, j, k) del vóxel que contiene el punto, o None si está fuera."""
        ijk = tuple(int((p - m) // d) for p, m, d in zip((x, y, z), self.minimos, self.tamano_cm))
        return ijk if all(0 <= i < n for i, n in zip(ijk, self.forma)) else None

    def material_en(self, x, y, z) -> str | None:
        ijk = self.indice(x, y, z)
        return None if ijk is None else self.materiales[self.indices[ijk]].nombre

    def organo(self, nombre: str) -> int:
        return self.nombres_organos.index(nombre)


class Lienzo:
    """Construye un PhantomVoxel pintando formas (elipsoides y cáscaras) en orden: lo último pintado queda encima."""

    def __init__(self, minimos, maximos, tamano_cm: float, fondo: str = "aire"):
        self.minimos = np.asarray(minimos, dtype=float)
        forma = np.round((np.asarray(maximos, dtype=float) - self.minimos) / tamano_cm).astype(int)
        if np.any(forma < 1):
            raise ValueError("los límites deben contener al menos un vóxel")
        self.tamano = float(tamano_cm)
        self.forma = tuple(forma.tolist())
        self.ejes = [self.minimos[i] + (np.arange(n) + 0.5) * self.tamano for i, n in enumerate(self.forma)]
        self.materiales = [fondo]
        self.indices = np.zeros(self.forma, dtype=np.uint8)
        self.organos = np.zeros(self.forma, dtype=np.uint8)
        self.nombres_organos: list[str] = []

    def _indice_material(self, nombre: str) -> int:
        if nombre not in self.materiales:
            cargar_material(nombre)
            self.materiales.append(nombre)
        return self.materiales.index(nombre)

    def _indice_organo(self, nombre: str) -> int:
        if nombre not in self.nombres_organos:
            self.nombres_organos.append(nombre)
        return self.nombres_organos.index(nombre) + 1

    def _ventana(self, centro, radio):
        return tuple(slice(max(0, int((c - radio - m) // self.tamano)), min(n, int((c + radio - m) // self.tamano) + 2))
                     for c, m, n in zip(centro, self.minimos, self.forma))

    def _coordenadas(self, ventana):
        x, y, z = (e[v] for e, v in zip(self.ejes, ventana))
        return x[:, None, None], y[None, :, None], z[None, None, :]

    @staticmethod
    def _dentro(x, y, z, centro, semiejes, rot_z):
        dx, dy, dz = x - centro[0], y - centro[1], z - centro[2]
        if rot_z:
            c, s = math.cos(math.radians(rot_z)), math.sin(math.radians(rot_z))
            dx, dy = c * dx + s * dy, -s * dx + c * dy
        a, b, d = semiejes
        return (dx / a) ** 2 + (dy / b) ** 2 + (dz / d) ** 2 <= 1.0

    def elipsoide(self, centro, semiejes, rot_z: float = 0.0, grosor: float | None = None, condicion=None):
        """Región (ventana, máscara) de un elipsoide, o de su cáscara si se da el grosor.

        rot_z gira el elipsoide alrededor del eje z (grados). condicion(x, y, z) recorta la región.
        """
        if min(semiejes) <= 0 or (grosor is not None and not 0 < grosor < min(semiejes)):
            raise ValueError("semiejes o grosor inválidos")
        ventana = self._ventana(centro, max(semiejes))
        x, y, z = self._coordenadas(ventana)
        m = self._dentro(x, y, z, centro, semiejes, rot_z)
        if grosor is not None:
            m &= ~self._dentro(x, y, z, centro, [s - grosor for s in semiejes], rot_z)
        if condicion is not None:
            m &= np.broadcast_to(condicion(x, y, z), m.shape)
        return ventana, m

    def pintar(self, region, material: str, organo: str | None = None, solo_sobre=None, quitar_organo: bool = True):
        """Asigna el material (y el órgano) a la región. solo_sobre limita a vóxeles que ya tienen esos materiales."""
        ventana, m = region
        if solo_sobre is not None:
            m = m & np.isin(self.indices[ventana], [self.materiales.index(n) for n in solo_sobre if n in self.materiales])
        self.indices[ventana][m] = self._indice_material(material)
        if organo is not None:
            self.organos[ventana][m] = self._indice_organo(organo)
        elif quitar_organo:
            self.organos[ventana][m] = 0

    def phantom(self) -> PhantomVoxel:
        return PhantomVoxel(self.materiales, self.indices, self.tamano, self.minimos, self.organos, self.nombres_organos)
