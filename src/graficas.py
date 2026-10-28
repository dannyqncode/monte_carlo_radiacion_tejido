"""
Dibuja la caja y algunos puntos de ejemplo clasificados con geometria.py.

Uso (desde la carpeta raíz del proyecto):
    python src/graficas.py
    python src/graficas.py --lado-x 10 --lado-y 10 --lado-z 20

Guarda la figura en figuras/geometria_caja.png y .pdf.
"""

import argparse
from itertools import product
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from geometria import DENTRO, FRONTERA, FUERA, Caja, clasificar_puntos

# figuras/ está en la raíz del proyecto, un nivel por encima de src/.
CARPETA_FIGURAS = Path(__file__).resolve().parent.parent / "figuras"

# Puntos de ejemplo (cm), los mismos del recorrido numérico de la explicación.
PUNTOS_EJEMPLO_CM = np.array([
    [0.0, 0.0, 5.0],
    [3.0, -2.0, 7.5],
    [5.0, 0.0, 5.0],
    [0.0, 0.0, 0.0],
    [6.0, 1.0, 4.0],
    [0.0, 0.0, -2.0],
])

ESTILO = {DENTRO: ("tab:green", "o"), FRONTERA: ("tab:orange", "s"), FUERA: ("tab:red", "x")}


def aristas_de_la_caja(caja):
    """Devuelve las 12 aristas como pares de vértices (cada vértice es (x, y, z))."""
    (x0, x1), (y0, y1), (z0, z1) = caja.limites_cm()
    vertices = list(product((x0, x1), (y0, y1), (z0, z1)))
    # Dos vértices forman una arista si difieren exactamente en una coordenada.
    return [(a, b) for i, a in enumerate(vertices) for b in vertices[i + 1:]
            if sum(ai != bi for ai, bi in zip(a, b)) == 1]


def dibujar(caja):
    etiquetas = clasificar_puntos(caja, PUNTOS_EJEMPLO_CM)
    (x0, x1), (y0, y1), (z0, z1) = caja.limites_cm()

    fig = plt.figure(figsize=(15, 5.5))
    fig.subplots_adjust(left=0.01, right=0.98, bottom=0.12, top=0.86, wspace=0.35)

    # Vista 3D
    ax3d = fig.add_subplot(1, 3, 1, projection="3d")
    for a, b in aristas_de_la_caja(caja):
        ax3d.plot(*zip(a, b), color="tab:blue", lw=1.2)
    ax3d.set_xlabel("x (cm)")
    ax3d.set_ylabel("y (cm)")
    ax3d.set_zlabel("z (cm)")
    ax3d.set_box_aspect((caja.lado_x_cm, caja.lado_y_cm, caja.lado_z_cm))
    ax3d.set_title("Vista 3D")

    # Cortes 2D: plano x-z (en y = 0) y plano x-y (en z = L_z/2)
    ax_xz = fig.add_subplot(1, 3, 2)
    ax_xz.add_patch(plt.Rectangle((x0, z0), x1 - x0, z1 - z0, fill=False, color="tab:blue", lw=1.5))
    ax_xz.set_xlabel("x (cm)")
    ax_xz.set_ylabel("z, profundidad (cm)")
    ax_xz.set_title("Proyección x-z")

    ax_xy = fig.add_subplot(1, 3, 3)
    ax_xy.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, color="tab:blue", lw=1.5))
    ax_xy.set_xlabel("x (cm)")
    ax_xy.set_ylabel("y (cm)")
    ax_xy.set_title("Proyección x-y")

    # Puntos de ejemplo, coloreados según su clasificación
    for clase, (color, marcador) in ESTILO.items():
        sel = etiquetas == clase
        if not sel.any():
            continue
        p = PUNTOS_EJEMPLO_CM[sel]
        ax3d.scatter(p[:, 0], p[:, 1], p[:, 2], color=color, marker=marcador)
        ax_xz.scatter(p[:, 0], p[:, 2], color=color, marker=marcador, label=clase)
        ax_xy.scatter(p[:, 0], p[:, 1], color=color, marker=marcador)

    margen = 0.3 * max(caja.lado_x_cm, caja.lado_y_cm, caja.lado_z_cm)
    ax_xz.set_xlim(x0 - margen, x1 + margen)
    ax_xz.set_ylim(z1 + margen, z0 - margen)   # profundidad crece hacia abajo
    ax_xy.set_xlim(x0 - margen, x1 + margen)
    ax_xy.set_ylim(y0 - margen, y1 + margen)
    for ax in (ax_xz, ax_xy):
        ax.set_aspect("equal")
        ax.grid(True, alpha=0.3)
    ax_xz.legend(loc="lower right", fontsize=8)

    fig.suptitle(f"Caja {caja.lado_x_cm:g} × {caja.lado_y_cm:g} × {caja.lado_z_cm:g} cm "
                 "(geometría sin material asignado)")
    return fig, etiquetas


def main():
    parser = argparse.ArgumentParser(description="Visualiza la geometría inicial (caja).")
    parser.add_argument("--lado-x", type=float, default=10.0, help="lado en x (cm)")
    parser.add_argument("--lado-y", type=float, default=10.0, help="lado en y (cm)")
    parser.add_argument("--lado-z", type=float, default=10.0, help="lado en z, profundidad (cm)")
    parser.add_argument("--no-mostrar", action="store_true", help="solo guardar, no abrir ventana")
    args = parser.parse_args()

    caja = Caja(lado_x_cm=args.lado_x, lado_y_cm=args.lado_y, lado_z_cm=args.lado_z)
    print("Límites de la caja (cm):")
    for eje, (mn, mx) in zip("xyz", caja.limites_cm()):
        print(f"  {mn:g} <= {eje} <= {mx:g}")

    fig, etiquetas = dibujar(caja)
    print("\nPuntos de ejemplo:")
    for p, e in zip(PUNTOS_EJEMPLO_CM, etiquetas):
        print(f"  (x, y, z) = ({p[0]:5.1f}, {p[1]:5.1f}, {p[2]:5.1f}) cm  ->  {e}")

    CARPETA_FIGURAS.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        ruta = CARPETA_FIGURAS / f"geometria_caja.{ext}"
        fig.savefig(ruta, dpi=200)
        print(f"Figura guardada en {ruta}")

    if not args.no_mostrar:
        plt.show()


if __name__ == "__main__":
    main()
