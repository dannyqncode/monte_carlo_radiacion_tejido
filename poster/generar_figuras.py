"""Figuras del póster a partir de los resultados ya guardados del simulador.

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
        z, d, s = np.loadtxt(RAIZ / "resultados" / carpeta / "60keV_N1000000" / "perfil_z.csv",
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
    logo_blanco()
    print("Figuras en", SALIDA)
