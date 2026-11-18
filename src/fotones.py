"""Estado de un fotón: energía (keV), posición (cm), dirección unitaria y estado de transporte."""

from __future__ import annotations

import numpy as np

# Intervalo de los datos XCOM disponibles (datos/*_xcom.csv)
ENERGIA_MIN_KEV = 1.0
ENERGIA_MAX_KEV = 300.0

ACTIVO = "activo"
# Razones de terminación
ABSORBIDO = "absorbido"            # efecto fotoeléctrico
ESCAPADO = "escapado"              # salió de la geometría
CORTE = "corte_energia"            # energía bajo el umbral de corte
LIMITE_EVENTOS = "limite_eventos"  # superó el número máximo de interacciones
ERROR_NUMERICO = "error_numerico"
RAZONES_TERMINACION = (ABSORBIDO, ESCAPADO, CORTE, LIMITE_EVENTOS, ERROR_NUMERICO)


def _vector3(valor, nombre: str) -> np.ndarray:
    v = np.asarray(valor, dtype=float)
    if v.shape != (3,) or not np.all(np.isfinite(v)):
        raise ValueError(f"{nombre} debe tener 3 componentes finitas")
    return v


class Foton:
    def __init__(self, energia_kev: float, posicion, direccion, registrar_trayectoria: bool = False):
        self.estado = ACTIVO
        self.n_interacciones = 0
        self.energia_kev = energia_kev
        self.posicion = posicion
        self.direccion = direccion
        # lista de (x, y, z, energía, evento) si se pide registrar
        self.trayectoria = [] if registrar_trayectoria else None
        self.registrar("inicio")

    @property
    def activo(self) -> bool:
        return self.estado == ACTIVO

    def _exigir_activo(self) -> None:
        if not self.activo:
            raise RuntimeError(f"el fotón ya terminó ({self.estado})")

    @property
    def energia_kev(self) -> float:
        return self._energia_kev

    @energia_kev.setter
    def energia_kev(self, valor: float) -> None:
        self._exigir_activo()
        valor = float(valor)
        if not ENERGIA_MIN_KEV <= valor <= ENERGIA_MAX_KEV:
            raise ValueError(f"energía fuera de {ENERGIA_MIN_KEV:g}-{ENERGIA_MAX_KEV:g} keV: {valor}")
        self._energia_kev = valor

    # Se devuelven copias para que nadie modifique el estado sin pasar por la validación.
    @property
    def posicion(self) -> np.ndarray:
        return self._posicion.copy()

    @posicion.setter
    def posicion(self, valor) -> None:
        self._exigir_activo()
        self._posicion = _vector3(valor, "posicion")

    @property
    def direccion(self) -> np.ndarray:
        return self._direccion.copy()

    @direccion.setter
    def direccion(self, valor) -> None:
        self._exigir_activo()
        u = _vector3(valor, "direccion")
        norma = np.linalg.norm(u)
        if norma == 0:
            raise ValueError("la dirección no puede ser el vector nulo")
        self._direccion = u / norma

    def mover(self, distancia_cm: float) -> None:
        """r -> r + s u."""
        if not distancia_cm >= 0:
            raise ValueError(f"distancia inválida: {distancia_cm}")
        self.posicion = self._posicion + distancia_cm * self._direccion

    def registrar(self, evento: str) -> None:
        if self.trayectoria is not None:
            self.trayectoria.append((*self._posicion.tolist(), self._energia_kev, evento))

    def terminar(self, razon: str) -> None:
        self._exigir_activo()
        if razon not in RAZONES_TERMINACION:
            raise ValueError(f"razón de terminación desconocida: {razon}")
        self.estado = razon
        self.registrar(razon)

    def __repr__(self) -> str:
        return (f"Foton(E={self._energia_kev:g} keV, r={self._posicion.tolist()} cm, "
                f"u={self._direccion.tolist()}, {self.estado})")
