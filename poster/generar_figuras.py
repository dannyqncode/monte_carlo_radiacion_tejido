"""Figuras del póster 2 a partir de los resultados ya guardados del simulador.

No modifica el simulador. Solo la figura de Klein-Nishina vuelve a muestrear
ángulos (con las funciones del simulador y semilla fija), igual que --validar.

Uso, desde la carpeta raíz del proyecto:  python poster/generar_figuras.py
"""

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = Path(__file__).resolve().parent / "figuras"
sys.path.insert(0, str(RAIZ / "src"))

from interacciones import klein_nishina_relativa, muestrear_cos_compton  # noqa: E402

# Tejidos: orden fijo -> colores 1-4 de la paleta categórica de referencia (modo claro)
TEJIDOS = [
    ("agua", "Agua", "#2a78d6"),
    ("adiposo", "Adiposo", "#eb6834"),
    ("musculo", "Músculo", "#1baf7a"),
    ("hueso_cortical", "Hueso cortical", "#eda100"),
]
# Energías: magnitud ordenada -> una sola tonalidad (azul), de clara a oscura
AZULES = ["#6da7ec", "#3987e5", "#1c5cab", "#0d366b"]
TINTA = "#0b0b0b"
TINTA_SECUNDARIA = "#52514e"
REJILLA = "#e4e3df"


def estilo(ax, fuente=17):
    ax.tick_params(labelsize=fuente - 2, colors=TINTA_SECUNDARIA)
    ax.grid(True, which="major", color=REJILLA, linewidth=0.8)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(TINTA_SECUNDARIA)


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(SALIDA / f"{nombre}.png", dpi=300)
    plt.close(fig)


def leer(nombre):
    with open(RAIZ / "resultados" / "validacion" / nombre, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def separar_etiquetas(log_y, separacion):
    """Mueve las posiciones (en log10) lo mínimo para que queden a 'separacion' décadas entre sí."""
    orden = np.argsort(log_y)
    pos = np.array(log_y, dtype=float)
    for a, b in zip(orden[:-1], orden[1:]):
        if pos[b] - pos[a] < separacion:
            pos[b] = pos[a] + separacion
    centro = np.mean(log_y) - np.mean(pos)
    return pos + centro if centro < 0 else pos


def figura_dz_tejidos():
    fig, ax = plt.subplots(figsize=(9, 6))
    finales = []
    for carpeta, nombre, color in TEJIDOS:
        z, d, s = np.loadtxt(RAIZ / "resultados" / "materiales" / carpeta / "60keV_N1000000" / "perfil_z.csv",
                             delimiter=",", skiprows=1, unpack=True)
        ax.fill_between(z, d - s, d + s, color=color, alpha=0.25, linewidth=0)
        ax.plot(z, d, color=color, linewidth=2.2, label=nombre)
        ax.plot(z[-1], d[-1], "o", color=color, markersize=8, markeredgecolor="white", markeredgewidth=1.5)
        finales.append((nombre, z[-1], d[-1]))
    pos = separar_etiquetas([np.log10(d) for _, _, d in finales], separacion=0.09)
    for (nombre, z_fin, d_fin), y_log in zip(finales, pos):
        y = 10 ** y_log
        ax.plot([z_fin + 0.15, z_fin + 0.45], [d_fin, y], color=TINTA_SECUNDARIA, linewidth=0.8)
        ax.text(z_fin + 0.55, y, nombre, va="center", fontsize=16, color=TINTA)
    ax.set_yscale("log")
    ax.set_xlim(0, 12.6)
    ax.set_xticks(range(0, 11, 2))
    ax.set_xlabel("Profundidad z (cm)", fontsize=17, color=TINTA)
    ax.set_ylabel("D(z) (Gy por fotón incidente)", fontsize=17, color=TINTA)
    estilo(ax)
    ax.legend(loc="lower left", fontsize=15, frameon=False)
    ax.text(0.99, 0.99, "60 keV · 10⁶ fotones por tejido · banda: ±1 error estándar",
            transform=ax.transAxes, ha="right", va="top", fontsize=13, color=TINTA_SECUNDARIA)
    guardar(fig, "dz_tejidos")


def figura_beer_lambert():
    filas = [f for f in leer("beer_lambert.csv") if f["z_cm"][0].isdigit()]
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    for color, e in zip(AZULES, ("20", "60", "100", "300")):
        sel = [f for f in filas if f["energia_kev"] == e]
        z = [float(f["z_cm"]) for f in sel]
        ax.plot(z, [float(f["beer_lambert"]) for f in sel], "-", color=color, linewidth=2)
        ax.plot(z, [float(f["simulado"]) for f in sel], "o", color=color, markersize=6,
                markeredgecolor="white", markeredgewidth=0.8, label=f"{e} keV")
    ax.set_yscale("log")
    ax.set_xlabel("z (cm)", fontsize=17, color=TINTA)
    ax.set_ylabel("Primarios sin colisión", fontsize=17, color=TINTA)
    estilo(ax)
    ax.legend(fontsize=14, frameon=False, loc="lower left", title="puntos: MC · línea: e$^{-\\mu z}$",
              title_fontsize=13)
    guardar(fig, "bl_poster")


def figura_klein_nishina(n=100_000, semilla=103):
    rng = np.random.default_rng(semilla)
    bordes = np.linspace(-1, 1, 21)
    centros = (bordes[:-1] + bordes[1:]) / 2
    x = np.linspace(-1, 1, 401)
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    for color, e in zip(AZULES[::-1][:3][::-1], (20, 100, 300)):
        muestras = np.array([muestrear_cos_compton(e, rng) for _ in range(n)])
        hist, _ = np.histogram(muestras, bordes, density=True)
        f = np.array([klein_nishina_relativa(e, m) for m in x])
        ax.plot(x, f / np.trapezoid(f, x), "-", color=color, linewidth=2)
        ax.plot(centros, hist, "o", color=color, markersize=6, markeredgecolor="white",
                markeredgewidth=0.8, label=f"{e} keV")
    ax.set_xlabel("cos θ", fontsize=17, color=TINTA)
    ax.set_ylabel("Densidad de probabilidad", fontsize=17, color=TINTA)
    estilo(ax)
    ax.legend(fontsize=14, frameon=False, loc="upper center", title="puntos: MC · línea: teoría",
              title_fontsize=13)
    guardar(fig, "kn_poster")


def figura_mu_en():
    filas = leer("mu_en_agua.csv")
    e = [float(f["energia_kev"]) for f in filas]
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    ax.plot(e, [float(f["modelo_mu_tr_rho"]) for f in filas], "-", color="#2a78d6", linewidth=2, label="modelo")
    ax.plot(e, [float(f["nist_mu_en_rho"]) for f in filas], "o", color=TINTA, markersize=6,
            markeredgecolor="white", markeredgewidth=0.8, label="NIST")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("E (keV)", fontsize=17, color=TINTA)
    ax.set_ylabel("μ$_{en}$/ρ (cm²/g), agua", fontsize=17, color=TINTA)
    estilo(ax)
    ax.legend(fontsize=14, frameon=False)
    guardar(fig, "muen_poster")


def figura_convergencia():
    filas = leer("convergencia.csv")
    n = np.array([float(f["n_fotones"]) for f in filas])
    rel = 100 * np.array([float(f["incertidumbre_relativa"]) for f in filas])
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    ax.loglog(n, rel[-1] * np.sqrt(n[-1] / n), "--", color=TINTA_SECUNDARIA, linewidth=1.5, label="∝ 1/√N")
    ax.loglog(n, rel, "o", color="#2a78d6", markersize=7, markeredgecolor="white", markeredgewidth=0.8,
              label="simulación")
    ax.set_xlabel("N (fotones)", fontsize=17, color=TINTA)
    ax.set_ylabel("Incertidumbre relativa (%)", fontsize=17, color=TINTA)
    estilo(ax)
    ax.legend(fontsize=14, frameon=False)
    guardar(fig, "conv_poster")


def figura_trayectorias_3d(materiales=(("agua", "Agua"), ("hueso_cortical", "Hueso cortical")), n_fotones=30):
    """Trayectorias 3D reales (las mismas de animacion.py) de dos tejidos, lado a lado."""
    sys.path.insert(0, str(RAIZ))
    from animacion import trayectorias
    color_evento = {"compton": "#1f77b4", "rayleigh": "#2ca02c", "fotoelectrico": "#d62728"}
    v = np.array([[x, y, z] for x in (-5, 5) for y in (-5, 5) for z in (0, 10)], dtype=float)
    aristas = [(a, b) for a in range(8) for b in range(a + 1, 8) if np.sum(v[a] != v[b]) == 1]

    fig = plt.figure(figsize=(10, 5.6))
    for n, (material, nombre) in enumerate(materiales):
        fotones, _, _, term = trayectorias(material, n_fotones, 60.0, 12345)
        ax = fig.add_subplot(1, 2, n + 1, projection="3d")
        for a, b in aristas:
            ax.plot(*[[v[a][e], v[b][e]] if e < 2 else [10 - v[a][e], 10 - v[b][e]] for e in range(3)],
                    color=TINTA_SECUNDARIA, lw=0.8)
        for x in (-0.9, 0, 0.9):
            ax.plot([x, x], [0, 0], [13, 10.2], color="#e2a229", lw=2.2)
        for f in fotones:
            p = f["xyz"]
            ax.plot(p[:, 0], p[:, 1], 10 - p[:, 2], color=TINTA_SECUNDARIA, lw=0.7, alpha=0.8)
            for punto, evento in zip(p[1:], f["eventos"][1:]):
                if evento in color_evento:
                    ax.plot(punto[0], punto[1], 10 - punto[2], "o", color=color_evento[evento], ms=3.5)
            if f["final"] == "escapado":
                ax.plot(p[-1, 0], p[-1, 1], 10 - p[-1, 2], "x", color=TINTA_SECUNDARIA, ms=4.5)
        ax.set(xlim=(-6, 6), ylim=(-6, 6), zlim=(0, 12.6))
        ax.set_zticks([10, 5, 0], labels=["0", "5", "10"])
        ax.set_xticks([-5, 0, 5])
        ax.set_yticks([-5, 0, 5])
        ax.set_xlabel("x (cm)", fontsize=12, labelpad=2)
        ax.set_ylabel("y (cm)", fontsize=12, labelpad=2)
        ax.set_zlabel("z (cm)", fontsize=12, labelpad=0)
        ax.tick_params(labelsize=10, pad=0)
        ax.set_box_aspect((12, 12, 13))
        ax.view_init(elev=18, azim=-62)
        ax.grid(False)
        for eje in (ax.xaxis, ax.yaxis, ax.zaxis):
            eje.set_pane_color((1, 1, 1, 0))
        fig.text(0.25 + 0.5 * n, 0.95, nombre, ha="center", fontsize=17, fontweight="bold", color=TINTA)
        fig.text(0.25 + 0.5 * n, 0.895, f"absorbidos {term['absorbido']} · escapados {term['escapado']} "
                 f"(de {n_fotones})", ha="center", fontsize=14, color=TINTA_SECUNDARIA)
    marcas = [plt.Line2D([], [], ls="", marker="o", color=c, ms=7) for c in color_evento.values()]
    marcas.append(plt.Line2D([], [], ls="", marker="x", color=TINTA_SECUNDARIA, ms=7))
    fig.legend(marcas, ["Compton", "Rayleigh", "Fotoeléctrico", "Escape"], loc="lower center", ncol=4,
               fontsize=14, frameon=False)
    fig.subplots_adjust(left=0.0, right=1.0, top=1.0, bottom=0.06, wspace=0.0)
    fig.savefig(SALIDA / "trayectorias_3d.png", dpi=300, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def logo_blanco():
    """Escudo y nombre de la universidad (parte izquierda del logo) en blanco sobre fondo transparente."""
    gris = np.array(Image.open(RAIZ / "informe" / "logo" / "logo.png").convert("L"))[:, :455]
    alfa = np.clip((235 - gris.astype(float)) * 255 / 175, 0, 255).astype(np.uint8)
    filas, columnas = np.nonzero(alfa > 20)
    alfa = alfa[filas.min():filas.max() + 1, columnas.min():columnas.max() + 1]
    rgba = np.dstack([np.full_like(alfa, 255)] * 3 + [alfa])
    Image.fromarray(rgba, "RGBA").save(SALIDA / "logo_blanco.png")


if __name__ == "__main__":
    SALIDA.mkdir(exist_ok=True)
    figura_dz_tejidos()
    figura_beer_lambert()
    figura_klein_nishina()
    figura_mu_en()
    figura_convergencia()
    figura_trayectorias_3d()
    logo_blanco()
    print("Figuras en", SALIDA)
