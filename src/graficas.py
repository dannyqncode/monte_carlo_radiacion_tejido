"""Figuras: geometría de la caja y resultados de la simulación.

Uso (solo la figura de geometría):  python src/graficas.py [--lx 10 --ly 10 --lz 10] [--no-mostrar]
Las figuras de resultados las genera main.py.
"""

import argparse
from itertools import combinations, product
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from geometria import DENTRO, FRONTERA, FUERA, Caja, clasificar_puntos

CARPETA_FIGURAS = Path(__file__).resolve().parent.parent / "figuras"

PUNTOS = np.array([
    [0, 0, 5],
    [3, -2, 7.5],
    [5, 0, 5],
    [0, 0, 0],
    [6, 1, 4],
    [0, 0, -2],
], dtype=float)

ESTILO = {DENTRO: ("tab:green", "o"), FRONTERA: ("tab:orange", "s"), FUERA: ("tab:red", "x")}


def aristas(caja):
    vertices = list(product(*caja.limites()))
    # dos vértices forman arista si difieren en una sola coordenada
    return [(a, b) for a, b in combinations(vertices, 2)
            if sum(i != j for i, j in zip(a, b)) == 1]


def dibujar(caja, puntos=PUNTOS):
    clases = clasificar_puntos(caja, puntos)
    (x0, x1), (y0, y1), (z0, z1) = caja.limites()
    margen = 0.3 * max(caja.lx, caja.ly, caja.lz)

    fig = plt.figure(figsize=(15, 5.5))
    fig.subplots_adjust(left=0.01, right=0.98, bottom=0.12, top=0.86, wspace=0.35)

    ax3d = fig.add_subplot(1, 3, 1, projection="3d")
    for a, b in aristas(caja):
        ax3d.plot(*zip(a, b), color="tab:blue", lw=1.2)
    ax3d.set(xlabel="x (cm)", ylabel="y (cm)", zlabel="z (cm)", title="Vista 3D")
    ax3d.set_box_aspect((caja.lx, caja.ly, caja.lz))

    ax_xz = fig.add_subplot(1, 3, 2)
    ax_xz.add_patch(plt.Rectangle((x0, z0), caja.lx, caja.lz, fill=False, color="tab:blue", lw=1.5))
    ax_xz.set(xlabel="x (cm)", ylabel="z, profundidad (cm)", title="Proyección x-z",
              xlim=(x0 - margen, x1 + margen), ylim=(z1 + margen, z0 - margen))

    ax_xy = fig.add_subplot(1, 3, 3)
    ax_xy.add_patch(plt.Rectangle((x0, y0), caja.lx, caja.ly, fill=False, color="tab:blue", lw=1.5))
    ax_xy.set(xlabel="x (cm)", ylabel="y (cm)", title="Proyección x-y",
              xlim=(x0 - margen, x1 + margen), ylim=(y0 - margen, y1 + margen))

    for clase, (color, marcador) in ESTILO.items():
        p = puntos[clases == clase]
        if len(p) == 0:
            continue
        ax3d.scatter(p[:, 0], p[:, 1], p[:, 2], color=color, marker=marcador)
        ax_xz.scatter(p[:, 0], p[:, 2], color=color, marker=marcador, label=clase)
        ax_xy.scatter(p[:, 0], p[:, 1], color=color, marker=marcador)

    for ax in (ax_xz, ax_xy):
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
    ax_xz.legend(loc="lower right", fontsize=8)
    fig.suptitle(f"Caja {caja.lx:g} × {caja.ly:g} × {caja.lz:g} cm (sin material asignado)")
    return fig, clases


# --- Figuras de la simulación ------------------------------------------------

NOTA_DOSIS = "deposición local, sin transporte de electrones"
COLOR_EVENTO = {"compton": "tab:blue", "rayleigh": "tab:green", "fotoelectrico": "tab:red",
                "corte_energia": "tab:purple", "limite_eventos": "black"}
COLOR_CAPA = {"agua": "#d6eaf8", "adiposo": "#fdebd0", "musculo": "#f5b7b1", "hueso_cortical": "#e5e7e9"}


def guardar_figura(fig, carpeta: Path, nombre: str) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(carpeta / f"{nombre}.{ext}", dpi=150)
    plt.close(fig)


def _dibujar_capas_xz(ax, phantom, etiquetas=True):
    (x0, x1), _, _ = phantom.caja.limites()
    for capa, z0, z1 in zip(phantom.capas, phantom.planos_z[:-1], phantom.planos_z[1:]):
        nombre = capa.material.nombre
        ax.add_patch(plt.Rectangle((x0, z0), x1 - x0, z1 - z0, color=COLOR_CAPA.get(nombre, "#eeeeee"),
                                   ec="gray", lw=0.8, label=nombre if etiquetas else None))


def figura_phantom(phantom, radio_haz_cm):
    fig, ax = plt.subplots(figsize=(6, 6))
    _dibujar_capas_xz(ax, phantom)
    ax.plot([-radio_haz_cm, radio_haz_cm], [0, 0], color="gold", lw=5, label=f"haz (R = {radio_haz_cm:g} cm)")
    for x in (-radio_haz_cm, 0, radio_haz_cm):
        ax.annotate("", xy=(x, 1.2), xytext=(x, -1.2), arrowprops=dict(arrowstyle="->", color="goldenrod"))
    (x0, x1), _, (z0, z1) = phantom.caja.limites()
    ax.set(xlim=(x0 - 1, x1 + 1), ylim=(z1 + 1, z0 - 2), xlabel="x (cm)", ylabel="z, profundidad (cm)",
           title="Phantom (corte y = 0) y haz incidente")
    ax.set_aspect("equal")
    handles, labels = ax.get_legend_handles_labels()
    unicos = dict(zip(labels, handles))
    ax.legend(unicos.values(), unicos.keys(), loc="lower right", fontsize=8)
    return fig


def figura_trayectorias(resultado):
    fig, ax = plt.subplots(figsize=(6.5, 6))
    _dibujar_capas_xz(ax, resultado.phantom, etiquetas=False)
    vistos = set()
    for tray in resultado.trayectorias:
        p = np.array([t[:3] for t in tray])
        ax.plot(p[:, 0], p[:, 2], color="gray", lw=0.6, alpha=0.7)
        for x, _, z, _, evento in tray[1:]:
            if evento in COLOR_EVENTO:
                ax.plot(x, z, "o", ms=3.5, color=COLOR_EVENTO[evento],
                        label=evento if evento not in vistos else None)
                vistos.add(evento)
    (x0, x1), _, (z0, z1) = resultado.phantom.caja.limites()
    ax.set(xlim=(x0 - 0.5, x1 + 0.5), ylim=(z1 + 0.5, z0 - 0.5), xlabel="x (cm)", ylabel="z, profundidad (cm)",
           title=f"{len(resultado.trayectorias)} trayectorias (proyección x-z), "
                 f"{resultado.config.energia_kev:g} keV")
    ax.set_aspect("equal")
    ax.legend(loc="lower right", fontsize=8, title="interacción")
    return fig


def figura_perfil_z(resultado):
    z, d, s = resultado.perfil_z()
    fig, (ax, ax_r) = plt.subplots(2, 1, figsize=(7, 6.5), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    ax.errorbar(z, d, yerr=s, fmt="o-", ms=3, capsize=2, label="D(z) ± 1 error estándar")
    for plano in resultado.phantom.planos_z[1:-1]:
        ax.axvline(plano, color="gray", ls="--", lw=0.8)
        ax_r.axvline(plano, color="gray", ls="--", lw=0.8)
    ax.set(ylabel="D (Gy por fotón incidente)", yscale="log",
           title=f"Dosis en profundidad, {resultado.config.energia_kev:g} keV, N = {resultado.config.n_fotones}\n({NOTA_DOSIS})")
    ax.legend(fontsize=8)
    with np.errstate(divide="ignore", invalid="ignore"):
        ax_r.plot(z, 100 * s / d, "o-", ms=3, color="tab:red")
    ax_r.set(xlabel="z, profundidad (cm)", ylabel="incert. rel. (%)")
    for a in (ax, ax_r):
        a.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def _mapa(ax, fig, datos, bordes_a, bordes_b, titulo, etiqueta_barra, xlabel, ylabel, **kw):
    im = ax.pcolormesh(bordes_a, bordes_b, datos.T, shading="flat", **kw)
    fig.colorbar(im, ax=ax, label=etiqueta_barra)
    ax.set(title=titulo, xlabel=xlabel, ylabel=ylabel)
    ax.set_aspect("equal")


def figura_mapa_xy(resultado):
    d, s = resultado.mapa_xy()
    m = resultado.malla
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5))
    _mapa(a1, fig, d, m.bordes_x, m.bordes_y, f"D(x, y) promediada en z\n({NOTA_DOSIS})",
          "Gy por fotón incidente", "x (cm)", "y (cm)")
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.where(d > 0, 100 * s / d, np.nan)
    _mapa(a2, fig, rel, m.bordes_x, m.bordes_y, "Incertidumbre relativa de D(x, y)", "%", "x (cm)", "y (cm)",
          cmap="magma", vmin=0, vmax=min(np.nanmax(rel), 50) if np.isfinite(rel).any() else 1)
    fig.tight_layout()
    return fig


def figura_cortes_3d(resultado):
    """Distribución 3D mostrada como cortes centrales x-z (y = 0) e y-z (x = 0), en escala log."""
    from matplotlib.colors import LogNorm
    d, s = resultado.dosis_3d()
    m = resultado.malla
    nx, ny, _ = m.forma
    corte_xz, corte_yz = d[:, ny // 2, :], d[nx // 2, :, :]
    positivos = d[d > 0]
    norma = LogNorm(vmin=positivos.min(), vmax=positivos.max()) if positivos.size else None
    fig, axs = plt.subplots(1, 3, figsize=(16, 5))
    _mapa(axs[0], fig, corte_xz, m.bordes_x, m.bordes_z, f"D(x, z) en el vóxel central de y", "Gy por fotón",
          "x (cm)", "z (cm)", norm=norma)
    _mapa(axs[1], fig, corte_yz, m.bordes_y, m.bordes_z, f"D(y, z) en el vóxel central de x", "Gy por fotón",
          "y (cm)", "z (cm)", norm=norma)
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.where(corte_xz > 0, 100 * s[:, ny // 2, :] / corte_xz, np.nan)
    _mapa(axs[2], fig, rel, m.bordes_x, m.bordes_z, "Incertidumbre relativa, corte x-z", "%", "x (cm)", "z (cm)",
          cmap="magma", vmin=0, vmax=50)
    for ax in axs:
        ax.invert_yaxis()
    fig.suptitle(f"Dosis por vóxel ({NOTA_DOSIS})")
    fig.tight_layout()
    return fig


def figuras_simulacion(resultado, carpeta: Path) -> list[str]:
    figuras = {
        "phantom": figura_phantom(resultado.phantom, resultado.config.radio_haz_cm),
        "trayectorias": figura_trayectorias(resultado),
        "dosis_profundidad": figura_perfil_z(resultado),
        "dosis_xy": figura_mapa_xy(resultado),
        "dosis_cortes_3d": figura_cortes_3d(resultado),
    }
    for nombre, fig in figuras.items():
        guardar_figura(fig, carpeta, nombre)
    return list(figuras)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lx", type=float, default=10.0)
    parser.add_argument("--ly", type=float, default=10.0)
    parser.add_argument("--lz", type=float, default=10.0)
    parser.add_argument("--no-mostrar", action="store_true")
    args = parser.parse_args()

    caja = Caja(args.lx, args.ly, args.lz)
    for eje, (a, b) in zip("xyz", caja.limites()):
        print(f"{a:g} <= {eje} <= {b:g} cm")

    fig, clases = dibujar(caja)
    print()
    for p, c in zip(PUNTOS, clases):
        print(f"({p[0]:g}, {p[1]:g}, {p[2]:g}) -> {c}")

    CARPETA_FIGURAS.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(CARPETA_FIGURAS / f"geometria_caja.{ext}", dpi=200)

    if not args.no_mostrar:
        plt.show()


if __name__ == "__main__":
    main()
