"""Interacciones de fotones: selección del proceso, fotoeléctrico, Compton y Rayleigh.

Energías en keV. Las direcciones son vectores unitarios (ux, uy, uz).
Aproximaciones (ver docs/05_modelo_de_interacciones.md):
- Fotoeléctrico: toda la energía del fotón se deposita en el punto de interacción
  (no se transportan el fotoelectrón ni la fluorescencia).
- Compton: ángulo según Klein-Nishina (electrón libre en reposo); la probabilidad
  total sí viene de XCOM, que incluye los efectos de ligadura.
- Rayleigh: sin factores de forma atómicos no hay distribución angular verificable;
  "thomson" usa (1 + cos^2) como aproximación y "omitir" excluye el proceso.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

ENERGIA_REPOSO_ELECTRON_KEV = 510.99895  # CODATA 2018

FOTOELECTRICO = "fotoelectrico"
COMPTON = "compton"
RAYLEIGH = "rayleigh"
PROCESOS = (FOTOELECTRICO, COMPTON, RAYLEIGH)

MODELOS_RAYLEIGH = ("thomson", "omitir")


@dataclass(frozen=True)
class ResultadoInteraccion:
    proceso: str
    energia_final_kev: float                # 0 si el fotón fue absorbido
    direccion_final: tuple[float, float, float] | None
    energia_transferida_kev: float          # energía cedida a electrones

    @property
    def absorbido(self) -> bool:
        return self.proceso == FOTOELECTRICO


def validar_modelo_rayleigh(modelo: str) -> None:
    if modelo == "factor_forma":
        raise NotImplementedError("Rayleigh con factores de forma requiere datos que aún no están en el proyecto")
    if modelo not in MODELOS_RAYLEIGH:
        raise ValueError(f"modelo de Rayleigh desconocido: {modelo}. Opciones: {MODELOS_RAYLEIGH}")


def probabilidades(mu_coherente: float, mu_incoherente: float, mu_fotoelectrico: float,
                   incluir_rayleigh: bool = True) -> dict[str, float]:
    """P_i = mu_i / mu_total para cada proceso."""
    mu_r = mu_coherente if incluir_rayleigh else 0.0
    total = mu_r + mu_incoherente + mu_fotoelectrico
    if not total > 0:
        raise ValueError("el coeficiente total debe ser positivo")
    return {FOTOELECTRICO: mu_fotoelectrico / total, COMPTON: mu_incoherente / total, RAYLEIGH: mu_r / total}


def seleccionar_proceso(probs: dict[str, float], xi: float) -> str:
    """Elige el proceso i cuya probabilidad acumulada supera xi (xi uniforme en [0, 1))."""
    acumulada = 0.0
    for proceso in PROCESOS:
        acumulada += probs[proceso]
        if xi < acumulada:
            return proceso
    return next(p for p in reversed(PROCESOS) if probs[p] > 0)  # xi ~ 1 por redondeo


def energia_compton(energia_kev: float, cos_theta: float) -> float:
    """E' = E / (1 + (E / m_e c^2)(1 - cos theta))."""
    return energia_kev / (1 + energia_kev / ENERGIA_REPOSO_ELECTRON_KEV * (1 - cos_theta))


def klein_nishina_relativa(energia_kev: float, cos_theta: float) -> float:
    """dsigma/dOmega de Klein-Nishina dividida por r_e^2 / 2 (adimensional).

    f = r^2 (r + 1/r - sin^2 theta), con r = E'/E. Vale 2 en theta = 0, su máximo.
    """
    r = energia_compton(energia_kev, cos_theta) / energia_kev
    return r * r * (r + 1 / r - (1 - cos_theta * cos_theta))


def muestrear_cos_compton(energia_kev: float, rng) -> float:
    """cos theta con densidad proporcional a Klein-Nishina, por rechazo (cota f <= 2)."""
    while True:
        mu = 2 * rng.random() - 1
        if 2 * rng.random() <= klein_nishina_relativa(energia_kev, mu):
            return mu


def muestrear_cos_thomson(rng) -> float:
    """cos theta con densidad proporcional a 1 + cos^2 theta (Thomson, sin factor de forma)."""
    while True:
        mu = 2 * rng.random() - 1
        if 2 * rng.random() <= 1 + mu * mu:
            return mu


def rotar_direccion(u: tuple[float, float, float], cos_theta: float, phi: float) -> tuple[float, float, float]:
    """Nueva dirección a un ángulo polar theta y azimutal phi respecto de u."""
    ux, uy, uz = u
    sen_theta = math.sqrt(max(0.0, 1 - cos_theta * cos_theta))
    cp, sp = math.cos(phi), math.sin(phi)
    if abs(uz) > 0.99999999:
        signo = 1.0 if uz > 0 else -1.0
        return sen_theta * cp, sen_theta * sp, signo * cos_theta
    a = math.sqrt(1 - uz * uz)
    nx = sen_theta * (ux * uz * cp - uy * sp) / a + ux * cos_theta
    ny = sen_theta * (uy * uz * cp + ux * sp) / a + uy * cos_theta
    nz = -sen_theta * cp * a + uz * cos_theta
    n = math.sqrt(nx * nx + ny * ny + nz * nz)  # corrige el redondeo acumulado
    return nx / n, ny / n, nz / n


def interactuar(proceso: str, energia_kev: float, u: tuple[float, float, float], rng) -> ResultadoInteraccion:
    """Aplica un proceso ya seleccionado y devuelve el estado del fotón y la energía cedida."""
    if proceso == FOTOELECTRICO:
        return ResultadoInteraccion(proceso, 0.0, None, energia_kev)
    if proceso == COMPTON:
        cos_t = muestrear_cos_compton(energia_kev, rng)
        e_final = energia_compton(energia_kev, cos_t)
        nueva_u = rotar_direccion(u, cos_t, 2 * math.pi * rng.random())
        return ResultadoInteraccion(proceso, e_final, nueva_u, energia_kev - e_final)
    if proceso == RAYLEIGH:
        cos_t = muestrear_cos_thomson(rng)
        nueva_u = rotar_direccion(u, cos_t, 2 * math.pi * rng.random())
        return ResultadoInteraccion(proceso, energia_kev, nueva_u, 0.0)
    raise ValueError(f"proceso desconocido: {proceso}")
