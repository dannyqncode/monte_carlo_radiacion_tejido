"""Figuras del póster 2 a partir de los resultados guardados. No modifica el simulador.

Uso, desde la carpeta raíz del proyecto:  python poster/generar_figuras2.py
"""

import json
import sys
from multiprocessing import Pool

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402

from generar_figuras import RAIZ, SALIDA, TEJIDOS, TINTA, TINTA_SECUNDARIA, estilo, guardar  # noqa: E402
from simulacion import ConfiguracionSimulacion, simular  # noqa: E402

sys.path.insert(0, str(RAIZ))
from animacion import FONDO_TEJIDO, trayectorias  # noqa: E402
from partes.muslo import CAPAS as CAPAS_MULTICAPA, LADO as LADO_MULTICAPA, NOMBRES as ETIQUETAS  # noqa: E402

ORDEN = ["adiposo", "agua", "musculo", "hueso_cortical"]
ENERGIAS = [20, 30, 40, 50, 60, 80, 100, 150, 200, 300]
PLANOS = np.cumsum([0.0] + [e for _, e in CAPAS_MULTICAPA])
COLOR_EVENTO = {"compton": "#1f77b4", "rayleigh": "#2ca02c", "fotoelectrico": "#d62728"}


def tejido(clave):
    return next(t for t in TEJIDOS if t[0] == clave)


def resumen(clave):
    return json.loads((RAIZ / "resultados" / "materiales" / clave / "60keV_N1000000" / "resumen.json").read_text(encoding="utf-8"))


def carpeta_multicapa(energia=60):
    return RAIZ / "resultados" / "anatomia" / "muslo" / f"{energia}keV_N1000000"


def franjas(ax):
    for (m, _), a, b in zip(CAPAS_MULTICAPA, PLANOS[:-1], PLANOS[1:]):
        ax.axvspan(a, b, color=FONDO_TEJIDO[m], alpha=0.75, linewidth=0)


def figura_destino():
    categorias = [("Absorbidos", "#1c5cab"), ("Transmitidos", "#6da7ec"),
                  ("Retrodispersados", "#c9c7c0"), ("Escapes laterales", "#8d8b85")]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for i, clave in enumerate(ORDEN):
        r, izquierda = resumen(clave), 0.0
        e = r["escapes"]
        valores = [r["terminaciones"]["absorbido"], e["transmitidos_z_max"], e["retrodispersados_z0"], e["laterales"]]
        print(clave, [round(100 * v / r["n_fotones"], 1) for v in valores])
        for (cat, color), v in zip(categorias, valores):
            f = 100 * v / r["n_fotones"]
            ax.barh(i, f, left=izquierda, color=color, edgecolor="white", label=cat if i == 0 else None)
            if f > 4:
                ax.text(izquierda + f / 2, i, f"{f:.1f}", ha="center", va="center", fontsize=15,
                        color="white" if color in ("#1c5cab", "#8d8b85") else TINTA)
            izquierda += f
    ax.set_yticks(range(len(ORDEN)), [tejido(c)[1] for c in ORDEN], fontsize=16)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Fotones incidentes (%)", fontsize=17, color=TINTA)
    ax.tick_params(axis="x", labelsize=15)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.legend(ncol=2, loc="lower center", bbox_to_anchor=(0.45, 1.0), frameon=False, fontsize=15)
    guardar(fig, "p2_destino")


def fraccion(args):
    clave, e = args
    r = simular(ConfiguracionSimulacion(energia_kev=e, n_fotones=20_000, semilla=12345, capas=[(clave, 10.0)],
                                        voxeles=(1, 1, 10), n_trayectorias=0)).resumen()
    return 100 * r["energia_depositada_media_por_foton_kev"] / e


def figura_energia():
    tareas = [(c, float(e)) for c in ORDEN for e in ENERGIAS]
    with Pool() as pool:
        valores = np.array(pool.map(fraccion, tareas)).reshape(len(ORDEN), len(ENERGIAS))
    fig, ax = plt.subplots(figsize=(9, 5.2))
    for clave, fila in zip(ORDEN, valores):
        _, nombre, color = tejido(clave)
        print(nombre, np.round(fila, 1).tolist())
        ax.plot(ENERGIAS, fila, "o-", color=color, linewidth=2.6, markersize=7, markeredgecolor="white", label=nombre)
    ax.axvline(60, color=TINTA_SECUNDARIA, linestyle="--", linewidth=1.3)
    ax.text(62, 4, "60 keV", fontsize=14, color=TINTA_SECUNDARIA)
    ax.set_xscale("log")
    ax.set_xticks([20, 40, 60, 100, 200, 300], ["20", "40", "60", "100", "200", "300"])
    ax.minorticks_off()
    ax.set_ylim(0, 103)
    ax.set_xlabel("Energía del haz (keV)", fontsize=17, color=TINTA)
    ax.set_ylabel("Energía depositada (%)", fontsize=17, color=TINTA)
    estilo(ax)
    ax.legend(frameon=False, fontsize=15, loc="upper right")
    guardar(fig, "p2_energia")


def corte_xz(carpeta):
    z = np.load(carpeta / "dosis.npz")
    return z["bordes_x"], z["bordes_z"], z["dosis_3d"][:, 9:11, :].mean(axis=1)


def figura_mapas():
    casos = [("Agua", RAIZ / "resultados/materiales/agua/60keV_N1000000"),
             ("Hueso cortical", RAIZ / "resultados/materiales/hueso_cortical/60keV_N1000000"),
             ("Multicapa (muslo)", carpeta_multicapa())]
    datos = [corte_xz(c) for _, c in casos]
    vmax = max(d[2].max() for d in datos)
    norma = LogNorm(vmin=vmax / 3000, vmax=vmax)
    fig, ejes = plt.subplots(1, 3, figsize=(13, 5.2), layout="constrained")
    for ax, (titulo, _), (bx, bz, d) in zip(ejes, casos, datos):
        cmap = plt.get_cmap("inferno").copy()
        cmap.set_bad("#000004")
        cmap.set_under("#000004")
        malla = ax.pcolormesh(bx, bz, np.ma.masked_less_equal(d.T, 0), cmap=cmap, norm=norma, rasterized=True)
        ax.set_ylim(bz[-1], bz[0])
        ax.set_aspect("equal")
        ax.set_title(titulo, fontsize=17, color=TINTA)
        ax.set_xlabel("x (cm)", fontsize=15, color=TINTA)
        ax.tick_params(labelsize=13)
    for p in PLANOS[1:-1]:
        ejes[2].axhline(p, color="white", linewidth=0.8, alpha=0.75)
    ejes[0].set_ylabel("Profundidad z (cm)", fontsize=15, color=TINTA)
    barra = fig.colorbar(malla, ax=ejes, fraction=0.025, pad=0.015)
    barra.set_label("Dosis (Gy por fotón)", fontsize=15)
    barra.ax.tick_params(labelsize=13)
    fig.savefig(SALIDA / "p2_mapas.png", dpi=300)
    plt.close(fig)


def figura_capas():
    fig, ax = plt.subplots(figsize=(7, 6.8))
    for (m, e), a, nombre in zip(CAPAS_MULTICAPA, PLANOS[:-1], ETIQUETAS):
        ax.add_patch(plt.Rectangle((0, a), 4.6, e, facecolor=FONDO_TEJIDO[m], edgecolor=TINTA_SECUNDARIA, lw=1.2))
        ax.plot([4.6, 5.0], [a + e / 2] * 2, color=TINTA_SECUNDARIA, lw=0.9)
        ax.text(5.08, a + e / 2, f"{nombre}: {e:g} cm", va="center", fontsize=16, color=TINTA)
    for x in (1.5, 2.3, 3.1):
        ax.annotate("", xy=(x, -0.1), xytext=(x, -2.0), arrowprops=dict(arrowstyle="-|>", color="#e2a229", lw=3))
    ax.text(2.3, -2.3, "haz de fotones", ha="center", va="bottom", fontsize=15, color=TINTA_SECUNDARIA)
    ax.set(xlim=(-1.0, 12.3), ylim=(16.8, -3.3))
    ax.set_yticks([0, 4, 8, 12, 16])
    ax.set_xticks([])
    ax.set_ylabel("Profundidad z (cm)", fontsize=16, color=TINTA)
    ax.tick_params(labelsize=14)
    for lado in ("top", "right", "bottom"):
        ax.spines[lado].set_visible(False)
    guardar(fig, "p2_capas")


def figura_dz():
    datos = json.loads((RAIZ / "resultados/anatomia/muslo/dosis_por_capa.json").read_text(encoding="utf-8"))
    b = datos["bordes_figura"]
    fig, ax = plt.subplots(figsize=(10, 5.4))
    franjas(ax)
    ax.stairs(datos["casos"]["60_con"]["perfil"], b, color=TINTA, linewidth=2.8, label="Con fémur")
    ax.stairs(datos["casos"]["60_sin"]["perfil"], b, color=TINTA_SECUNDARIA, linestyle="--", linewidth=2.4,
              label="Sin fémur (músculo)")
    for t, x in (("Grasa", 0.5), ("Cuádriceps", 2.45), ("Fémur", 5.35), ("Músculo posterior", 11.15), ("Grasa", 16.0)):
        ax.text(x, 1.02, t, transform=ax.get_xaxis_transform(), ha="center", fontsize=14, color=TINTA_SECUNDARIA)
    ax.set_yscale("log")
    ax.set_xlim(0, PLANOS[-1])
    ax.set_xlabel("Profundidad z (cm)", fontsize=17, color=TINTA)
    ax.set_ylabel("D(z) (Gy por fotón)", fontsize=17, color=TINTA)
    estilo(ax)
    ax.legend(frameon=False, fontsize=15, loc="lower left")
    guardar(fig, "p2_dz")


def figura_blindaje():
    datos = json.loads((RAIZ / "resultados/anatomia/muslo/dosis_por_capa.json").read_text(encoding="utf-8"))
    energias = [40, 60, 80, 100]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for i, e in enumerate(energias):
        c, s = datos["casos"][f"{e}_con"], datos["casos"][f"{e}_sin"]
        r = 100 * c["dosis_capa"][5] / s["dosis_capa"][5]
        ax.bar(i, r, width=0.62, color="#1c5cab")
        ax.text(i, r + 2, f"{r:.1f} %", ha="center", fontsize=17, fontweight="bold", color=TINTA)
        print(f"{e} keV: {r:.1f} %")
    ax.axhline(100, color=TINTA_SECUNDARIA, linestyle="--", linewidth=1.6)
    ax.text(-0.42, 102, "Dosis sin fémur", fontsize=14, color=TINTA_SECUNDARIA)
    ax.set_xticks(range(4), [f"{e} keV" for e in energias], fontsize=16)
    ax.set_ylim(0, 115)
    ax.set_ylabel("Dosis tras el fémur (%)", fontsize=16, color=TINTA)
    ax.tick_params(axis="y", labelsize=14)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    guardar(fig, "p2_blindaje")


def figura_trayectorias(n=30):
    fotones, _, _, term = trayectorias("multicapa", n, 60.0, 12345)
    prof, m = PLANOS[-1], LADO_MULTICAPA / 2
    fig = plt.figure(figsize=(7, 6.6))
    ax = fig.add_subplot(projection="3d", computed_zorder=False)
    for z in PLANOS:
        ax.plot([-m, m, m, -m, -m], [-m, -m, m, m, -m], [prof - z] * 5, color=TINTA_SECUNDARIA, lw=0.7, zorder=1)
    for x, y in ((-m, -m), (m, -m), (m, m), (-m, m)):
        ax.plot([x, x], [y, y], [0, prof], color=TINTA_SECUNDARIA, lw=0.7, zorder=1)
    for x in (-0.9, 0, 0.9):
        ax.plot([x, x], [0, 0], [prof + 3, prof + 0.2], color="#e2a229", lw=2.4, zorder=2)
    for f in fotones:
        p = f["xyz"]
        ax.plot(p[:, 0], p[:, 1], prof - p[:, 2], color=TINTA_SECUNDARIA, lw=0.75, alpha=0.8, zorder=3)
        for punto, evento in zip(p[1:], f["eventos"][1:]):
            if evento in COLOR_EVENTO:
                ax.plot(punto[0], punto[1], prof - punto[2], "o", color=COLOR_EVENTO[evento], ms=4, zorder=4)
        if f["final"] == "escapado":
            ax.plot(p[-1, 0], p[-1, 1], prof - p[-1, 2], "x", color=TINTA_SECUNDARIA, ms=5, zorder=4)
    ax.set(xlim=(-m - 1, m + 1), ylim=(-m - 1, m + 1), zlim=(0, prof + 3))
    ax.set_zticks(prof - np.array([0, 4, 8, 12, 16]), labels=["0", "4", "8", "12", "16"])
    ax.set_xlabel("x (cm)", fontsize=13)
    ax.set_ylabel("y (cm)", fontsize=13)
    ax.set_zlabel("z (cm)", fontsize=13)
    ax.tick_params(labelsize=11, pad=0)
    ax.set_box_aspect((LADO_MULTICAPA + 2, LADO_MULTICAPA + 2, prof + 3))
    ax.view_init(elev=18, azim=-62)
    ax.grid(False)
    for eje in (ax.xaxis, ax.yaxis, ax.zaxis):
        eje.set_pane_color((1, 1, 1, 0))
    marcas = [plt.Line2D([], [], ls="", marker="o", color=c, ms=7) for c in COLOR_EVENTO.values()]
    marcas.append(plt.Line2D([], [], ls="", marker="x", color=TINTA_SECUNDARIA, ms=7))
    fig.legend(marcas, ["Compton", "Rayleigh", "Fotoeléctrico", "Escape"], loc="lower center", ncol=4, fontsize=13,
               frameon=False)
    fig.subplots_adjust(left=0, right=0.95, top=1.03, bottom=0.05)
    fig.savefig(SALIDA / "p2_trayectorias.png", dpi=300)
    plt.close(fig)
    print("trayectorias", term["absorbido"], term["escapado"])


if __name__ == "__main__":
    figura_destino()
    figura_energia()
    figura_mapas()
    figura_capas()
    figura_dz()
    figura_blindaje()
    figura_trayectorias()
    print("Figuras en", SALIDA)
