"""Figuras nuevas del informe (carpeta informe/figuras). No modifica el simulador.

- destino_fotones y convergencia_tejidos: a partir de los resultados ya guardados en resultados/.
- multicapa_dz y energia_tejidos: simulaciones nuevas con semilla fija (se imprimen los valores).

Uso, desde la carpeta raíz del proyecto:  python informe/generar_figuras.py
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = Path(__file__).resolve().parent / "figuras"
sys.path.insert(0, str(RAIZ / "src"))

from materiales import cargar_material  # noqa: E402
from simulacion import ConfiguracionSimulacion, simular  # noqa: E402

TEJIDOS = [
    ("adiposo", "Adiposo", "#eb6834"),
    ("agua", "Agua", "#2a78d6"),
    ("musculo", "Músculo", "#1baf7a"),
    ("hueso_cortical", "Hueso cortical", "#eda100"),
]
GRISES = "#52514e"
REJILLA = "#e4e3df"
SEMILLA = 12345
plt.rcParams.update({"font.size": 11, "axes.titlesize": 12})


def estilo(ax):
    ax.grid(True, color=REJILLA, linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(SALIDA / f"{nombre}.pdf")
    plt.close(fig)
    print(f"  -> figuras/{nombre}.pdf")


def resumen(material, n):
    with open(RAIZ / "resultados" / "materiales" / material / f"60keV_N{n}" / "resumen.json", encoding="utf-8") as f:
        return json.load(f)


def figura_destino_fotones():
    categorias = [("Absorbidos", "#1c5cab"), ("Transmitidos", "#6da7ec"),
                  ("Retrodispersados", "#c9c7c0"), ("Escapes laterales", "#8d8b85")]
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    for i, (carpeta, nombre, _) in enumerate(TEJIDOS):
        r = resumen(carpeta, 1000000)
        n, e = r["n_fotones"], r["escapes"]
        valores = [r["terminaciones"]["absorbido"], e["transmitidos_z_max"], e["retrodispersados_z0"], e["laterales"]]
        izquierda = 0
        for (cat, color), v in zip(categorias, valores):
            f = 100 * v / n
            ax.barh(i, f, left=izquierda, color=color, edgecolor="white", label=cat if i == 0 else None)
            if f > 4:
                ax.text(izquierda + f / 2, i, f"{f:.1f}", ha="center", va="center", fontsize=9,
                        color="white" if color in ("#1c5cab", "#8d8b85") else "black")
            izquierda += f
    ax.set_yticks(range(len(TEJIDOS)), [t[1] for t in TEJIDOS])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Porcentaje de los fotones incidentes (%)")
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, fontsize=9)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    guardar(fig, "destino_fotones")


def figura_convergencia_tejidos():
    ns = np.array([10_000, 100_000, 1_000_000])
    fig, ax = plt.subplots(figsize=(6, 4))
    for carpeta, nombre, color in TEJIDOS:
        inc = [100 * resumen(carpeta, n)["incertidumbre_relativa"] for n in ns]
        ax.loglog(ns, inc, "o-", color=color, label=nombre)
        ax.loglog(ns, inc[0] * np.sqrt(ns[0] / ns), ":", color=color, linewidth=1)
    ax.plot([], [], ":", color=GRISES, label=r"$\propto 1/\sqrt{N}$")
    ax.set_xlabel("Número de historias $N$")
    ax.set_ylabel("Incertidumbre relativa de $E_{dep}$ (%)")
    ax.legend(frameon=False)
    estilo(ax)
    guardar(fig, "convergencia_tejidos")


def figura_multicapa(n=100_000):
    capas = [("adiposo", 1.0), ("musculo", 3.0), ("hueso_cortical", 1.0), ("musculo", 5.0)]
    color = {c: col for c, _, col in TEJIDOS}
    print(f"Phantom de capas y músculo homogéneo, 60 keV, N = {n}:")
    fig, ax = plt.subplots(figsize=(7, 4.2))
    inicio = 0.0
    for material, espesor in capas:
        ax.axvspan(inicio, inicio + espesor, color=color[material], alpha=0.12, linewidth=0)
        inicio += espesor
    for etiqueta, capas_sim, estilo_linea in (("Phantom de capas", capas, "-"),
                                               ("Músculo homogéneo", [("musculo", 10.0)], "--")):
        r = simular(ConfiguracionSimulacion(energia_kev=60, n_fotones=n, semilla=SEMILLA, capas=capas_sim,
                                            n_trayectorias=0))
        z, d, s = r.perfil_z()
        res = r.resumen()
        ax.errorbar(z, d, yerr=s, fmt=estilo_linea, color="black" if estilo_linea == "-" else GRISES,
                    linewidth=1.6, elinewidth=0.8, label=etiqueta)
        print(f"  {etiqueta}: E_dep = {res['energia_depositada_media_por_foton_kev']:.3f} ± "
              f"{res['error_estandar_kev']:.3f} keV; balance {res['balance_error_relativo']:.1e}; "
              f"tiempo {res['tiempo_s']:.1f} s")
        for zi in (0.1, 3.9, 4.1, 4.9, 5.1, 9.9):
            k = int(np.argmin(abs(z - zi)))
            print(f"     z = {z[k]:.1f} cm: D = {d[k]:.3e} ± {s[k]:.1e} Gy")
    for x, texto in ((0.5, "Adiposo"), (2.5, "Músculo"), (4.5, "Hueso"), (7.5, "Músculo")):
        ax.text(x, 1.02, texto, transform=ax.get_xaxis_transform(), ha="center", fontsize=9, color=GRISES)
    ax.set_yscale("log")
    ax.set_xlim(0, 10)
    ax.set_xlabel("Profundidad $z$ (cm)")
    ax.set_ylabel("$D(z)$ (Gy por fotón incidente)")
    ax.legend(frameon=False, loc="lower left")
    estilo(ax)
    guardar(fig, "multicapa_dz")


def figura_energia(n=20_000):
    energias = [20, 30, 40, 50, 60, 80, 100, 150, 200, 300]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.8))
    print(f"Fracción de energía depositada (bloque de 10 cm, N = {n} por punto):")
    for carpeta, nombre, color in TEJIDOS:
        m = cargar_material(carpeta)
        e_fina = np.geomspace(10, 300, 200)
        ax1.loglog(e_fina, [m.coef_lineal(e, "fotoelectrico") / m.coef_lineal(e) for e in e_fina],
                   color=color, label=nombre)
        fracciones, errores = [], []
        for e in energias:
            r = simular(ConfiguracionSimulacion(energia_kev=e, n_fotones=n, semilla=SEMILLA,
                                                capas=[(carpeta, 10.0)], voxeles=(1, 1, 10), n_trayectorias=0))
            res = r.resumen()
            fracciones.append(100 * res["energia_depositada_media_por_foton_kev"] / e)
            errores.append(100 * res["error_estandar_kev"] / e)
        ax2.errorbar(energias, fracciones, yerr=errores, fmt="o-", color=color, markersize=4, label=nombre)
        print(f"  {nombre}: " + ", ".join(f"{e} keV {f:.1f}±{s:.1f} %" for e, f, s in zip(energias, fracciones, errores)))
    ax1.set_xlabel("Energía del fotón (keV)")
    ax1.set_ylabel(r"$P_{fot} = \mu_{fot}/\mu_{total}$")
    ax1.set_title("(a) Probabilidad fotoeléctrica")
    ax2.set_xscale("log")
    ax2.set_xlabel("Energía del fotón (keV)")
    ax2.set_ylabel("Energía depositada (% de la incidente)")
    ax2.set_title("(b) Energía depositada en 10 cm")
    ax2.set_ylim(0, 105)
    ax2.legend(frameon=False, fontsize=9)
    for ax in (ax1, ax2):
        ax.set_xticks([10, 20, 50, 100, 200, 300], ["10", "20", "50", "100", "200", "300"])
        ax.minorticks_off()
        estilo(ax)
    ax1.set_yticks([1e-3, 1e-2, 1e-1, 1])
    guardar(fig, "energia_tejidos")


if __name__ == "__main__":
    SALIDA.mkdir(exist_ok=True)
    figura_destino_fotones()
    figura_convergencia_tejidos()
    figura_multicapa()
    figura_energia()
