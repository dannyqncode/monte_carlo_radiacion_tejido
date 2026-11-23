
from __future__ import annotations

import numpy as np


class TallyHistorias:
    def __init__(self, n_bins: int):
        if n_bins < 1:
            raise ValueError("se necesita al menos un bin")
        self.suma = np.zeros(n_bins)
        self.suma2 = np.zeros(n_bins)
        self.n_historias = 0
        self._historia: dict[int, float] = {}

    def sumar(self, indice: int, valor: float) -> None:
        if not 0 <= indice < len(self.suma):
            raise IndexError(f"bin fuera de rango: {indice}")
        self._historia[indice] = self._historia.get(indice, 0.0) + valor

    def cerrar_historia(self) -> None:
        for i, v in self._historia.items():
            self.suma[i] += v
            self.suma2[i] += v * v
        self._historia.clear()
        self.n_historias += 1

    def media(self) -> np.ndarray:
        """Contribución media por historia."""
        self._exigir_historias(1)
        return self.suma / self.n_historias

    def error_estandar(self) -> np.ndarray:
        self._exigir_historias(2)
        n = self.n_historias
        media = self.suma / n
        varianza = np.maximum(self.suma2 - n * media * media, 0) / (n - 1)
        return np.sqrt(varianza / n)

    def incertidumbre_relativa(self) -> np.ndarray:
        """error estándar / media; NaN donde la media es 0."""
        media = self.media()
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(media > 0, self.error_estandar() / media, np.nan)

    def _exigir_historias(self, minimo: int) -> None:
        if self._historia:
            raise RuntimeError("hay una historia sin cerrar")
        if self.n_historias < minimo:
            raise RuntimeError(f"se necesitan al menos {minimo} historias")
