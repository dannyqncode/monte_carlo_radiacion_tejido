"""Transporte de un fotón por el phantom, historia por historia.

En cada vuelo se muestrea la profundidad óptica tau = -ln(xi). La distancia hasta
la interacción en un medio de coeficiente mu es s = tau / mu. Si antes se llega a
un plano entre capas, se avanza hasta él, se descuenta mu * d de tau y se sigue
con el mu de la capa siguiente: tau NO se vuelve a muestrear en la interfaz.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

from fotones import (ABSORBIDO, CORTE, ENERGIA_MIN_KEV, ERROR_NUMERICO, ESCAPADO, LIMITE_EVENTOS,
                     Foton)
from geometria import distancia_a_salida
from interacciones import (COMPTON, FOTOELECTRICO, RAYLEIGH, interactuar, probabilidades,
                           seleccionar_proceso, validar_modelo_rayleigh)
from phantom import Phantom

MAX_CRUCES_POR_VUELO = 10_000  # protección contra ciclos en las fronteras


@dataclass(frozen=True)
class OpcionesTransporte:
    corte_kev: float = 1.0             # bajo esta energía el fotón se deposita localmente
    max_interacciones: int = 1000
    modelo_rayleigh: str = "thomson"   # "thomson" (aproximación) u "omitir"

    def __post_init__(self):
        if self.corte_kev < ENERGIA_MIN_KEV:
            raise ValueError(f"el corte no puede ser menor que {ENERGIA_MIN_KEV} keV (límite de los datos)")
        if self.max_interacciones < 1:
            raise ValueError("max_interacciones debe ser al menos 1")
        validar_modelo_rayleigh(self.modelo_rayleigh)


@dataclass
class HistoriaFoton:
    """Resumen energético de una historia (keV)."""
    energia_inicial: float
    depositada: float = 0.0            # transferida a electrones + corte, depositada localmente
    transferida_fotoelectrico: float = 0.0
    transferida_compton: float = 0.0
    depositada_corte: float = 0.0
    escapada: float = 0.0
    no_contabilizada: float = 0.0      # límite de eventos o error numérico
    eventos: dict = field(default_factory=lambda: {FOTOELECTRICO: 0, COMPTON: 0, RAYLEIGH: 0})
    z_primera_interaccion: float = math.inf
    z_salida: float | None = None
    razon: str = ""


def _mu_total(mu: tuple[float, float, float], incluir_rayleigh: bool) -> float:
    return (mu[0] if incluir_rayleigh else 0.0) + mu[1] + mu[2]


def transportar_foton(foton: Foton, phantom: Phantom, rng, opciones: OpcionesTransporte,
                      depositar: Callable[[tuple[float, float, float], float], None]) -> HistoriaFoton:
    """Sigue al fotón hasta que termina. depositar(posición, energía_keV) recibe cada depósito local."""
    historia = HistoriaFoton(foton.energia_kev)
    incluir_r = opciones.modelo_rayleigh != "omitir"
    caja = phantom.caja
    capa = phantom.indice_capa(foton.posicion[2], foton.direccion[2])

    def depositar_en(r, energia, campo):
        depositar(r, energia)
        historia.depositada += energia
        setattr(historia, campo, getattr(historia, campo) + energia)

    while foton.activo:
        if foton.n_interacciones >= opciones.max_interacciones:
            historia.no_contabilizada = foton.energia_kev
            foton.terminar(LIMITE_EVENTOS)
            break

        energia = foton.energia_kev
        mu = phantom.capas[capa].material.coeficientes_lineales(energia)
        tau = -math.log(1.0 - rng.random())  # 1 - xi está en (0, 1]: nunca ln(0)

        # vuelo: puede cruzar varias capas antes de interactuar
        escapa = False
        for _ in range(MAX_CRUCES_POR_VUELO):
            r, u = foton.posicion, foton.direccion
            d_salida = distancia_a_salida(caja, r, u)
            d_capa = phantom.distancia_a_frontera_capa(r[2], u[2], capa)
            d_frontera = min(d_salida, d_capa)
            mu_t = _mu_total(mu, incluir_r)
            if tau < mu_t * d_frontera:
                foton.mover(tau / mu_t)
                break
            foton.mover(d_frontera)
            tau = max(tau - mu_t * d_frontera, 0.0)
            siguiente = capa + (1 if u[2] > 0 else -1)
            if d_salida <= d_capa or not 0 <= siguiente < len(phantom.capas):
                escapa = True
                break
            capa = siguiente
            mu = phantom.capas[capa].material.coeficientes_lineales(energia)
        else:
            historia.no_contabilizada = energia
            foton.terminar(ERROR_NUMERICO)
            break

        if escapa:
            historia.escapada = energia
            historia.z_salida = float(foton.posicion[2])
            foton.terminar(ESCAPADO)
            break

        # interacción en el punto alcanzado
        r = tuple(foton.posicion.tolist())
        proceso = seleccionar_proceso(probabilidades(*mu, incluir_rayleigh=incluir_r), rng.random())
        resultado = interactuar(proceso, energia, tuple(foton.direccion.tolist()), rng)
        if foton.n_interacciones == 0:
            historia.z_primera_interaccion = r[2]
        foton.n_interacciones += 1
        historia.eventos[proceso] += 1
        foton.registrar(proceso)

        if proceso == FOTOELECTRICO:
            depositar_en(r, resultado.energia_transferida_kev, "transferida_fotoelectrico")
            foton.terminar(ABSORBIDO)
            break
        if proceso == COMPTON:
            depositar_en(r, resultado.energia_transferida_kev, "transferida_compton")
        if resultado.energia_final_kev < opciones.corte_kev:
            depositar_en(r, resultado.energia_final_kev, "depositada_corte")
            foton.terminar(CORTE)
            break
        foton.energia_kev = resultado.energia_final_kev
        foton.direccion = resultado.direccion_final

    historia.razon = foton.estado
    return historia
