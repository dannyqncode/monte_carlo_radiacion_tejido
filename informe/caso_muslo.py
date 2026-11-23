"""Caso de aplicación: muslo humano como phantom de capas. No modifica el simulador.

Cada caso (con y sin fémur, cuatro energías) se simula en 10 lotes independientes de 10^5 historias.
La incertidumbre de la dosis por capa es el error estándar entre lotes.

Uso, desde la carpeta raíz del proyecto:  python informe/caso_muslo.py  [--recalcular]
"""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from simulacion import ConfiguracionSimulacion, simular  # noqa: E402

CAPAS = [("adiposo", 1.0), ("musculo", 2.9), ("hueso_cortical", 0.75), ("adiposo", 1.4),
         ("hueso_cortical", 0.75), ("musculo", 8.7), ("adiposo", 1.0)]
NOMBRES = ["Grasa anterior", "Cuádriceps", "Cortical anterior", "Cavidad medular", "Cortical posterior",
           "Músculo posterior", "Grasa posterior"]
COLORES = {"adiposo": "#eb6834", "musculo": "#1baf7a", "hueso_cortical": "#eda100"}
ENERGIAS = (40.0, 60.0, 80.0, 100.0)
LADO, LOTES, N_LOTE, NZ, SEMILLA = 16.5, 10, 100_000, 330, 12345
PLANOS = np.cumsum([0.0] + [e for _, e in CAPAS])
JSON = RAIZ / "resultados" / "muslo" / "dosis_por_capa.json"
GRIS, REJILLA = "#52514e", "#e4e3df"


def sin_femur():
    return [("musculo" if i in (2, 3, 4) else m, e) for i, (m, e) in enumerate(CAPAS)]


def lote(args):
    energia, con_femur, i = args
    r = simular(ConfiguracionSimulacion(energia_kev=energia, n_fotones=N_LOTE, semilla=SEMILLA + i,
                                        capas=CAPAS if con_femur else sin_femur(), lado_x_cm=LADO, lado_y_cm=LADO,
                                        voxeles=(1, 1, NZ), n_trayectorias=0))
    z, d, _ = r.perfil_z()
    x = r.resumen()
    return energia, con_femur, d, x["energia_depositada_media_por_foton_kev"], x["balance_error_relativo"], z


def bordes_figura():
    return np.unique(np.round(np.concatenate([np.linspace(a, b, max(1, round((b - a) / 0.3)) + 1)
                                              for a, b in zip(PLANOS[:-1], PLANOS[1:])]), 6))


def calcular():
    tareas = [(e, f, i) for e in ENERGIAS for f in (True, False) for i in range(LOTES)]
    with Pool() as pool:
        salidas = pool.map(lote, tareas, chunksize=1)
    z = salidas[0][5]
    bordes = bordes_figura()
    datos = {"capas": CAPAS, "nombres": NOMBRES, "lado_cm": LADO, "lotes": LOTES, "historias_por_lote": N_LOTE,
             "z_figura": ((bordes[:-1] + bordes[1:]) / 2).tolist(), "bordes_figura": bordes.tolist(), "casos": {}}
    for e in ENERGIAS:
        for f in (True, False):
            grupo = [s for s in salidas if s[0] == e and s[1] == f]
            d = np.array([s[2] for s in grupo])
            por_capa = np.array([d[:, (z > a) & (z < b)].mean(axis=1) for a, b in zip(PLANOS[:-1], PLANOS[1:])])
            dep = np.array([s[3] for s in grupo])
            perfil = np.array([d[:, (z > a) & (z < b)].mean(axis=1) for a, b in zip(bordes[:-1], bordes[1:])])
            datos["casos"][f"{e:g}_{'con' if f else 'sin'}"] = {
                "dosis_capa": por_capa.mean(axis=1).tolist(),
                "error_capa": (por_capa.std(axis=1, ddof=1) / np.sqrt(LOTES)).tolist(),
                "lotes_capa": por_capa.tolist(),
                "edep_kev": float(dep.mean()), "edep_error_kev": float(dep.std(ddof=1) / np.sqrt(LOTES)),
                "balance_max": max(s[4] for s in grupo), "perfil": perfil.mean(axis=1).tolist()}
    JSON.parent.mkdir(parents=True, exist_ok=True)
    JSON.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    return datos


def cociente(datos, e, capa=5):
    """Dosis con fémur / sin fémur en una capa, con su error (lote a lote, propagado)."""
    c, s = datos["casos"][f"{e:g}_con"], datos["casos"][f"{e:g}_sin"]
    r = c["dosis_capa"][capa] / s["dosis_capa"][capa]
    return r, r * np.hypot(c["error_capa"][capa] / c["dosis_capa"][capa], s["error_capa"][capa] / s["dosis_capa"][capa])


def franjas(ax, fuente=9, rotulos=True):
    for (m, _), a, b in zip(CAPAS, PLANOS[:-1], PLANOS[1:]):
        ax.axvspan(a, b, color=COLORES[m], alpha=0.14, linewidth=0)
    if rotulos:
        for t, x in (("Grasa", 0.5), ("Cuádriceps", 2.45), ("Fémur", 5.35), ("Músculo posterior", 11.15), ("Grasa", 16.0)):
            ax.text(x, 1.02, t, transform=ax.get_xaxis_transform(), ha="center", fontsize=fuente, color=GRIS)


def estilo(ax):
    ax.grid(True, color=REJILLA, linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)


def perfil_ax(ax, datos, ancho=1.7):
    b = datos["bordes_figura"]
    ax.stairs(datos["casos"]["60_con"]["perfil"], b, color="black", linewidth=ancho, label="Con fémur")
    ax.stairs(datos["casos"]["60_sin"]["perfil"], b, linestyle="--", color=GRIS, linewidth=ancho, label="Sin fémur (músculo)")
    ax.set_yscale("log")
    ax.set_xlim(0, PLANOS[-1])
    ax.set_xlabel("Profundidad $z$ (cm)")
    ax.set_ylabel("$D(z)$ (Gy por fotón)")
    estilo(ax)


def figuras(datos):
    plt.rcParams.update({"font.size": 11})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4), gridspec_kw={"width_ratios": [1.7, 1]})
    perfil_ax(a1, datos)
    franjas(a1)
    a1.legend(frameon=False, loc="lower left")
    r = [cociente(datos, e) for e in ENERGIAS]
    a2.errorbar(ENERGIAS, [100 * x for x, _ in r], yerr=[100 * s for _, s in r], fmt="o-", color="#1c5cab")
    a2.set_ylim(0, 100)
    a2.set_xlabel("Energía del haz (keV)")
    a2.set_ylabel("Dosis tras el fémur (% del caso sin fémur)")
    estilo(a2)
    fig.tight_layout()
    fig.savefig(RAIZ / "informe" / "figuras" / "muslo_dz.pdf")
    plt.close(fig)

    plt.rcParams.update({"font.size": 17})
    fig, ax = plt.subplots(figsize=(8.5, 3.3))
    perfil_ax(ax, datos, 2.4)
    franjas(ax, 12)
    ax.legend(frameon=False, loc="lower left", fontsize=14)
    fig.tight_layout()
    fig.savefig(RAIZ / "poster" / "figuras" / "muslo_poster.png", dpi=300)
    plt.close(fig)


def imprimir(datos):
    for e in ENERGIAS:
        c, s = datos["casos"][f"{e:g}_con"], datos["casos"][f"{e:g}_sin"]
        r, dr = cociente(datos, e)
        print(f"\n{e:g} keV  E_dep = {c['edep_kev']:.3f} ± {c['edep_error_kev']:.3f} keV ({100 * c['edep_kev'] / e:.1f} %)  "
              f"sin fémur {s['edep_kev']:.3f} ± {s['edep_error_kev']:.3f}  balance {max(c['balance_max'], s['balance_max']):.1e}  "
              f"tras fémur/sin fémur = {100 * r:.1f} ± {100 * dr:.1f} %")
        for n, d, x, ds, xs in zip(NOMBRES, c["dosis_capa"], c["error_capa"], s["dosis_capa"], s["error_capa"]):
            print(f"  {n:20s} con {d:.3e} ± {x:.1e}   sin {ds:.3e} ± {xs:.1e}")


if __name__ == "__main__":
    datos = json.loads(JSON.read_text(encoding="utf-8")) if JSON.exists() and "--recalcular" not in sys.argv else calcular()
    figuras(datos)
    imprimir(datos)
