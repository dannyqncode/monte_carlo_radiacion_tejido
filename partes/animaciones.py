"""Animaciones de una parte del cuerpo: GIF 2D, GIF 3D y visor HTML en figuras/anatomia/<parte>/animacion/.

generar_capas sirve para las partes hechas de capas y generar_voxeles para las de vóxeles.
Solo se generan si faltan, o si se pide --animar o --recalcular.
"""

import json
import sys

from partes.comun import GRIS, RAIZ

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter

from materiales import cargar_material
from woodcock import TallyVoxel, Transporte

if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

SEMILLA, N_FOTONES, N_DETALLE = 12345, 60, 40
ETIQUETA = {"compton": "Compton", "rayleigh": "Rayleigh", "fotoelectrico": "Fotoeléctrico"}


class EscritorGif(PillowWriter):
    """PillowWriter con una paleta fija que conserva los colores de los eventos aunque ocupen pocos píxeles."""

    def finish(self):
        base = self._frames[len(self._frames) // 2].convert("RGB").quantize(240)
        paleta = (base.getpalette() + [0] * 768)[:720]
        for c in ("#1f77b4", "#2ca02c", "#d62728", "#e2a229", "#4aa3ff", "#4cd964", "#ff4d4d", "#4fc3f7"):
            paleta += [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        base.putpalette((paleta + [255] * 768)[:768])
        self._frames = [f.convert("RGB").quantize(palette=base, dither=0) for f in self._frames]
        super().finish()


def carpeta(parte):
    destino = RAIZ / "figuras" / "anatomia" / parte / "animacion"
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def pendiente(ruta):
    return not ruta.exists() or "--animar" in sys.argv or "--recalcular" in sys.argv


def generar_capas(parte, titulo, capas, lado, energia=60.0):
    import animacion
    import visor_3d
    animacion.registrar_parte(parte, titulo, capas, lado)
    d = carpeta(parte)
    if pendiente(d / "animacion.gif"):
        animacion.animar(parte, 40, energia, SEMILLA)
    if pendiente(d / "animacion_3d.gif"):
        animacion.animar_3d(parte, 30, energia, SEMILLA)
    if pendiente(d / "visor_3d.html"):
        fig, script = visor_3d.construir([parte], 30, energia, SEMILLA)
        r, prof = lado / 2 + 1, sum(e for _, e in capas)
        fig.update_scenes(xaxis_range=[-r, r], yaxis_range=[-r, r], zaxis_range=[prof + 0.5, -3.5],
                          aspectratio=dict(x=1, y=1, z=0.986 * (prof + 4) / (lado + 2)))
        escribir_html(fig, script, d / "visor_3d.html")


def escribir_html(fig, script, ruta):
    fig.write_html(ruta, include_plotlyjs=True, post_script=script.replace("Material:", "Caso:"),
                   config=dict(displaylogo=False, scrollZoom=True))


# --- geometría de vóxeles
def unidades_hounsfield(ph, energia=70.0):
    mu = lambda m: sum(m.coeficientes_lineales(energia))  # noqa: E731
    agua, aire = mu(cargar_material("agua")), mu(cargar_material("aire"))
    return (1000 * (np.array([mu(m) for m in ph.materiales]) - agua) / (agua - aire))[ph.indices]


def superficie(mascara, tam, origen, suavizado=12):
    """Malla triangular de las caras entre vóxeles dentro y fuera, suavizada (Laplace)."""
    from scipy import sparse
    m = np.pad(mascara, 1)
    n0, n1, n2 = (s + 1 for s in m.shape)
    vid = lambda a, b, c: (a * n1 + b) * n2 + c  # noqa: E731
    quads = []
    for eje in range(3):
        d = np.diff(m.astype(np.int8), axis=eje)
        for signo in (-1, 1):
            p = np.argwhere(d == signo)
            if not len(p):
                continue
            p[:, eje] += 1
            u, v = [(eje + 1) % 3, (eje + 2) % 3]
            e_u, e_v = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]
            esquinas = [p, p + e_u, p + e_u + e_v, p + e_v]
            if signo == 1:          # dentro -> fuera hacia -eje: invertir el orden
                esquinas = esquinas[::-1]
            quads.append(np.stack([vid(*q.T) for q in esquinas], axis=1))
    q = np.concatenate(quads)
    ids, inv = np.unique(q, return_inverse=True)
    q = inv.reshape(q.shape)
    tri = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    a = ids // (n1 * n2)
    b = (ids // n2) % n1
    c = ids % n2
    v = (np.stack([a, b, c], axis=1) - 1) * tam + np.asarray(origen)
    filas = np.concatenate([tri[:, 0], tri[:, 1], tri[:, 2], tri[:, 1], tri[:, 2], tri[:, 0]])
    cols = np.concatenate([tri[:, 1], tri[:, 2], tri[:, 0], tri[:, 0], tri[:, 1], tri[:, 2]])
    adj = sparse.coo_matrix((np.ones(len(filas)), (filas, cols)), shape=(len(v), len(v))).tocsr()
    adj.data[:] = 1
    grado = np.asarray(adj.sum(axis=1)).ravel()
    for _ in range(suavizado):
        v = 0.5 * v + 0.5 * (adj @ v) / grado[:, None]
    return v, tri


# --- trayectorias -----------------------------------------------------------------------
def simular_recorridos(ph, haz, n, filtro=None, maximo=300_000):
    """Recorridos de n fotones que entran en el volumen (y cumplen el filtro), y cuántos se emitieron.

    Se ordenan por el ángulo del foco, para que en la animación el tubo gire de forma continua.
    """
    tr, ta, rng = Transporte(ph), TallyVoxel(ph, mapa=False), np.random.default_rng(SEMILLA)
    elegidos, emitidos = [], 0
    while len(elegidos) < n and emitidos < maximo:
        r, u = haz.emitir(rng)
        recorrido = []
        tr.foton(haz.energia_kev, r, u, rng, ta, recorrido)
        emitidos += 1
        if recorrido and (filtro is None or filtro(recorrido)):
            elegidos.append((np.arctan2(r[0], r[1]) % (2 * np.pi), recorrido))
    elegidos.sort(key=lambda e: e[0])
    return elegidos, emitidos


def preparar_fotones(elegidos):
    from animacion import PAUSA_FINAL, SEPARACION, VELOCIDAD, preparar
    fotones = []
    for angulo, recorrido in elegidos:
        f = preparar(recorrido)
        f["final"] = "escapado" if recorrido[-1][4] == "escapado" else "absorbido"
        f["angulo"], f["xy"] = angulo, f["xyz"][:, :2]
        fotones.append(f)
    inicio = [i * SEPARACION for i in range(len(fotones))]
    fin = max(t + int(np.ceil(f["s"][-1] / VELOCIDAD)) + 1 for f, t in zip(fotones, inicio))
    return fotones, inicio, fin + PAUSA_FINAL


def estado(fotones, inicio, frame, clave):
    """Caminos, fotones en vuelo, eventos y escapes en un fotograma, y el texto del contador."""
    from animacion import VELOCIDAD, posicion
    caminos, vuelo, salidas, puntos, absorbidos = [], [], [], {e: [] for e in ETIQUETA}, 0
    for f, t0 in zip(fotones, inicio):
        if frame < t0:
            caminos.append(f[clave][:0])
            continue
        s = (frame - t0) * VELOCIDAD
        pos, pasados = posicion(f, s, clave)
        caminos.append(np.vstack([f[clave][:pasados], pos]))
        for p, e in zip(f[clave][1:pasados], f["eventos"][1:pasados]):
            if e in puntos:
                puntos[e].append(p)
        if s < f["s"][-1]:
            vuelo.append(pos)
        elif f["final"] == "escapado":
            salidas.append(f[clave][-1])
        else:
            absorbidos += 1
    return caminos, vuelo, salidas, puntos, f"Absorbidos: {absorbidos}    Escapados: {len(salidas)}"


# --- GIF 2D sobre el corte axial ------------------------------------------------------------
def gif_2d(ph, fotones, inicio, n_frames, ruta, titulo, subtitulo, z_corte, xlim=None, ylim=None, tubo=True, nombres=()):
    from animacion import COLOR_FOTON
    color_evento = {"compton": "#4aa3ff", "rayleigh": "#4cd964", "fotoelectrico": "#ff4d4d"}
    _, _, z = ph.centros()
    img = unidades_hounsfield(ph)[:, :, int(np.argmin(abs(z - z_corte)))].T
    (x0, y0, _), (x1, y1, _) = ph.minimos, ph.maximos
    fig, ax = plt.subplots(figsize=(6.8, 7.6), dpi=90)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.12)
    ax.set_facecolor("black")
    ax.imshow(img, origin="lower", cmap="gray", extent=[x0, x1, y0, y1], vmin=-160, vmax=240)
    margen = 4.0 if tubo else 0.0
    ax.set(xlim=xlim or (x0 - margen, x1 + margen), ylim=ylim or (y0 - margen, y1 + margen), xticks=[], yticks=[])
    ax.set_aspect("equal")
    fig.suptitle(titulo, fontsize=14, fontweight="bold")
    ax.set_title(subtitulo, fontsize=9, color=GRIS)
    for texto, xy, xyt in nombres:
        ax.annotate(texto, xy, xyt, color="#f5c242", fontsize=11, zorder=7,
                    arrowprops=dict(color="#f5c242", arrowstyle="-", lw=1))
    for e, c in color_evento.items():
        ax.plot([], [], "o", color=c, ms=6, label=ETIQUETA[e])
    ax.plot([], [], "x", color=GRIS, ms=6, label="Escape")
    if tubo:
        ax.plot([], [], "s", color="#4fc3f7", ms=8, label="Tubo (esquema)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.005), ncol=5, fontsize=8.5, frameon=False)
    contador = fig.text(0.5, 0.02, "", ha="center", fontsize=10)
    lineas = [ax.plot([], [], "-", color="#f0d9a0", lw=0.8, alpha=0.6)[0] for _ in fotones]
    cabezas = ax.plot([], [], "o", color=COLOR_FOTON, ms=5, mec="white", mew=0.6, zorder=5)[0]
    marcas = {e: ax.plot([], [], "o", color=c, ms=4.5, zorder=4)[0] for e, c in color_evento.items()}
    escapes = ax.plot([], [], "x", color="#cccccc", ms=5, zorder=4)[0]
    marca_tubo = ax.plot([], [], "s", color="#4fc3f7", ms=13, zorder=6)[0]
    radio = max(x1, y1) + 1.8

    def dibujar(frame):
        caminos, vuelo, salidas, puntos, texto = estado(fotones, inicio, frame, "xy")
        for linea, c in zip(lineas, caminos):
            linea.set_data(c[:, 0], c[:, 1])
        for m, p in ((cabezas, vuelo), (escapes, salidas), *((marcas[e], puntos[e]) for e in marcas)):
            m.set_data(*np.array(p).reshape(-1, 2).T)
        if tubo:
            a = fotones[int(np.searchsorted(inicio, frame, side="right")) - 1]["angulo"]
            marca_tubo.set_data([radio * np.sin(a)], [radio * np.cos(a)])
        contador.set_text(texto)
        return []

    FuncAnimation(fig, dibujar, frames=n_frames).save(ruta, writer=EscritorGif(fps=15))
    plt.close(fig)


# --- GIF 3D ----------------------------------------------------------------------------------
def mallas(ph, capas, paso):
    """Superficie de cada capa; las estructuras pequeñas se dejan a resolución completa."""
    t0, salida = ph.tamano_cm[0], []
    for nombre, m, color, opacidad in capas:
        p = 1 if m.sum() < 20_000 else paso
        v, tri = superficie(m[::p, ::p, ::p], t0 * p, ph.minimos + t0 / 2 - t0 * p / 2, 2 if p == 1 else 8)
        salida.append((nombre, v, tri, color, opacidad))
    return salida


def gif_3d(ph, fotones, inicio, n_frames, capas, ruta, titulo, subtitulo, cada=2):
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    from animacion import COLOR_EVENTO, COLOR_FOTON
    fig = plt.figure(figsize=(7, 7.4), dpi=80)
    ax = fig.add_axes([0.0, 0.08, 1.0, 0.82], projection="3d")
    ax.computed_zorder = False
    for nombre, v, tri, color, op in mallas(ph, capas, 7):
        ax.add_collection3d(Poly3DCollection(v[tri], facecolor=color, edgecolor="none", alpha=0.35 * op, zorder=1))
    lo, hi = ph.minimos, ph.maximos
    ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), zlim=(lo[2], hi[2]))
    ax.set_box_aspect(tuple(hi - lo), zoom=1.25)
    ax.set_axis_off()
    fig.suptitle(titulo, fontsize=14, fontweight="bold", y=0.97)
    fig.text(0.5, 0.915, subtitulo, ha="center", fontsize=9, color=GRIS)
    proxies = [plt.Line2D([], [], ls="", marker="o", color=c, ms=6) for c in COLOR_EVENTO.values()]
    proxies.append(plt.Line2D([], [], ls="", marker="x", color=GRIS, ms=6))
    fig.legend(proxies, [*(ETIQUETA[e] for e in COLOR_EVENTO), "Escape"], loc="lower center",
               bbox_to_anchor=(0.5, 0.04), ncol=4, fontsize=9, frameon=False)
    contador = fig.text(0.5, 0.015, "", ha="center", fontsize=10)
    lineas = [ax.plot([], [], [], "-", color=GRIS, lw=0.8, alpha=0.7, zorder=3)[0] for _ in fotones]
    cabezas = ax.plot([], [], [], "o", color=COLOR_FOTON, ms=5, mec="white", mew=0.6, zorder=5)[0]
    marcas = {e: ax.plot([], [], [], "o", color=c, ms=4.5, zorder=4)[0] for e, c in COLOR_EVENTO.items()}
    escapes = ax.plot([], [], [], "x", color=GRIS, ms=5, zorder=4)[0]

    def dibujar(k):
        caminos, vuelo, salidas, puntos, texto = estado(fotones, inicio, k * cada, "xyz")
        for linea, c in zip(lineas, caminos):
            linea.set_data_3d(*c.T)
        for m, p in ((cabezas, vuelo), (escapes, salidas), *((marcas[e], puntos[e]) for e in marcas)):
            m.set_data_3d(*np.array(p).reshape(-1, 3).T)
        ax.view_init(elev=18, azim=60 + 360 * k * cada / n_frames)
        contador.set_text(texto)
        return []

    FuncAnimation(fig, dibujar, frames=n_frames // cada).save(ruta, writer=EscritorGif(fps=12))
    plt.close(fig)


# --- visor HTML --------------------------------------------------------------------------------
def visor_html(ph, fotones, inicio, n_frames, capas, ruta, titulo):
    import plotly.graph_objects as go
    import visor_3d as V
    from animacion import PAUSA_FINAL
    fig = go.Figure()
    for nombre, v, tri, color, op in mallas(ph, capas, 3):
        v = v.astype(np.float32)
        fig.add_trace(go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=tri[:, 0], j=tri[:, 1], k=tri[:, 2], color=color,
                                opacity=op, name=nombre, showlegend=True, hoverinfo="skip",
                                lighting=dict(ambient=0.5, diffuse=0.8, specular=0.2, roughness=0.6)))
    fijas = len(fig.data)
    tiempos = np.linspace(0, n_frames - PAUSA_FINAL, V.N_FRAMES).round().astype(int)
    estados = [V.estado(fotones, inicio, t, None) for t in tiempos]
    fig.add_traces(V.trazas_animadas(estados[-1], True))
    ejes = {f"{e}axis": dict(visible=False, range=[a, b])
            for e, a, b in zip("xyz", ph.minimos.tolist(), ph.maximos.tolist())}
    fig.update_layout(title=dict(text=titulo, x=0.5, font=dict(size=17)), height=780, template="plotly_white",
                      scene=dict(aspectmode="data", camera=dict(eye=dict(x=1.0, y=1.5, z=0.5)), **ejes),
                      legend=dict(orientation="h", x=0.5, xanchor="center", y=0), margin=dict(l=10, r=10, t=60, b=20))

    def a_json(d):
        trazas = [d["lineas"], d["cabezas"]] + [d[e] for e in V.COLOR_EVENTO] + [d["escapes"]]
        return [{c: [V.redondear(v) for v in t[i]] for i, c in enumerate("xyz")} | {"t": list(t[3]) if len(t) > 3 else []}
                for t in trazas]

    datos = {"fotogramas": [[a_json(d) for d in estados]], "animadas": [list(range(fijas, len(fig.data)))],
             "visibles": [[True] * len(fig.data)], "nombres": [titulo.split(":")[0]], "titulos": [titulo], "escenas": [{}]}
    escribir_html(fig, V.SCRIPT_CONTROLES.replace("__DATOS__", json.dumps(datos, ensure_ascii=False)), ruta)


def generar_voxeles(parte, titulo, ph, haz, capas, z_corte, detalle=None):
    """detalle: GIF ampliado con los fotones que interactúan en ciertos órganos de un lado del cuerpo."""
    d = carpeta(parte)
    gif, gif3d, html = rutas = [d / n for n in ("animacion.gif", "animacion_3d.gif", "visor_3d.html")]
    if any(map(pendiente, rutas)):
        fotones, inicio, n_frames = preparar_fotones(simular_recorridos(ph, haz, N_FOTONES)[0])
        texto = f"Trayectorias reales del simulador · {haz.energia_kev:g} keV · ordenadas por ángulo del tubo"
        t = f"{titulo}: {len(fotones)} fotones simulados"
        if pendiente(gif):
            gif_2d(ph, fotones, inicio, n_frames, gif, t, texto + " · proyección x-y", z_corte)
        if pendiente(gif3d):
            gif_3d(ph, fotones, inicio, n_frames, capas, gif3d, t + " (3D)", texto)
        if pendiente(html):
            visor_html(ph, fotones, inicio, n_frames, capas, html, f"{t} de {haz.energia_kev:g} keV")
    if not detalle or not pendiente(d / f"animacion_{detalle['nombre']}.gif"):
        return
    ids = {ph.organo(o) for o in detalle["organos"]}

    def en_detalle(recorrido):
        return any(e in ETIQUETA and x * detalle["lado_x"] > 0 and int(ph.organos[ph.indice(x, y, z)]) in ids
                   for x, y, z, _, e in recorrido)

    elegidos, emitidos = simular_recorridos(ph, haz, N_DETALLE, en_detalle)
    fotones, inicio, n_frames = preparar_fotones(elegidos)
    gif_2d(ph, fotones, inicio, n_frames, d / f"animacion_{detalle['nombre']}.gif", detalle["titulo"],
           f"Solo los {len(fotones)} fotones que interactuaron ahí, de {emitidos} emitidos · proyección x-y", z_corte,
           detalle["xlim"], detalle["ylim"], False, detalle["rotulos"])
