"""TC de cráneo sin protección ocular: dosis en cristalino, retina y cerebro.

Escenarios (cabeza de vóxeles de 1 mm, transporte de Woodcock, tubo que gira):
  energia      barrido completo de la cabeza a 50-100 keV
  posicion     un corte de 1 cm a distintas alturas respecto de los ojos
  direccion    corte a la altura de los ojos: haz fijo de frente, de atrás o girando
  inclinacion  barrido del encéfalo con el gantry recto (incluye las órbitas) o inclinado 20°

Uso, desde la carpeta raíz:  python partes/craneo.py  [--recalcular] [--rapido] [--animar]
"""

import sys
import time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from partes.comun import GRIS, RAIZ, cargar_o_calcular, estilo  # noqa: E402
from partes.animaciones import generar_voxeles, unidades_hounsfield  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from cabeza import CRISTALINO, OJO_X, OJO_Y, OJO_Z, RADIO_OJO, construir_cabeza  # noqa: E402
from dosimetria import KEV_A_J  # noqa: E402
from fuente_tc import HazTC  # noqa: E402
from woodcock import TallyVoxel, Transporte  # noqa: E402

VOXEL, SEMILLA, LOTE = 0.1, 2026, 200_000
RAPIDO = "--rapido" in sys.argv
ESCALA = 10 if RAPIDO else 1
ENERGIA_REF = 60.0
ENERGIAS = (50.0, 60.0, 80.0, 100.0)
POSICIONES = tuple(np.round(np.arange(-3.0, 5.01, 0.5), 2).tolist())
INCLINACION = 20.0
BARRIDO_RECTO = (-3.0, 11.0)       # cubre de la fosa posterior al vértice, y pasa por las órbitas
BARRIDO_INCLINADO = (-0.6, 10.5)   # mismo encéfalo con el plano inclinado: las órbitas quedan debajo
ORGANOS = ("cristalino", "retina", "humor_vitreo", "cerebro")
NOMBRE = {"cristalino": "Cristalino", "retina": "Retina", "humor_vitreo": "Humor vítreo", "cerebro": "Cerebro"}
COLOR = {"cristalino": "#1c5cab", "retina": "#c0392b", "humor_vitreo": "#7f8c8d", "cerebro": "#e2a229"}
SALIDA_R, SALIDA_F = RAIZ / "resultados" / "anatomia" / "craneo", RAIZ / "figuras" / "anatomia" / "craneo"
JSON, MAPAS = SALIDA_R / "resultados.json", SALIDA_R / "mapas.npz"


def escenarios():
    e = {}
    for en in ENERGIAS:
        e[f"energia_{en:g}"] = dict(haz=dict(energia_kev=en, z_min_cm=BARRIDO_RECTO[0], z_max_cm=BARRIDO_RECTO[1]), n=10_000_000)
    for z in POSICIONES:
        e[f"posicion_{z:g}"] = dict(haz=dict(energia_kev=ENERGIA_REF, z_min_cm=z, z_max_cm=z), n=3_000_000)
    for nombre, ang in (("frente", 0.0), ("atras", 180.0), ("giro", None)):
        e[f"direccion_{nombre}"] = dict(haz=dict(energia_kev=ENERGIA_REF, z_min_cm=OJO_Z, z_max_cm=OJO_Z, angulo_grados=ang),
                                        n=2_000_000)
    e["inclinacion_0"] = dict(haz=dict(energia_kev=ENERGIA_REF, z_min_cm=BARRIDO_RECTO[0], z_max_cm=BARRIDO_RECTO[1]),
                              n=10_000_000, mapa=True)
    e["inclinacion_20"] = dict(haz=dict(energia_kev=ENERGIA_REF, z_min_cm=BARRIDO_INCLINADO[0], z_max_cm=BARRIDO_INCLINADO[1],
                                        inclinacion_grados=INCLINACION), n=10_000_000, mapa=True)
    for v in e.values():
        v["n"] //= ESCALA
    return e


# --- simulación en paralelo ------------------------------------------------------
_PH = _TR = None


def _iniciar():
    global _PH, _TR
    _PH = construir_cabeza(VOXEL)
    _TR = Transporte(_PH)


def reducir(a, f=2):
    """Suma bloques de f x f x f vóxeles (rellena con ceros si la forma no es múltiplo de f)."""
    pad = [(0, -n % f) for n in a.shape]
    a = np.pad(a, pad)
    nx, ny, nz = (n // f for n in a.shape)
    return a.reshape(nx, f, ny, f, nz, f).sum(axis=(1, 3, 5))


def _lote(tarea):
    clave, haz, n, semilla, mapa = tarea
    haz, rng = HazTC(**haz), np.random.default_rng(semilla)
    ta = TallyVoxel(_PH, mapa)
    for _ in range(n):
        r, u = haz.emitir(rng)
        _TR.foton(haz.energia_kev, r, u, rng, ta)
    if mapa:
        ta.energia = reducir(ta.energia.reshape(_PH.forma)).ravel()
    return clave, ta


def calcular():
    esc = escenarios()
    tareas, s = [], SEMILLA
    for clave, v in esc.items():
        n = v["n"]
        while n > 0:
            tareas.append((clave, v["haz"], min(LOTE, n), s, v.get("mapa", False)))
            n -= LOTE
            s += 1
    ph = construir_cabeza(VOXEL)
    masas = ph.masa_organos_kg()
    total, inicio = {}, time.perf_counter()
    with Pool(initializer=_iniciar) as pool:
        for i, (clave, ta) in enumerate(pool.imap_unordered(_lote, tareas), 1):
            if clave in total:
                total[clave].sumar(ta)
            else:
                total[clave] = ta
            print(f"\r  lote {i}/{len(tareas)}  {time.perf_counter() - inicio:6.0f} s", end="", flush=True)
    print()
    datos = {"voxel_cm": VOXEL, "semilla": SEMILLA, "masas_g": dict(zip(ph.nombres_organos, (1000 * masas).tolist())),
             "escenarios": {}}
    mapas = {}
    for clave, ta in total.items():
        media, error = ta.energia_organos()
        dosis = {o: [float(media[ph.organo(o)] * KEV_A_J / masas[ph.organo(o)]),
                     float(error[ph.organo(o)] * KEV_A_J / masas[ph.organo(o)])] for o in ORGANOS}
        haz = HazTC(**esc[clave]["haz"])
        datos["escenarios"][clave] = {"haz": esc[clave]["haz"], "fotones": ta.historias, "dosis_gy_por_foton": dosis,
                                      "longitud_barrido_cm": haz.longitud_barrido_cm,
                                      "balance": ta.error_balance(), "eventos": ta.eventos}
        if ta.energia is not None:
            mapas[clave] = (ta.energia.reshape(reducir(np.zeros(ph.forma)).shape) / ta.historias).astype(np.float32)
    SALIDA_R.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(MAPAS, **mapas, masas=reducir(ph.masas_kg()).astype(np.float32))
    return datos


# --- imágenes del fantoma ----------------------------------------------------------
def cortes(ph, volumen):
    x, y, z = ph.centros()
    i = lambda a, v: int(np.argmin(abs(a - v)))  # noqa: E731
    return {"axial": (volumen[:, :, i(z, OJO_Z)].T, [x[0], x[-1], y[0], y[-1]], ("x (cm)", "y (cm)")),
            "sagital": (volumen[i(x, -OJO_X), :, :].T, [y[0], y[-1], z[0], z[-1]], ("y (cm)", "z (cm)")),
            "coronal": (volumen[:, i(y, OJO_Y), :].T, [x[0], x[-1], z[0], z[-1]], ("x (cm)", "z (cm)"))}


def mostrar_tc(ax, img, ext, nivel=40, ancho=200):
    ax.imshow(img, origin="lower", cmap="gray", extent=ext, vmin=nivel - ancho / 2, vmax=nivel + ancho / 2,
              interpolation="nearest")
    ax.set_xticks([])
    ax.set_yticks([])


def figura_fantoma(ph):
    hu = unidades_hounsfield(ph)
    c = cortes(ph, hu)
    fig, ax = plt.subplots(1, 3, figsize=(15, 6.2), gridspec_kw={"width_ratios": [17, 23, 17]})
    titulos = {"axial": "Axial, a la altura de los ojos", "sagital": "Sagital, por el ojo derecho",
               "coronal": "Coronal, por los cristalinos"}
    for a, k in zip(ax, ("axial", "sagital", "coronal")):
        mostrar_tc(a, c[k][0], c[k][1])
        a.set_title(titulos[k], fontsize=12)
    ax[1].set_xlim(-11, 11.5)
    lente = OJO_Y + CRISTALINO["desplazamiento"]
    for a, xy, texto, xyt in ((ax[0], (OJO_X, lente), "Cristalino", (5.0, 10.5)),
                              (ax[0], (-OJO_X, OJO_Y - 0.6), "Humor vítreo", (-8.0, 10.5)),
                              (ax[1], (OJO_Y - 1.05, 0.0), "Retina", (6.0, -6.5)),
                              (ax[1], (-1.0, 5.0), "Cerebro", (-6.0, 10.8)),
                              (ax[2], (0.0, -2.8), "Cavidad nasal", (-7.5, -9.5))):
        a.annotate(texto, xy, xyt, color="#f5c242", fontsize=11, arrowprops=dict(color="#f5c242", arrowstyle="-", lw=1))
    fig.text(0.5, 0.02, "Imágenes de TC sintéticas del fantoma: números Hounsfield calculados a 70 keV, ventana 40/200 HU",
             ha="center", color=GRIS)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    guardar(fig, "fantoma_tc")


def figura_radiografias(ph):
    mu = np.array([sum(m.coeficientes_lineales(60.0)) for m in ph.materiales])[ph.indices]
    x, y, z = ph.centros()
    frente = (mu.sum(axis=1) * ph.tamano_cm[1]).T
    lado = (mu.sum(axis=0) * ph.tamano_cm[0]).T
    fig, ax = plt.subplots(1, 2, figsize=(10, 6.5), gridspec_kw={"width_ratios": [17, 23]})
    for a, img, ext, t in ((ax[0], frente, [x[0], x[-1], z[0], z[-1]], "Frontal"),
                           (ax[1], lado[:, ::-1], [y[-1], y[0], z[0], z[-1]], "Lateral")):
        a.imshow(img, origin="lower", cmap="gray", extent=ext, vmin=0, vmax=np.percentile(img, 99.7))
        a.set_title(t, fontsize=12)
        a.set_xticks([])
        a.set_yticks([])
    fig.text(0.5, 0.02, "Radiografías sintéticas (60 keV): integral de μ a lo largo del haz", ha="center", color=GRIS)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    guardar(fig, "radiografias")


# --- figuras de resultados -----------------------------------------------------------
def dosis(datos, clave, organo, por_cm=False):
    e = datos["escenarios"][clave]
    d, s = e["dosis_gy_por_foton"][organo]
    f = e["longitud_barrido_cm"] if por_cm else 1.0
    return d * f, s * f


def figura_energia(datos):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for o in ORGANOS:
        d = np.array([dosis(datos, f"energia_{e:g}", o) for e in ENERGIAS])
        ax.errorbar(ENERGIAS, d[:, 0], yerr=d[:, 1], fmt="o-", color=COLOR[o], label=NOMBRE[o], capsize=3)
    ax.set_yscale("log")
    ax.set_xlabel("Energía de los fotones (keV)")
    ax.set_ylabel("Dosis por fotón emitido (Gy)")
    ax.set_title("Barrido completo de la cabeza, tubo girando", fontsize=11)
    ax.legend(frameon=False)
    estilo(ax)
    fig.tight_layout()
    guardar(fig, "dosis_energia")


def figura_posicion(datos):
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    z = np.array(POSICIONES)
    for o in ("cristalino", "retina"):
        d = np.array([dosis(datos, f"posicion_{p:g}", o) for p in POSICIONES])
        ax.errorbar(z, d[:, 0], yerr=d[:, 1], fmt="o-", color=COLOR[o], label=NOMBRE[o], capsize=3)
    ax.axvspan(OJO_Z - RADIO_OJO, OJO_Z + RADIO_OJO, color="#1c5cab", alpha=0.08, lw=0)
    ax.axvspan(OJO_Z - CRISTALINO["semiejes"][2], OJO_Z + CRISTALINO["semiejes"][2], color="#1c5cab", alpha=0.15, lw=0)
    ax.text(OJO_Z, 0.03, "ojo", transform=ax.get_xaxis_transform(), ha="center", va="bottom", color=GRIS)
    ax.set_yscale("log")
    ax.set_xlabel("Altura del centro del corte respecto del centro de los ojos (cm)")
    ax.set_ylabel("Dosis por fotón emitido (Gy)")
    ax.set_title(f"Un corte de 1 cm a {ENERGIA_REF:g} keV, tubo girando", fontsize=11)
    ax.legend(frameon=False)
    estilo(ax)
    fig.tight_layout()
    guardar(fig, "dosis_posicion_corte")


def figura_direccion(datos):
    casos = (("frente", "De frente"), ("atras", "Desde atrás"), ("giro", "Girando 360°"))
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ancho = 0.2
    for j, o in enumerate(ORGANOS):
        d = np.array([dosis(datos, f"direccion_{c}", o) for c, _ in casos])
        ax.bar(np.arange(3) + (j - 1.5) * ancho, d[:, 0], ancho, yerr=d[:, 1], color=COLOR[o], label=NOMBRE[o], capsize=2)
    ax.set_xticks(range(3), [t for _, t in casos])
    ax.set_yscale("log")
    ax.set_ylabel("Dosis por fotón emitido (Gy)")
    ax.set_title(f"Corte de 1 cm a la altura de los ojos, {ENERGIA_REF:g} keV", fontsize=11)
    ax.legend(frameon=False, ncols=2, fontsize=9)
    estilo(ax)
    fig.tight_layout()
    guardar(fig, "dosis_direccion")


def franja(ax, z0, z1, inclinacion, color, texto):
    y = np.array([-11.5, 11.5])
    t = np.tan(np.radians(inclinacion))
    c = 1 / np.cos(np.radians(inclinacion))
    ax.fill_between(y, y * t + (z0 - 0.5) * c, y * t + (z1 + 0.5) * c, color=color, alpha=0.22, lw=0)
    ax.plot(y, y * t + (z0 - 0.5) * c, color=color, lw=1.5)
    ax.plot(y, y * t + (z1 + 0.5) * c, color=color, lw=1.5)
    ax.text(-11, (z1 + 0.5) * c - 11 * t + 0.4, texto, color=color, fontsize=11, fontweight="bold")


def figura_inclinacion(datos, ph):
    m = np.load(MAPAS)
    hu = cortes(ph, unidades_hounsfield(ph))["sagital"]
    from scipy.ndimage import gaussian_filter
    fig = plt.figure(figsize=(15, 5.6), layout="constrained")
    g = fig.add_gridspec(1, 3, width_ratios=[1.1, 1.1, 0.95])
    x, y, z = ph.centros()
    xr = x[::2]
    franja_x = (xr > -OJO_X - 1.0) & (xr < -OJO_X + 1.0)          # 2 cm alrededor del ojo derecho
    aire = (reducir(ph.indices == 0) >= 4)[franja_x].all(axis=0).T
    ejes = []
    for k, (clave, inc, rango, t) in enumerate((("inclinacion_0", 0.0, BARRIDO_RECTO, "Gantry recto"),
                                                (f"inclinacion_{INCLINACION:g}", INCLINACION, BARRIDO_INCLINADO,
                                                 f"Gantry inclinado {INCLINACION:g}°"))):
        a = fig.add_subplot(g[k])
        ejes.append(a)
        mostrar_tc(a, hu[0], hu[1])
        e, masa = m[clave][franja_x].sum(axis=0), m["masas"][franja_x].sum(axis=0)
        d = gaussian_filter(e, 1.0) * KEV_A_J / np.maximum(gaussian_filter(masa, 1.0), 1e-12)
        d = d.T
        d = np.ma.masked_where(aire | (d <= 0), d)
        if k == 0:
            norma = plt.matplotlib.colors.LogNorm(vmin=d.max() / 100, vmax=d.max())
        im = a.imshow(d, origin="lower", cmap="inferno", alpha=0.6, extent=[y[0], y[0] + 0.2 * d.shape[1], z[0],
                      z[0] + 0.2 * d.shape[0]], norm=norma, interpolation="bilinear")
        franja(a, *rango, inc, "#4fc3f7", "barrido")
        a.set_xlim(-11, 11.5)
        a.set_ylim(-9, 12.5)
        a.set_title(t, fontsize=12)
    fig.colorbar(im, ax=ejes, fraction=0.03, pad=0.01, label="Dosis por fotón (Gy)")
    a = fig.add_subplot(g[2])
    claves = ("inclinacion_0", f"inclinacion_{INCLINACION:g}")
    for j, o in enumerate(ORGANOS):
        d = np.array([dosis(datos, c, o, por_cm=True) for c in claves])
        a.bar(np.arange(2) + (j - 1.5) * 0.2, d[:, 0], 0.2, yerr=d[:, 1], color=COLOR[o], label=NOMBRE[o], capsize=2)
    a.set_xticks(range(2), ["Recto", f"Inclinado {INCLINACION:g}°"])
    a.set_yscale("log")
    a.set_ylabel("Dosis por fotón y cm de barrido (Gy·cm)")
    a.legend(frameon=False, fontsize=9)
    estilo(a)
    guardar(fig, "inclinacion_gantry")


def guardar(fig, nombre):
    SALIDA_F.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA_F / f"{nombre}.png", dpi=200)
    fig.savefig(SALIDA_F / f"{nombre}.pdf")
    plt.close(fig)


# --- animaciones -------------------------------------------------------------------------
def capas_3d(ph):
    """(nombre, máscara, color, opacidad) de las superficies que se dibujan en 3D."""
    nombres, o = [m.nombre for m in ph.materiales], ph.organo
    return (("Piel", ph.indices != nombres.index("aire"), "#e8b59a", 0.16),
            ("Hueso", ph.indices == nombres.index("hueso_cortical"), "#d9cba3", 0.3),
            ("Cerebro", ph.organos == o("cerebro"), "#d98c8c", 0.25),
            ("Retina", ph.organos == o("retina"), "#c0392b", 0.5),
            ("Cristalino", ph.organos == o("cristalino"), "#1c5cab", 1.0))


def animaciones(ph):
    generar_voxeles("craneo", "Cráneo", ph, HazTC(ENERGIA_REF, OJO_Z, OJO_Z), capas_3d(ph), z_corte=OJO_Z,
                    detalle=dict(nombre="ojo", titulo="Ojo derecho: cristalino, humor vítreo y retina",
                                 organos=("cristalino", "retina", "humor_vitreo"), lado_x=-1,
                                 xlim=(-5.8, -0.5), ylim=(4.4, 9.7),
                                 rotulos=(("Cristalino", (-OJO_X, OJO_Y + CRISTALINO["desplazamiento"]), (-5.6, 9.2)),
                                          ("Humor vítreo", (-OJO_X + 0.4, OJO_Y), (-2.0, 9.2)),
                                          ("Retina", (-OJO_X, OJO_Y - 1.05), (-5.6, 4.7)))))


def imprimir(datos):
    print("Masas (g): " + ", ".join(f"{k} {v:.3g}" for k, v in datos["masas_g"].items() if k != "ninguno"))
    for clave, e in datos["escenarios"].items():
        txt = "  ".join(f"{o} {d:.2e}±{100 * s / d if d else 0:.0f}%" for o, (d, s) in e["dosis_gy_por_foton"].items())
        print(f"{clave:16s} N={e['fotones']:>9,}  balance {e['balance']:.0e}  {txt}")
    print("\nCristalino, gantry inclinado / recto (misma fluencia por cm): "
          f"{dosis(datos, 'inclinacion_20', 'cristalino', True)[0] / dosis(datos, 'inclinacion_0', 'cristalino', True)[0]:.3f}")


if __name__ == "__main__":
    if RAPIDO:
        JSON, MAPAS = SALIDA_R / "resultados_rapido.json", SALIDA_R / "mapas_rapido.npz"
    ph = construir_cabeza(VOXEL)
    datos = cargar_o_calcular(JSON, calcular)
    plt.rcParams.update({"font.size": 11})
    figura_fantoma(ph)
    figura_radiografias(ph)
    figura_energia(datos)
    figura_posicion(datos)
    figura_direccion(datos)
    figura_inclinacion(datos, ph)
    animaciones(ph)
    imprimir(datos)
    print(f"Figuras en {SALIDA_F.relative_to(RAIZ)}/")
