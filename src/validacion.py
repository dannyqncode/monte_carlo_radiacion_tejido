"""Validaciones físicas y numéricas del motor. Se ejecutan con: python main.py --validar

Cada función devuelve una tabla (lista de dict) que se guarda en CSV; las figuras van a figuras/validacion.
"""

from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from graficas import guardar_figura
from interacciones import energia_compton, klein_nishina_relativa, muestrear_cos_compton
from materiales import CARPETA_DATOS, cargar_material
from simulacion import ConfiguracionSimulacion, simular

PROCESOS_XCOM = ("coherente", "incoherente", "fotoelectrico", "total")


def _leer_csv(nombre: str) -> list[dict]:
    with open(CARPETA_DATOS / nombre, newline="") as f:
        return list(csv.DictReader(l for l in f if not l.startswith("#")))


def _guardar_csv(filas: list[dict], ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)


def validar_xcom() -> list[dict]:
    """Interpolación log-log frente a valores XCOM que no están en las tablas del proyecto."""
    filas = []
    for v in _leer_csv("xcom_verificacion.csv"):
        m = cargar_material(v["material"])
        e = float(v["energia_MeV"]) * 1000
        for p in PROCESOS_XCOM:
            xcom, calc = float(v[p]), m.coef_masico(e, p)
            filas.append({"material": m.nombre, "energia_kev": e, "proceso": p, "xcom_cm2_g": xcom,
                          "calculado_cm2_g": calc, "error_relativo": calc / xcom - 1})
    return filas


def coef_transferencia_modelo(material, energia_kev: float) -> float:
    """mu_tr/rho del modelo: fotoeléctrico completo + Compton con la fracción media de Klein-Nishina."""
    mu = np.linspace(-1, 1, 20001)
    f = np.array([klein_nishina_relativa(energia_kev, m) for m in mu])
    t = energia_kev - np.array([energia_compton(energia_kev, m) for m in mu])
    fraccion = np.trapezoid(f * t, mu) / np.trapezoid(f, mu) / energia_kev
    return material.coef_masico(energia_kev, "fotoelectrico") + material.coef_masico(energia_kev, "incoherente") * fraccion


def validar_mu_en() -> list[dict]:
    """Energía transferida por el modelo frente a mu_en/rho de NIST (agua)."""
    agua = cargar_material("agua")
    filas = []
    for v in _leer_csv("agua_mu_en_nist.csv"):
        e = float(v["energia_MeV"]) * 1000
        modelo, nist = coef_transferencia_modelo(agua, e), float(v["mu_en_rho"])
        filas.append({"energia_kev": e, "modelo_mu_tr_rho": modelo, "nist_mu_en_rho": nist,
                      "error_relativo": modelo / nist - 1})
    return filas


def validar_beer_lambert(energias=(20, 60, 100, 300), n=20_000, semilla=101) -> tuple[list[dict], dict]:
    """Primarios sin colisión: P(primera interacción más allá de z) frente a exp(-mu z)."""
    agua = cargar_material("agua")
    filas, curvas = [], {}
    zs = np.arange(0.5, 10.01, 0.5)
    for e in energias:
        r = simular(ConfiguracionSimulacion(energia_kev=e, n_fotones=n, semilla=semilla, voxeles=(1, 1, 1),
                                            n_trayectorias=0))
        mu = agua.coef_lineal(e)
        sobrevive = np.array([(r.z_primera_interaccion > z).mean() for z in zs])
        teorico = np.exp(-mu * zs)
        sigma = np.sqrt(teorico * (1 - teorico) / n)
        curvas[e] = (zs, sobrevive, teorico, sigma)
        for z, s, t, sg in zip(zs, sobrevive, teorico, sigma):
            filas.append({"energia_kev": e, "z_cm": z, "simulado": s, "beer_lambert": t,
                          "error_relativo": s / t - 1, "z_score": (s - t) / sg})
        # transmisión total (con dispersados) frente a primarios: no son la misma magnitud
        transmitidos = r.escapes["transmitidos_z_max"] / n
        filas.append({"energia_kev": e, "z_cm": "transmision_total_z10", "simulado": transmitidos,
                      "beer_lambert": math.exp(-mu * 10), "error_relativo": transmitidos / math.exp(-mu * 10) - 1,
                      "z_score": float("nan")})
    return filas, curvas


def validar_beer_lambert_capas(energia=60, n=20_000, semilla=102) -> list[dict]:
    capas = [("adiposo", 2.0), ("musculo", 3.0), ("hueso_cortical", 1.0), ("musculo", 4.0)]
    r = simular(ConfiguracionSimulacion(energia_kev=energia, n_fotones=n, semilla=semilla, capas=capas,
                                        voxeles=(1, 1, 1), n_trayectorias=0))
    filas = []
    for z in (1, 2, 3.5, 5, 5.5, 6, 8):
        tau, z0 = 0.0, 0.0
        for nombre, esp in capas:
            tau += cargar_material(nombre).coef_lineal(energia) * max(0.0, min(z, z0 + esp) - z0)
            z0 += esp
        t = math.exp(-tau)
        s = (r.z_primera_interaccion > z).mean()
        filas.append({"z_cm": z, "simulado": s, "teorico": t, "error_relativo": s / t - 1,
                      "z_score": (s - t) / math.sqrt(t * (1 - t) / n)})
    return filas


def validar_klein_nishina(energias=(20, 100, 300), n=100_000, semilla=103) -> tuple[list[dict], dict]:
    rng = np.random.default_rng(semilla)
    filas, histos = [], {}
    x = np.linspace(-1, 1, 20001)
    bordes = np.linspace(-1, 1, 41)
    for e in energias:
        cos_t = np.array([muestrear_cos_compton(e, rng) for _ in range(n)])
        f = np.array([klein_nishina_relativa(e, m) for m in x])
        norma = np.trapezoid(f, x)
        e_final = np.array([energia_compton(e, c) for c in cos_t])
        e_final_teo = np.trapezoid(f * np.array([energia_compton(e, m) for m in x]), x) / norma
        obs, _ = np.histogram(cos_t, bordes)
        esp = np.array([np.trapezoid(f[(x >= a) & (x <= b)], x[(x >= a) & (x <= b)]) for a, b in zip(bordes[:-1], bordes[1:])]) / norma * n
        chi2 = float(np.sum((obs - esp) ** 2 / esp))
        histos[e] = (bordes, obs, esp)
        filas.append({
            "energia_kev": e, "n_muestras": n,
            "cos_medio_muestreado": cos_t.mean(), "cos_medio_analitico": np.trapezoid(x * f, x) / norma,
            "E_final_media_muestreada_kev": e_final.mean(), "E_final_media_analitica_kev": e_final_teo,
            "error_estandar_E_final_kev": e_final.std(ddof=1) / math.sqrt(n),
            "chi2": chi2, "grados_libertad": len(obs) - 1, "p_valor": float(stats.chi2.sf(chi2, len(obs) - 1)),
            "max_error_conservacion_kev": float(np.max(np.abs(e_final + (e - e_final) - e))),
        })
    return filas, histos


def validar_balance(n=5_000, semilla=104) -> list[dict]:
    filas = []
    for capas, energias in (([("agua", 10.0)], (1.5, 20, 60, 300)),
                            ([("adiposo", 1.0), ("musculo", 3.0), ("hueso_cortical", 1.0), ("musculo", 5.0)], (30, 100))):
        for e in energias:
            r = simular(ConfiguracionSimulacion(energia_kev=e, n_fotones=n, semilla=semilla, capas=capas,
                                                voxeles=(5, 5, 10), n_trayectorias=0))
            b = r.balance_kev
            filas.append({"phantom": r.phantom.describir(), "energia_kev": e, **{k: v for k, v in b.items()},
                          "error_relativo_balance": r.resumen()["balance_error_relativo"]})
    return filas


def validar_convergencia(ns=(100, 300, 1_000, 3_000, 10_000, 30_000, 100_000), energia=60, semilla=105) -> list[dict]:
    filas = []
    for n in ns:
        r = simular(ConfiguracionSimulacion(energia_kev=energia, n_fotones=n, semilla=semilla, voxeles=(10, 10, 20),
                                            n_trayectorias=0))
        media, err = float(r.tally_total.media()[0]), float(r.tally_total.error_estandar()[0])
        z, d, s = r.perfil_z()
        filas.append({"n_fotones": n, "energia_depositada_media_kev": media, "error_estandar_kev": err,
                      "incertidumbre_relativa": err / media, "rel_por_raiz_n": err / media * math.sqrt(n),
                      "D_z_primera_rebanada_gy": d[0], "incert_rel_D_z_primera_rebanada": s[0] / d[0],
                      "tiempo_s": r.tiempo_s})
    return filas


def sensibilidad_rayleigh(energias=(20, 60), n=20_000, semilla=106) -> list[dict]:
    filas = []
    for e in energias:
        for modelo in ("thomson", "omitir"):
            r = simular(ConfiguracionSimulacion(energia_kev=e, n_fotones=n, semilla=semilla, voxeles=(1, 1, 10),
                                                modelo_rayleigh=modelo, n_trayectorias=0))
            _, d, s = r.perfil_z()
            filas.append({"energia_kev": e, "modelo_rayleigh": modelo,
                          "energia_depositada_media_kev": float(r.tally_total.media()[0]),
                          "error_estandar_kev": float(r.tally_total.error_estandar()[0]),
                          "retrodispersados": r.escapes["retrodispersados_z0"] / n,
                          "D_primer_cm_gy": d[0], "D_primer_cm_error_gy": s[0]})
    return filas


# --- figuras -----------------------------------------------------------------

def _figura_beer_lambert(curvas):
    fig, ax = plt.subplots(figsize=(7, 5))
    for e, (z, s, t, sg) in curvas.items():
        linea, = ax.plot(z, t, "-", lw=1, label=f"{e} keV: exp(-μz)")
        ax.errorbar(z, s, yerr=sg, fmt="o", ms=3, color=linea.get_color(), label=f"{e} keV: simulación")
    ax.set(yscale="log", xlabel="z (cm)", ylabel="fracción de primarios sin colisión",
           title="Beer-Lambert: primarios sin colisión en agua")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=2)
    return fig


def _figura_klein_nishina(histos):
    fig, axs = plt.subplots(1, len(histos), figsize=(5 * len(histos), 4))
    for ax, (e, (bordes, obs, esp)) in zip(np.atleast_1d(axs), histos.items()):
        c = (bordes[:-1] + bordes[1:]) / 2
        ax.errorbar(c, obs, yerr=np.sqrt(obs), fmt="o", ms=3, label="muestreo")
        ax.step(bordes, np.append(esp, esp[-1]), where="post", label="Klein-Nishina")
        ax.set(title=f"{e} keV", xlabel="cos θ", ylabel="cuentas por bin")
        ax.legend(fontsize=8)
    fig.suptitle("Distribución angular Compton: muestreo frente a Klein-Nishina")
    fig.tight_layout()
    return fig


def _figura_convergencia(filas):
    n = np.array([f["n_fotones"] for f in filas])
    rel = np.array([f["incertidumbre_relativa"] for f in filas])
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.loglog(n, 100 * rel, "o-", label="incertidumbre relativa de la energía depositada")
    ax.loglog(n, 100 * rel[0] * np.sqrt(n[0] / n), "--", label="∝ 1/√N")
    ax.set(xlabel="N (fotones)", ylabel="incertidumbre relativa (%)", title="Convergencia, agua, 60 keV")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=8)
    return fig


def _figura_mu_en(filas):
    e = np.array([f["energia_kev"] for f in filas])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.5, 6), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    a1.loglog(e, [f["nist_mu_en_rho"] for f in filas], "o", label="NIST μen/ρ")
    a1.loglog(e, [f["modelo_mu_tr_rho"] for f in filas], "-", label="modelo μtr/ρ")
    a1.set(ylabel="cm²/g", title="Energía transferida a electrones: modelo frente a NIST (agua)")
    a1.legend()
    a2.semilogx(e, [100 * f["error_relativo"] for f in filas], "o-")
    a2.axhline(0, color="gray", lw=0.8)
    a2.set(xlabel="E (keV)", ylabel="diferencia (%)")
    for a in (a1, a2):
        a.grid(alpha=0.3, which="both")
    fig.tight_layout()
    return fig


def ejecutar_validaciones(carpeta_resultados: Path, carpeta_figuras: Path) -> dict:
    inicio = time.perf_counter()
    resumen = {}

    xcom = validar_xcom()
    _guardar_csv(xcom, carpeta_resultados / "xcom_interpolacion.csv")
    resumen["xcom_max_error_relativo"] = max(abs(f["error_relativo"]) for f in xcom)
    resumen["xcom_comparaciones"] = len(xcom)

    mu_en = validar_mu_en()
    _guardar_csv(mu_en, carpeta_resultados / "mu_en_agua.csv")
    resumen["mu_en_max_error_relativo"] = max(abs(f["error_relativo"]) for f in mu_en)
    guardar_figura(_figura_mu_en(mu_en), carpeta_figuras, "mu_en_agua")

    bl, curvas = validar_beer_lambert()
    _guardar_csv(bl, carpeta_resultados / "beer_lambert.csv")
    zs = [f["z_score"] for f in bl if isinstance(f["z_cm"], float)]
    resumen["beer_lambert_max_abs_z_score"] = max(abs(z) for z in zs)
    resumen["beer_lambert_puntos"] = len(zs)
    guardar_figura(_figura_beer_lambert(curvas), carpeta_figuras, "beer_lambert")

    capas = validar_beer_lambert_capas()
    _guardar_csv(capas, carpeta_resultados / "beer_lambert_capas.csv")
    resumen["beer_lambert_capas_max_abs_z_score"] = max(abs(f["z_score"]) for f in capas)

    kn, histos = validar_klein_nishina()
    _guardar_csv(kn, carpeta_resultados / "klein_nishina.csv")
    resumen["klein_nishina_p_valores"] = {f["energia_kev"]: f["p_valor"] for f in kn}
    guardar_figura(_figura_klein_nishina(histos), carpeta_figuras, "klein_nishina")

    balance = validar_balance()
    _guardar_csv(balance, carpeta_resultados / "balance_energia.csv")
    resumen["balance_max_error_relativo"] = max(f["error_relativo_balance"] for f in balance)

    conv = validar_convergencia()
    _guardar_csv(conv, carpeta_resultados / "convergencia.csv")
    guardar_figura(_figura_convergencia(conv), carpeta_figuras, "convergencia")

    ray = sensibilidad_rayleigh()
    _guardar_csv(ray, carpeta_resultados / "sensibilidad_rayleigh.csv")

    resumen["tiempo_s"] = time.perf_counter() - inicio
    (carpeta_resultados / "resumen_validacion.json").write_text(json.dumps(resumen, indent=2), encoding="utf-8")
    print(json.dumps(resumen, indent=2))
    return resumen
