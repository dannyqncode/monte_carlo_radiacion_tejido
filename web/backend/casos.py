"""Resultados ya calculados de los casos de partes/ (no se simulan en la web)."""
import json
from functools import lru_cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ANATOMIA = RAIZ / "resultados" / "anatomia"
ORGANOS = {"cristalino": "Cristalino", "retina": "Retina", "humor_vitreo": "Humor vítreo", "cerebro": "Cerebro"}


def _leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def _animaciones(parte):
    carpeta = RAIZ / "figuras" / "anatomia" / parte / "animacion"
    return {"gifs": [f.name for f in sorted(carpeta.glob("*.gif"))], "visor": (carpeta / "visor_3d.html").exists()}


@lru_cache(maxsize=None)
def _cobertura_cerebro(voxel, z_min, z_max, ancho, inclinacion):
    """Fracción del volumen del cerebro que queda dentro de la franja barrida."""
    import numpy as np
    from cabeza import construir_cabeza
    ph = construir_cabeza(voxel)
    _, y, z = ph.centros()
    por_yz = (ph.organos == ph.organo("cerebro")).sum(axis=0)
    a = np.radians(inclinacion)
    w = z[None, :] * np.cos(a) - y[:, None] * np.sin(a)
    return float(por_yz[(w >= z_min - ancho / 2) & (w <= z_max + ancho / 2)].sum() / por_yz.sum())


def otras():
    """Corridas de 10^6 fotones con varias capas o con un haz de radio distinto de 1 cm."""
    filas = []
    for ruta in sorted([*(RAIZ / "resultados" / "multicapa").glob("*/resumen.json"),
                        *(RAIZ / "resultados" / "materiales").glob("*/R*/resumen.json"),
                        RAIZ / "resultados" / "materiales" / "agua" / "60keV_N1000000" / "resumen.json"]):
        r = _leer(ruta)
        if r is None or r["configuracion"]["n_fotones"] != 1_000_000:
            continue
        c, n = r["configuracion"], r["configuracion"]["n_fotones"]
        filas.append({"capas": c["capas"], "energia_kev": c["energia_kev"], "radio_cm": c["radio_haz_cm"],
                      "edep_kev": r["energia_depositada_media_por_foton_kev"], "error_kev": r["error_estandar_kev"],
                      **{k: v / n for k, v in r["escapes"].items()}})
    return filas


def muslo():
    d = _leer(ANATOMIA / "muslo" / "dosis_por_capa.json")
    if d is None:
        return None
    energias = sorted({float(k.split("_")[0]) for k in d["casos"]})
    casos = {f"{e:g}": {f: {k: d["casos"][f"{e:g}_{f}"][k] for k in ("dosis_capa", "error_capa", "edep_kev",
                                                                       "edep_error_kev", "perfil")}
                         for f in ("con", "sin")} for e in energias}
    return {"capas": d["capas"], "nombres": d["nombres"], "lado_cm": d["lado_cm"], "energias": energias,
            "bordes_cm": d["bordes_figura"], "historias": d["lotes"] * d["historias_por_lote"], "casos": casos,
            "animacion": _animaciones("muslo")}


def craneo():
    d = _leer(ANATOMIA / "craneo" / "resultados.json")
    if d is None:
        return None
    from cabeza import CRISTALINO, OJO_Z, RADIO_OJO
    from fuente_tc import HazTC
    esc = d["escenarios"]

    def grupo(prefijo):
        return {k[len(prefijo):]: {"haz": e["haz"], "fotones": e["fotones"], "barrido_cm": e["longitud_barrido_cm"],
                                   "dosis": e["dosis_gy_por_foton"]}
                for k, e in esc.items() if k.startswith(prefijo)}

    def cobertura(e):
        h = HazTC(**e["haz"])
        return _cobertura_cerebro(d["voxel_cm"], h.z_min_cm, h.z_max_cm, h.ancho_corte_cm, h.inclinacion_grados)

    return {"organos": ORGANOS, "voxel_cm": d["voxel_cm"],
            "masas_g": {o: d["masas_g"][o] for o in ORGANOS if o in d["masas_g"]},
            "ojo": {"z_cm": OJO_Z, "radio_cm": RADIO_OJO, "cristalino_semieje_z_cm": CRISTALINO["semiejes"][2]},
            "energia": grupo("energia_"), "posicion": grupo("posicion_"), "direccion": grupo("direccion_"),
            "inclinacion": grupo("inclinacion_"),
            "cobertura_cerebro": {k[12:]: cobertura(e) for k, e in esc.items() if k.startswith("inclinacion_")},
            "n_escenarios": len(esc), "fotones_total": sum(e["fotones"] for e in esc.values()),
            "figuras": [f.name for f in sorted((RAIZ / "figuras" / "anatomia" / "craneo").glob("*.png"))],
            "animacion": _animaciones("craneo")}
