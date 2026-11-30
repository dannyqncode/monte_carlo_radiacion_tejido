
import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

import numpy as np  # noqa: E402
import plotly.graph_objects as go  # noqa: E402

from animacion import (CASOS, COLOR_FOTON, FONDO_TEJIDO, NOMBRES, PAUSA_FINAL, VELOCIDAD,  # noqa: E402
                       geometria, posicion, trayectorias)

COLOR_EVENTO = {"compton": "#1f77b4", "rayleigh": "#2ca02c", "fotoelectrico": "#d62728"}
ETIQUETA = {"compton": "Compton", "rayleigh": "Rayleigh", "fotoelectrico": "Fotoeléctrico"}
GRIS = "#52514e"
N_FRAMES = 60
TRAZAS_ANIMADAS = ("lineas", "cabezas", "compton", "rayleigh", "fotoelectrico", "escapes")


def cara_de_salida(z, prof=10.0):
    if prof is None:
        return "sale del volumen simulado"
    if z <= 1e-6:
        return "sale por la cara de entrada (retrodispersado)"
    if z >= prof - 1e-6:
        return "sale por el fondo (transmitido)"
    return "sale por un lado"


def estado(fotones, inicio, frame, prof=10.0):
    """Datos de las trazas animadas cuando la animación 'GIF' va por el fotograma indicado."""
    lineas = [[], [], []]
    cabezas = [[], [], []]
    eventos = {e: ([], [], [], []) for e in COLOR_EVENTO}
    escapes = ([], [], [], [])
    for n, (f, t0) in enumerate(zip(fotones, inicio), start=1):
        if frame < t0:
            continue
        s = (frame - t0) * VELOCIDAD
        pos, pasados = posicion(f, s, "xyz")
        camino = np.vstack([f["xyz"][:pasados], pos]) if pasados < len(f["xyz"]) else f["xyz"]
        for eje in range(3):
            lineas[eje] += list(camino[:, eje]) + [None]
        for p, E, evento in zip(f["xyz"][1:pasados], f["E"][1:pasados], f["eventos"][1:pasados]):
            if evento in eventos:
                x, y, z, texto = eventos[evento]
                x.append(p[0]); y.append(p[1]); z.append(p[2])
                texto.append(f"Fotón {n}<br>{ETIQUETA[evento]}<br>E incidente = {E:.1f} keV"
                             f"<br>(x, y, z) = ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f}) cm")
        if s >= f["s"][-1]:
            if f["final"] == "escapado":
                p, E = f["xyz"][-1], f["E"][-1]
                escapes[0].append(p[0]); escapes[1].append(p[1]); escapes[2].append(p[2])
                escapes[3].append(f"Fotón {n}<br>Escapa con E = {E:.1f} keV<br>{cara_de_salida(p[2], prof)}")
        else:
            for eje in range(3):
                cabezas[eje].append(pos[eje])
    return {"lineas": lineas, "cabezas": cabezas, **eventos, "escapes": escapes}


def trazas_animadas(datos, visible):
    """Las 6 trazas que cambian en cada fotograma, en el orden de TRAZAS_ANIMADAS."""
    x, y, z = datos["lineas"]
    trazas = [go.Scatter3d(x=x, y=y, z=z, mode="lines", line=dict(color=GRIS, width=3),
                           hoverinfo="skip", showlegend=False, visible=visible)]
    x, y, z = datos["cabezas"]
    trazas.append(go.Scatter3d(x=x, y=y, z=z, mode="markers", name="Fotón en vuelo", visible=visible,
                               marker=dict(size=5, color=COLOR_FOTON, line=dict(color="white", width=1)),
                               hoverinfo="skip"))
    for evento, color in COLOR_EVENTO.items():
        x, y, z, texto = datos[evento]
        trazas.append(go.Scatter3d(x=x, y=y, z=z, mode="markers", name=ETIQUETA[evento], visible=visible,
                                   marker=dict(size=5, color=color), text=texto, hoverinfo="text"))
    x, y, z, texto = datos["escapes"]
    trazas.append(go.Scatter3d(x=x, y=y, z=z, mode="markers", name="Escape", visible=visible,
                               marker=dict(size=4, color=GRIS, symbol="x"), text=texto, hoverinfo="text"))
    return trazas


def trazas_fijas(material, energia_kev, visible):
    """Capas de tejido (caras translúcidas y aristas), haz incidente y, si hay varias capas, sus nombres."""
    capas, lado, _ = geometria(material)
    m, z0 = lado / 2, 0.0
    i0 = [0, 0, 4, 4, 0, 0, 2, 2, 0, 0, 1, 1]
    j0 = [1, 3, 5, 7, 1, 5, 3, 7, 2, 6, 3, 7]
    k0 = [3, 2, 7, 6, 5, 4, 7, 6, 6, 4, 7, 5]
    vertices, i, j, k, colores, centros = [], [], [], [], [], []
    aristas = [[], [], []]
    for n, (tejido, e) in enumerate(capas):
        v = np.array([[x, y, z] for x in (-m, m) for y in (-m, m) for z in (z0, z0 + e)], dtype=float)
        vertices.append(v)
        i += [a + 8 * n for a in i0]; j += [a + 8 * n for a in j0]; k += [a + 8 * n for a in k0]
        colores += [FONDO_TEJIDO.get(tejido, "#e8e4da")] * 12
        centros.append((NOMBRES.get(tejido, tejido), z0 + e / 2))
        for a in range(8):
            for b in range(a + 1, 8):
                if np.sum(v[a] != v[b]) == 1:
                    for eje in range(3):
                        aristas[eje] += [v[a][eje], v[b][eje], None]
        z0 += e
    v = np.vstack(vertices)
    color = dict(color=colores[0], opacity=0.25) if len(capas) == 1 else dict(facecolor=colores, opacity=0.13)
    caras = go.Mesh3d(x=v[:, 0], y=v[:, 1], z=v[:, 2], i=i, j=j, k=k, hoverinfo="skip", showlegend=False,
                      visible=visible, **color)
    bordes = go.Scatter3d(x=aristas[0], y=aristas[1], z=aristas[2], mode="lines", hoverinfo="skip",
                          line=dict(color=GRIS, width=2), showlegend=False, visible=visible)
    haz = [[], [], []]
    for x in (-0.9, 0.0, 0.9):
        haz[0] += [x, x, None]; haz[1] += [0, 0, None]; haz[2] += [-3, -0.2, None]
    rayos = go.Scatter3d(x=haz[0], y=haz[1], z=haz[2], mode="lines", name=f"Haz de {energia_kev:g} keV",
                         line=dict(color=COLOR_FOTON, width=6), hoverinfo="name", visible=visible)
    if len(capas) == 1:
        return [caras, bordes, rayos]
    nombres = go.Scatter3d(x=[m] * len(centros), y=[-m] * len(centros), z=[z for _, z in centros], mode="text",
                           text=[t for t, _ in centros], textposition="middle left", hoverinfo="skip",
                           textfont=dict(size=11, color=GRIS), showlegend=False, visible=visible)
    return [caras, bordes, rayos, nombres]


def construir(materiales, n_fotones, energia_kev, semilla):
    datos, resumenes, escenas = {}, {}, {}
    for m in materiales:
        fotones, inicio, n_frames_gif, term = trayectorias(m, n_fotones, energia_kev, semilla)
        fin = n_frames_gif - PAUSA_FINAL
        tiempos = np.linspace(0, fin, N_FRAMES).round().astype(int)
        _, lado, prof = geometria(m)
        datos[m] = [estado(fotones, inicio, t, prof) for t in tiempos]
        resumenes[m] = (f"{CASOS[m]}: {n_fotones} fotones de {energia_kev:g} keV · "
                        f"absorbidos {term['absorbido']}, escapados {term['escapado']}")
        r = lado / 2 + 1
        escenas[m] = {"scene.xaxis.range": [-r, r], "scene.yaxis.range": [-r, r],
                      "scene.zaxis.range": [prof + 0.5, -3.5],
                      "scene.aspectratio": dict(x=1, y=1, z=round(1.15 * (prof + 4) / (lado + 2) * 12 / 14, 4))}

    fig = go.Figure()
    indices, n_fijas = {}, {}
    for n, m in enumerate(materiales):
        visible = n == 0
        primero = len(fig.data)
        fijas = trazas_fijas(m, energia_kev, visible)
        n_fijas[m] = len(fijas)
        fig.add_traces(fijas + trazas_animadas(datos[m][-1], visible))
        indices[m] = list(range(primero, len(fig.data)))

    camara = {"Perspectiva": dict(eye=dict(x=1.6, y=-1.6, z=0.9)),
              "De frente (x-z)": dict(eye=dict(x=0, y=-2.4, z=0)),
              "Desde el haz": dict(eye=dict(x=0, y=0, z=2.4), up=dict(x=0, y=1, z=0))}
    fig.update_layout(
        title=dict(text=resumenes[materiales[0]], x=0.5, y=0.97, font=dict(size=18)),
        height=780, template="plotly_white", font=dict(family="Arial", size=13),
        scene=dict(xaxis=dict(title="x (cm)", range=[-6, 6]), yaxis=dict(title="y (cm)", range=[-6, 6]),
                   zaxis=dict(title="z, profundidad (cm)", range=[10.5, -3.5]),  # profundidad hacia abajo
                   aspectmode="manual", aspectratio=dict(x=1, y=1, z=1.15),
                   camera=camara["Perspectiva"]),
        legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.02),
        margin=dict(l=10, r=10, t=110, b=90),
        updatemenus=[dict(type="buttons", direction="right", x=0.5, y=1.07, xanchor="center", showactive=False,
                          buttons=[dict(label=etiqueta, method="relayout", args=[{"scene.camera": c}])
                                   for etiqueta, c in camara.items()])],
        annotations=[dict(text="Trayectorias reales del simulador (semilla 12345). Entre interacciones el fotón "
                               "viaja en línea recta; la velocidad de la animación es solo visual.",
                          x=0.5, y=-0.12, xref="paper", yref="paper", showarrow=False,
                          font=dict(size=11, color=GRIS))],
    )

    # La animación la manejan controles HTML propios (menú, botones y barra) con Plotly.restyle:
    # es más fiable que el sistema de fotogramas de Plotly para gráficos 3D.
    def a_json(d):
        trazas = [d["lineas"], d["cabezas"]] + [d[e] for e in COLOR_EVENTO] + [d["escapes"]]
        return [{"x": [redondear(v) for v in t[0]], "y": [redondear(v) for v in t[1]],
                 "z": [redondear(v) for v in t[2]], "t": list(t[3]) if len(t) > 3 else []} for t in trazas]

    controles = {
        "fotogramas": [[a_json(d) for d in datos[m]] for m in materiales],
        "animadas": [indices[m][n_fijas[m]:] for m in materiales],
        "visibles": [[i in indices[m] for i in range(len(fig.data))] for m in materiales],
        "nombres": [CASOS[m] for m in materiales],
        "titulos": [resumenes[m] for m in materiales],
        "escenas": [escenas[m] for m in materiales],
    }
    return fig, SCRIPT_CONTROLES.replace("__DATOS__", json.dumps(controles, ensure_ascii=False))


def redondear(v):
    return None if v is None else round(float(v), 3)


SCRIPT_CONTROLES = """
var gd = document.getElementById('{plot_id}');
var D = __DATOS__;
var N = D.fotogramas[0].length, mat = 0, k = N - 1, temporizador = null;

var barra = document.createElement('div');
barra.style.cssText = 'font-family:Arial;font-size:15px;display:flex;flex-wrap:wrap;align-items:center;' +
  'gap:10px;padding:10px 16px;background:#eef3ee;border-bottom:3px solid #1e5b38';
barra.innerHTML =
  '<b style="color:#1e5b38">Material:</b> <select id="sel-material" style="font-size:15px;padding:4px"></select>' +
  '<button id="btn-play" style="font-size:15px;padding:5px 12px">&#9654; Reproducir</button>' +
  '<button id="btn-pausa" style="font-size:15px;padding:5px 12px">&#10074;&#10074; Pausa</button>' +
  '<button id="btn-reinicio" style="font-size:15px;padding:5px 12px">&#10226; Reiniciar</button>' +
  '<input id="deslizador" type="range" min="0" max="' + (N - 1) + '" value="' + (N - 1) + '" style="flex:1;min-width:200px">' +
  '<span id="etiqueta-fotograma" style="min-width:150px"></span>';
gd.parentNode.insertBefore(barra, gd);

var sel = document.getElementById('sel-material'), deslizador = document.getElementById('deslizador');
D.nombres.forEach(function (nombre, i) { var o = document.createElement('option'); o.value = i; o.textContent = nombre; sel.appendChild(o); });

function mostrar(nuevo) {
  k = nuevo;
  var f = D.fotogramas[mat][k], u = {x: [], y: [], z: [], text: []};
  f.forEach(function (t) { u.x.push(t.x); u.y.push(t.y); u.z.push(t.z); u.text.push(t.t); });
  Plotly.restyle(gd, u, D.animadas[mat]);
  deslizador.value = k;
  document.getElementById('etiqueta-fotograma').textContent = 'Paso ' + (k + 1) + ' de ' + N;
}
function pausa() { if (temporizador) { clearInterval(temporizador); temporizador = null; } }
function reproducir() {
  pausa();
  if (k >= N - 1) mostrar(0);
  temporizador = setInterval(function () { if (k >= N - 1) { pausa(); } else { mostrar(k + 1); } }, 120);
}
document.getElementById('btn-play').onclick = reproducir;
document.getElementById('btn-pausa').onclick = pausa;
document.getElementById('btn-reinicio').onclick = function () { pausa(); mostrar(0); };
deslizador.oninput = function () { pausa(); mostrar(parseInt(deslizador.value, 10)); };
sel.onchange = function () {
  pausa();
  mat = parseInt(sel.value, 10);
  var diseno = {'title.text': D.titulos[mat]};
  Object.keys(D.escenas[mat]).forEach(function (c) { diseno[c] = D.escenas[mat][c]; });
  Plotly.update(gd, {visible: D.visibles[mat]}, diseno);
  mostrar(k);
};
mostrar(N - 1);
"""


def main():
    p = argparse.ArgumentParser(description="Visor 3D interactivo (HTML) de trayectorias de fotones.")
    p.add_argument("--fotones", type=int, default=30)
    p.add_argument("--energia", type=float, default=60.0)
    p.add_argument("--semilla", type=int, default=12345)
    args = p.parse_args()
    fig, script = construir(list(CASOS), args.fotones, args.energia, args.semilla)
    ruta = RAIZ / "figuras" / "visores_3d" / "materiales_y_muslo.html"
    fig.write_html(ruta, include_plotlyjs=True, post_script=script,
                   config=dict(displaylogo=False, scrollZoom=True))
    print(f"Visor guardado en {ruta.relative_to(RAIZ)} ({ruta.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
