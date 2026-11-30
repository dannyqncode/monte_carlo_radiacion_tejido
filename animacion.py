
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.animation import FuncAnimation, PillowWriter  # noqa: E402

from partes.muslo import CAPAS as CAPAS_MULTICAPA, LADO as LADO_MULTICAPA  # noqa: E402
from simulacion import ConfiguracionSimulacion, simular  # noqa: E402

NOMBRES = {"agua": "Agua", "adiposo": "Tejido adiposo", "musculo": "Músculo", "hueso_cortical": "Hueso cortical"}
CASOS = {**NOMBRES, "multicapa": "Phantom multicapa"}
FONDO_TEJIDO = {"agua": "#d6eaf8", "adiposo": "#fdebd0", "musculo": "#f5b7b1", "hueso_cortical": "#e5e7e9"}
COLOR_EVENTO = {"compton": "tab:blue", "rayleigh": "tab:green", "fotoelectrico": "tab:red"}
COLOR_FOTON = "#e2a229"      # dorado del póster
VELOCIDAD = 0.45             # cm por fotograma (solo visual)
SEPARACION = 2               # fotogramas entre la entrada de un fotón y el siguiente
PAUSA_FINAL = 25             # fotogramas quietos al final


PARTES = {}                  # partes del cuerpo por capas: nombre -> (capas, lado)


def registrar_parte(parte, titulo, capas, lado):
    PARTES[parte], CASOS[parte] = (capas, lado), titulo


def geometria(caso):
    """(capas, lado lateral, profundidad total) en cm."""
    if caso in PARTES:
        capas, lado = PARTES[caso]
        return capas, lado, sum(e for _, e in capas)
    capas, lado = (CAPAS_MULTICAPA, LADO_MULTICAPA) if caso == "multicapa" else ([(caso, 10.0)], 10.0)
    return capas, lado, sum(e for _, e in capas)


def preparar(trayectoria):
    """Puntos (x, y, z) y (x, z), longitud recorrida acumulada (3D), eventos y forma de terminar."""
    p = np.array([t[:3] for t in trayectoria])
    eventos = [t[4] for t in trayectoria]
    tramos = np.linalg.norm(np.diff(p, axis=0), axis=1)
    return {"xyz": p, "xz": p[:, [0, 2]], "s": np.concatenate([[0.0], np.cumsum(tramos)]),
            "E": np.array([t[3] for t in trayectoria]),  # energía del fotón al llegar a cada punto (keV)
            "eventos": eventos, "final": eventos[-1]}


def posicion(f, s, clave="xz"):
    """Punto tras recorrer s cm (en 'xz' o 'xyz'), y cuántos puntos de la trayectoria ya se pasaron."""
    s = min(s, f["s"][-1])
    i = int(np.searchsorted(f["s"], s, side="right"))
    if i >= len(f["s"]):
        return f[clave][-1], len(f["s"])
    a = (s - f["s"][i - 1]) / (f["s"][i] - f["s"][i - 1]) if f["s"][i] > f["s"][i - 1] else 1.0
    return f[clave][i - 1] + a * (f[clave][i] - f[clave][i - 1]), i


def trayectorias(material, n_fotones, energia_kev, semilla, capas=None, lado=None, **opciones):
    """Simula y devuelve las trayectorias preparadas, el fotograma de entrada de cada una y el total."""
    capas_caso, lado_caso, _ = geometria(material)
    capas, lado = capas or capas_caso, lado or lado_caso
    r = simular(ConfiguracionSimulacion(energia_kev=energia_kev, n_fotones=n_fotones, semilla=semilla, capas=capas,
                                        lado_x_cm=lado, lado_y_cm=lado, voxeles=(2, 2, 2), n_trayectorias=n_fotones,
                                        **opciones))
    fotones = [preparar(t) for t in r.trayectorias]
    inicio = [i * SEPARACION for i in range(len(fotones))]
    duracion = [int(np.ceil(f["s"][-1] / VELOCIDAD)) + 1 for f in fotones]
    n_frames = max(a + d for a, d in zip(inicio, duracion)) + PAUSA_FINAL
    return fotones, inicio, n_frames, r.terminaciones


def carpeta_salida(material):
    grupo = f"anatomia/{material}" if material in PARTES else "multicapa" if material == "multicapa" else f"materiales/{material}"
    destino = RAIZ / "figuras" / ("anatomia/muslo" if grupo == "multicapa" else grupo) / "animacion"
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def animar(material, n_fotones, energia_kev, semilla):
    fotones, inicio, n_frames, terminaciones = trayectorias(material, n_fotones, energia_kev, semilla)

    fig, ax = plt.subplots(figsize=(6.4, 7.2), dpi=90)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.88, bottom=0.21)
    capas, lado, prof = geometria(material)
    m, z0 = lado / 2, 0.0
    for tejido, e in capas:
        ax.add_patch(plt.Rectangle((-m, z0), lado, e, facecolor=FONDO_TEJIDO.get(tejido, "#e8e4da"), edgecolor="#52514e", lw=1.2))
        if len(capas) > 1:
            ax.text(m - 0.15, z0 + e / 2, NOMBRES.get(tejido, tejido), ha="right", va="center", fontsize=7.5, color="#52514e")
        z0 += e
    for x in (-0.9, 0, 0.9):
        ax.annotate("", xy=(x, -0.15), xytext=(x, -1.6), arrowprops=dict(arrowstyle="-|>", color=COLOR_FOTON, lw=2))
    ax.text(0, -1.9, f"haz de {energia_kev:g} keV", ha="center", va="bottom", fontsize=10, color="#52514e")
    ax.set(xlim=(-m - 1, m + 1), ylim=(prof + 0.8, -2.6), xlabel="x (cm)", ylabel="z, profundidad (cm)")
    ax.set_aspect("equal")
    fig.suptitle(f"{CASOS[material]}: {n_fotones} fotones simulados", fontsize=14, fontweight="bold")
    ax.set_title("Trayectorias reales del simulador, proyección x-z", fontsize=10, color="#52514e")
    for evento, color in COLOR_EVENTO.items():
        ax.plot([], [], "o", color=color, ms=6, label=evento.capitalize().replace("Fotoelectrico", "Fotoeléctrico"))
    ax.plot([], [], "x", color="#52514e", ms=6, label="Escape")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.17), ncol=4, fontsize=9, frameon=False)
    fig.text(0.5, 0.025, f"Un fotón puede salir por las caras y = ±{m:g} cm y parecer que se detiene dentro.",
             ha="center", fontsize=8, color="#52514e")
    contador = ax.text(-m - 0.9, prof + 0.65, "", fontsize=10, va="bottom", color="#0b0b0b")

    lineas = [ax.plot([], [], "-", color="#52514e", lw=0.9, alpha=0.75)[0] for _ in fotones]
    cabezas = [ax.plot([], [], "o", color=COLOR_FOTON, ms=5, mec="white", mew=0.6, zorder=5)[0] for _ in fotones]
    marcas = {e: ax.plot([], [], "o", color=c, ms=5, zorder=4)[0] for e, c in COLOR_EVENTO.items()}
    escapes = ax.plot([], [], "x", color="#52514e", ms=6, zorder=4)[0]

    def dibujar(frame):
        puntos = {e: [] for e in COLOR_EVENTO}
        salidas, absorbidos, escapados = [], 0, 0
        for f, t0, linea, cabeza in zip(fotones, inicio, lineas, cabezas):
            if frame < t0:
                continue
            s = (frame - t0) * VELOCIDAD
            pos, pasados = posicion(f, s)
            camino = np.vstack([f["xz"][:pasados], pos]) if pasados < len(f["xz"]) else f["xz"]
            linea.set_data(camino[:, 0], camino[:, 1])
            for (x, z), evento in zip(f["xz"][1:pasados], f["eventos"][1:pasados]):
                if evento in puntos:
                    puntos[evento].append((x, z))
            terminado = s >= f["s"][-1]
            cabeza.set_data([] if terminado else [pos[0]], [] if terminado else [pos[1]])
            if terminado:
                if f["final"] == "escapado":
                    escapados += 1
                    salidas.append(f["xz"][-1])
                elif f["final"] == "absorbido":
                    absorbidos += 1
        for evento, marca in marcas.items():
            xy = np.array(puntos[evento]).reshape(-1, 2)
            marca.set_data(xy[:, 0], xy[:, 1])
        xy = np.array(salidas).reshape(-1, 2)
        escapes.set_data(xy[:, 0], xy[:, 1])
        contador.set_text(f"Absorbidos: {absorbidos}    Escapados: {escapados}")
        return []

    ruta = carpeta_salida(material) / "animacion.gif"
    FuncAnimation(fig, dibujar, frames=n_frames).save(ruta, writer=PillowWriter(fps=15))
    plt.close(fig)
    return ruta, n_frames, terminaciones


def animar_3d(material, n_fotones, energia_kev, semilla):
    """Misma animación en perspectiva, con la cámara girando 360° alrededor del bloque."""
    fotones, inicio, n_frames, terminaciones = trayectorias(material, n_fotones, energia_kev, semilla)
    capas, lado, prof = geometria(material)
    m = lado / 2
    altura = lambda z: prof - z  # noqa: E731  (la cara de entrada, z = 0, queda arriba)

    fig = plt.figure(figsize=(7, 7.4), dpi=90)
    ax = fig.add_axes([0.0, 0.1, 1.0, 0.8], projection="3d")
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    # bloque de tejido: caras translúcidas y aristas
    caras = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    z0 = 0.0
    for tejido, e in capas:
        v = np.array([[x, y, h] for x in (-m, m) for y in (-m, m) for h in (prof - z0 - e, prof - z0)])
        ax.add_collection3d(Poly3DCollection([v[c] for c in caras], facecolor=FONDO_TEJIDO.get(tejido, "#e8e4da"),
                                             edgecolor="#52514e", linewidths=0.8,
                                             alpha=0.18 if len(capas) == 1 else 0.09, zorder=1))
        z0 += e
    ax.computed_zorder = len(capas) == 1  # con varias capas, los fotones siempre por encima
    for x in (-0.9, 0, 0.9):
        ax.plot([x, x], [0, 0], [prof + 3, prof + 0.2], color=COLOR_FOTON, lw=2.2)
        ax.plot([x], [0], [prof + 0.4], "v", color=COLOR_FOTON, ms=7)

    ax.set(xlim=(-m - 1, m + 1), ylim=(-m - 1, m + 1), zlim=(0, prof + 3), xlabel="x (cm)", ylabel="y (cm)")
    ax.set_zlabel("z, profundidad (cm)")
    marcas_z = np.arange(0, prof + 1e-9, 2 if prof <= 10 else 4)
    ax.set_zticks(prof - marcas_z, labels=[f"{p:g}" for p in marcas_z])
    ax.set_box_aspect((lado + 2, lado + 2, prof + 3))
    ax.grid(False)  # sin cuadrícula ni paredes grises: el bloque de tejido es la referencia
    for eje in (ax.xaxis, ax.yaxis, ax.zaxis):
        eje.set_pane_color((1, 1, 1, 0))
    fig.suptitle(f"{CASOS[material]}: {n_fotones} fotones simulados (3D)", fontsize=14, fontweight="bold", y=0.97)
    fig.text(0.5, 0.915, f"Trayectorias reales del simulador · haz de {energia_kev:g} keV",
             ha="center", fontsize=10, color="#52514e")
    proxies = [plt.Line2D([], [], ls="", marker="o", color=c, ms=6) for c in COLOR_EVENTO.values()]
    proxies.append(plt.Line2D([], [], ls="", marker="x", color="#52514e", ms=6))
    fig.legend(proxies, ["Compton", "Rayleigh", "Fotoeléctrico", "Escape"], loc="lower center",
               bbox_to_anchor=(0.5, 0.04), ncol=4, fontsize=9, frameon=False)
    contador = fig.text(0.5, 0.015, "", ha="center", fontsize=11, color="#0b0b0b")

    lineas = [ax.plot([], [], [], "-", color="#52514e", lw=0.9, alpha=0.8)[0] for _ in fotones]
    cabezas = [ax.plot([], [], [], "o", color=COLOR_FOTON, ms=5, mec="white", mew=0.6)[0] for _ in fotones]
    marcas = {e: ax.plot([], [], [], "o", color=c, ms=4.5)[0] for e, c in COLOR_EVENTO.items()}
    escapes = ax.plot([], [], [], "x", color="#52514e", ms=6)[0]

    def dibujar(frame):
        puntos = {e: [] for e in COLOR_EVENTO}
        salidas, absorbidos, escapados = [], 0, 0
        for f, t0, linea, cabeza in zip(fotones, inicio, lineas, cabezas):
            if frame < t0:
                continue
            s = (frame - t0) * VELOCIDAD
            pos, pasados = posicion(f, s, "xyz")
            camino = np.vstack([f["xyz"][:pasados], pos]) if pasados < len(f["xyz"]) else f["xyz"]
            linea.set_data_3d(camino[:, 0], camino[:, 1], altura(camino[:, 2]))
            for p, evento in zip(f["xyz"][1:pasados], f["eventos"][1:pasados]):
                if evento in puntos:
                    puntos[evento].append(p)
            terminado = s >= f["s"][-1]
            cabeza.set_data_3d(*(([], [], []) if terminado else ([pos[0]], [pos[1]], [altura(pos[2])])))
            if terminado:
                if f["final"] == "escapado":
                    escapados += 1
                    salidas.append(f["xyz"][-1])
                elif f["final"] == "absorbido":
                    absorbidos += 1
        for evento, marca in marcas.items():
            p = np.array(puntos[evento]).reshape(-1, 3)
            marca.set_data_3d(p[:, 0], p[:, 1], altura(p[:, 2]))
        p = np.array(salidas).reshape(-1, 3)
        escapes.set_data_3d(p[:, 0], p[:, 1], altura(p[:, 2]))
        ax.view_init(elev=22, azim=-60 + 360 * frame / n_frames)
        contador.set_text(f"Absorbidos: {absorbidos}    Escapados: {escapados}")
        return []

    ruta = carpeta_salida(material) / "animacion_3d.gif"
    FuncAnimation(fig, dibujar, frames=n_frames).save(ruta, writer=PillowWriter(fps=15))
    plt.close(fig)
    return ruta, n_frames, terminaciones


def main():
    p = argparse.ArgumentParser(description="GIF de trayectorias de fotones simuladas.")
    p.add_argument("--materiales", nargs="+", default=list(CASOS), choices=list(CASOS))
    p.add_argument("--vista", choices=("2d", "3d", "ambas"), default="ambas")
    p.add_argument("--fotones", type=int, default=None, help="por defecto: 40 en 2D y 30 en 3D")
    p.add_argument("--energia", type=float, default=60.0)
    p.add_argument("--semilla", type=int, default=12345)
    args = p.parse_args()
    vistas = {"2d": [("2d", animar)], "3d": [("3d", animar_3d)],
              "ambas": [("2d", animar), ("3d", animar_3d)]}[args.vista]
    for material in args.materiales:
        for nombre, funcion in vistas:
            n = args.fotones or (40 if nombre == "2d" else 30)
            ruta, n_frames, term = funcion(material, n, args.energia, args.semilla)
            print(f"{material} ({nombre}): {ruta.relative_to(RAIZ)} ({n_frames} fotogramas; "
                  f"absorbidos {term['absorbido']}, escapados {term['escapado']})")


if __name__ == "__main__":
    main()
