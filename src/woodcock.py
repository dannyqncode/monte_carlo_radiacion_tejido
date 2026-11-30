"""Transporte de fotones en un fantoma de vóxeles con seguimiento de Woodcock (delta tracking).

En lugar de calcular la distancia a cada cara de vóxel, el fotón avanza con el coeficiente
mayor de todos los materiales, mu_max. En el punto alcanzado la colisión es real con
probabilidad mu(material local) / mu_max; si no, es ficticia y el fotón sigue igual.
El resultado es exacto: equivale a muestrear el recorrido en el medio heterogéneo.
"""
from __future__ import annotations

import math

import numpy as np

from fotones import ENERGIA_MIN_KEV
from interacciones import COMPTON, FOTOELECTRICO, PROCESOS, RAYLEIGH, interactuar
from voxeles import PhantomVoxel


class TallyVoxel:
    """Energía depositada por vóxel y, por historia, en cada órgano (para su incertidumbre)."""

    def __init__(self, phantom: PhantomVoxel, mapa: bool = True):
        n = len(phantom.nombres_organos)
        self.energia = np.zeros(phantom.indices.size) if mapa else None
        self.suma, self.suma2 = [0.0] * n, [0.0] * n
        self.historias = 0
        self.inicial = self.depositada = self.escapada = self.perdida = 0.0
        self.eventos = dict.fromkeys(PROCESOS, 0)
        self._actual: dict[int, float] = {}

    def depositar(self, n: int, organo: int, energia: float) -> None:
        if self.energia is not None:
            self.energia[n] += energia
        self._actual[organo] = self._actual.get(organo, 0.0) + energia
        self.depositada += energia

    def cerrar_historia(self) -> None:
        for o, e in self._actual.items():
            self.suma[o] += e
            self.suma2[o] += e * e
        self._actual.clear()
        self.historias += 1

    def sumar(self, otro: "TallyVoxel") -> None:
        if self.energia is not None:
            self.energia += otro.energia
        self.suma = [a + b for a, b in zip(self.suma, otro.suma)]
        self.suma2 = [a + b for a, b in zip(self.suma2, otro.suma2)]
        self.historias += otro.historias
        for k in ("inicial", "depositada", "escapada", "perdida"):
            setattr(self, k, getattr(self, k) + getattr(otro, k))
        for p in PROCESOS:
            self.eventos[p] += otro.eventos[p]

    def energia_organos(self) -> tuple[np.ndarray, np.ndarray]:
        """(media, error estándar) de la energía depositada por historia en cada órgano (keV)."""
        n = self.historias
        s, s2 = np.array(self.suma), np.array(self.suma2)
        media = s / n
        var = np.clip(s2 / n - media ** 2, 0, None) * n / (n - 1)
        return media, np.sqrt(var / n)

    def error_balance(self) -> float:
        return abs(self.inicial - self.depositada - self.escapada - self.perdida) / self.inicial


def distancia_entrada(minimos, maximos, r, u) -> float | None:
    """Distancia t >= 0 a la que la recta r + t u entra en la caja, o None si no la cruza."""
    t0, t1 = 0.0, math.inf
    for p, d, lo, hi in zip(r, u, minimos, maximos):
        if d == 0.0:
            if not lo <= p <= hi:
                return None
            continue
        a, b = (lo - p) / d, (hi - p) / d
        if a > b:
            a, b = b, a
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return None
    return t0


class Transporte:
    def __init__(self, phantom: PhantomVoxel, corte_kev: float = 1.0, max_interacciones: int = 1000,
                 rayleigh: bool = True):
        if corte_kev < ENERGIA_MIN_KEV:
            raise ValueError(f"el corte no puede ser menor que {ENERGIA_MIN_KEV} keV")
        self.ph = phantom
        self.corte, self.max_int, self.rayleigh = corte_kev, max_interacciones, rayleigh
        self._mat = phantom.indices.tobytes()
        self._org = phantom.organos.tobytes()
        nx, ny, nz = phantom.forma
        self._pasos = (ny * nz, nz, 1)
        self._cache: dict[float, tuple] = {}

    def _coeficientes(self, energia: float):
        c = self._cache.get(energia)
        if c is None:
            mus = [m.coeficientes_lineales(energia) for m in self.ph.materiales]
            if not self.rayleigh:
                mus = [(0.0, b, c_) for _, b, c_ in mus]
            totales = [sum(m) for m in mus]
            c = (mus, totales, max(totales))
            if len(self._cache) < 64:
                self._cache[energia] = c
        return c

    def foton(self, energia: float, r, u, rng, tally: TallyVoxel, recorrido: list | None = None) -> str:
        """Sigue una historia desde r con dirección u (r puede estar fuera de la caja). Devuelve cómo terminó.

        Si se da recorrido, se le agregan (x, y, z, E, evento) de la entrada, cada colisión real y la salida.
        """
        ph = self.ph
        tally.inicial += energia
        t = distancia_entrada(ph.minimos, ph.maximos, r, u)
        if t is None:
            tally.escapada += energia
            tally.cerrar_historia()
            return "no_entra"
        x, y, z = (r[i] + t * u[i] for i in range(3))
        ux, uy, uz = u
        if recorrido is not None:
            recorrido.append((x, y, z, energia, "inicio"))
        (x0, y0, z0), (x1, y1, z1) = ph.minimos.tolist(), ph.maximos.tolist()
        dx, dy, dz = ph.tamano_cm
        nx, ny, nz = ph.forma
        px, py, _ = self._pasos
        mat, org = self._mat, self._org
        mus, totales, mu_max = self._coeficientes(energia)
        interacciones = 0
        while True:
            s = -math.log(1.0 - rng.random()) / mu_max
            x, y, z = x + s * ux, y + s * uy, z + s * uz
            if not (x0 <= x < x1 and y0 <= y < y1 and z0 <= z < z1):
                tally.escapada += energia
                estado = "escapado"
                if recorrido is not None:      # retrocede hasta la cara por la que salió
                    b = distancia_entrada(ph.minimos, ph.maximos, (x, y, z), (-ux, -uy, -uz)) or 0.0
                    recorrido.append((x - b * ux, y - b * uy, z - b * uz, energia, "escapado"))
                break
            i, j, k = min(int((x - x0) / dx), nx - 1), min(int((y - y0) / dy), ny - 1), min(int((z - z0) / dz), nz - 1)
            n = i * px + j * py + k
            m = mat[n]
            if rng.random() * mu_max >= totales[m]:
                continue                                   # colisión ficticia
            mu_r, mu_c, mu_f = mus[m]
            xi = rng.random() * totales[m]
            proceso = FOTOELECTRICO if xi < mu_f else COMPTON if xi < mu_f + mu_c else RAYLEIGH
            tally.eventos[proceso] += 1
            interacciones += 1
            res = interactuar(proceso, energia, (ux, uy, uz), rng)
            if recorrido is not None:
                recorrido.append((x, y, z, energia, proceso))
            if res.energia_transferida_kev > 0:
                tally.depositar(n, org[n], res.energia_transferida_kev)
            if proceso == FOTOELECTRICO:
                estado = "absorbido"
                break
            energia = res.energia_final_kev
            if energia < self.corte:
                tally.depositar(n, org[n], energia)
                estado = "corte_energia"
                break
            if interacciones >= self.max_int:
                tally.perdida += energia
                estado = "limite_eventos"
                break
            ux, uy, uz = res.direccion_final
            if proceso == COMPTON:
                mus, totales, mu_max = self._coeficientes(energia)
        tally.cerrar_historia()
        return estado
