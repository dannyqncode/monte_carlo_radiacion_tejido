"""Utilidades compartidas por los casos anatómicos de partes/."""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")

GRIS, REJILLA = "#52514e", "#e4e3df"


def estilo(ax):
    ax.grid(True, color=REJILLA, linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)


def cargar_o_calcular(archivo_json: Path, calcular):
    """Reutiliza los resultados guardados salvo que se pida --recalcular."""
    if archivo_json.exists() and "--recalcular" not in sys.argv:
        return json.loads(archivo_json.read_text(encoding="utf-8"))
    datos = calcular()
    archivo_json.parent.mkdir(parents=True, exist_ok=True)
    archivo_json.write_text(json.dumps(datos, indent=1, ensure_ascii=False), encoding="utf-8")
    return datos
