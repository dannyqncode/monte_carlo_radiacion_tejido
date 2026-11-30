
import math
import os
import sys
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from fastapi.middleware.cors import CORSMiddleware

# Localizar el proyecto científico original
RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
RUTA_SRC = RAIZ_PROYECTO / "src"

if str(RUTA_SRC) not in sys.path:
    sys.path.insert(0, str(RUTA_SRC))

if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

if str(Path(__file__).parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).parent))

# Importar el motor Monte Carlo original
import numpy as np

from simulacion import ConfiguracionSimulacion, simular
from materiales import cargar_material, materiales_disponibles

# Funciones para generar las trayectorias reales de los fotones
from animacion import NOMBRES, trayectorias
from anatomia import PARTES_ANATOMICAS
from trabajos import Trabajos
import casos
from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title="Monte Carlo Radiación en Tejido",
    description="Plataforma web de simulación Monte Carlo de fotones.",
    version="1.0.0"
)

# Direcciones desde las que se permite usar la API. En la nube se definen con la
# variable de entorno ORIGENES_PERMITIDOS (separadas por comas).
ORIGENES_PERMITIDOS = os.environ.get(
    "ORIGENES_PERMITIDOS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGENES_PERMITIDOS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_VOXELES = 50_000
MAX_CAPAS = 20
MAX_ESPESOR_CM = 100
trabajos = Trabajos()


@app.exception_handler(RequestValidationError)
def parametros_invalidos(_, error):
    campos = sorted({str(e["loc"][1]) for e in error.errors() if len(e["loc"]) > 1})
    return JSONResponse(status_code=422, content={"detail": f"Valor no válido en: {', '.join(campos)}"})


class CapaSolicitud(BaseModel):
    material: str
    espesor_cm: float = Field(gt=0, le=MAX_ESPESOR_CM)


class SolicitudHaz(BaseModel):
    energia_kev: float = Field(default=60.0, gt=0)
    lado_cm: float = Field(default=10.0, ge=2, le=100)
    radio_haz_cm: float = Field(default=1.0, gt=0)
    corte_kev: float = Field(default=1.0, ge=1, le=300)
    modelo_rayleigh: Literal["thomson", "omitir"] = "thomson"

    def opciones(self):
        if self.corte_kev > self.energia_kev:
            raise ValueError("el corte de energía no puede superar la energía del haz")
        return {"radio_haz_cm": self.radio_haz_cm, "corte_kev": self.corte_kev,
                "modelo_rayleigh": self.modelo_rayleigh}


class SolicitudPhantom(SolicitudHaz):
    capas: list[CapaSolicitud] = Field(
        default_factory=lambda: [CapaSolicitud(material="agua", espesor_cm=10.0)],
        min_length=1, max_length=MAX_CAPAS
    )

    @field_validator("capas")
    @classmethod
    def validar_capas(cls, capas):
        if any(c.material not in materiales_disponibles() for c in capas):
            raise ValueError("material no disponible")
        if sum(c.espesor_cm for c in capas) > MAX_ESPESOR_CM:
            raise ValueError(f"el espesor total supera {MAX_ESPESOR_CM} cm")
        return capas

    def lista_capas(self):
        return [(c.material, c.espesor_cm) for c in self.capas]


# Parámetros que recibirá la plataforma
class SolicitudSimulacion(SolicitudPhantom):
    n_fotones: int = Field(default=1000, ge=2, le=100000)
    semilla: int = 12345
    voxeles: tuple[int, int, int] = (20, 20, 50)
    n_trayectorias: int = Field(default=30, ge=0, le=100)

    @field_validator("voxeles")
    @classmethod
    def limitar_voxeles(cls, v):
        if min(v) < 1 or math.prod(v) > MAX_VOXELES:
            raise ValueError(f"la malla debe tener entre 1 y {MAX_VOXELES} vóxeles")
        return v

class SolicitudComparacion(SolicitudHaz):
    n_fotones: int = Field(default=10000, ge=2, le=20000)
    espesor_cm: float = Field(default=10.0, gt=0, le=100)
    semilla: int = 12345


def mu_modelo(material, energia_kev, modelo_rayleigh):
    """mu total en 1/cm; sin el término coherente si Rayleigh está omitido."""
    coherente, incoherente, fotoelectrico = cargar_material(material).coeficientes_lineales(energia_kev)
    return (0.0 if modelo_rayleigh == "omitir" else coherente) + incoherente + fotoelectrico


def validacion_beer_lambert(resultado, capas, energia_kev, modelo_rayleigh="thomson", n_puntos=20):
    """Primarios sin colisión frente a Beer-Lambert por capas, I/I0 = exp(-suma mu_i e_i).

    Fracción de historias cuya primera interacción ocurre más allá de z, con su
    incertidumbre binomial sqrt(p (1 - p) / N).
    """
    espesores = np.array([e for _, e in capas])
    mus = np.array([mu_modelo(m, energia_kev, modelo_rayleigh) for m, _ in capas])
    inicios = np.concatenate([[0.0], np.cumsum(espesores)[:-1]])
    espesor_cm = float(espesores.sum())
    tau_total = float((mus * espesores).sum())
    z_primera = resultado.z_primera_interaccion
    n = len(z_primera)
    z = np.linspace(0, espesor_cm, n_puntos + 1)[1:]
    simulado = np.array([(z_primera > zi).mean() for zi in z])
    teorico = np.exp([-(mus * np.clip(zi - inicios, 0, espesores)).sum() for zi in z])
    sigma = np.sqrt(teorico * (1 - teorico) / n)
    # Prueba única e independiente: primarios que atraviesan todo el espesor sin
    # interactuar (los puntos de la curva están correlacionados entre sí).
    t_sim = float(np.isinf(z_primera).mean())
    t_teo = float(np.exp(-tau_total))
    t_sigma = float(np.sqrt(t_teo * (1 - t_teo) / n))
    return {
        "mu_cm": tau_total / espesor_cm,
        "n_capas": len(capas),
        "z_cm": z.tolist(),
        "simulado": simulado.tolist(),
        "teorico": teorico.tolist(),
        "sigma": sigma.tolist(),
        "transmision_simulada": t_sim,
        "transmision_teorica": t_teo,
        "transmision_z_score": (t_sim - t_teo) / t_sigma if t_sigma > 0 else 0.0,
    }


class SolicitudTrayectorias(SolicitudPhantom):
    n_fotones: int = Field(default=30, ge=2, le=100)
    semilla: int = 12345


@app.get("/")
def inicio():
    return {
        "mensaje": "Bienvenido a Monte Carlo Radiación en Tejido",
        "estado": "Servidor funcionando"
    }


@app.get("/health")
def health():
    return {"estado": "activo"}


@app.get("/materiales")
def listar_materiales():
    return {
        "materiales": materiales_disponibles()
    }


@app.get("/anatomia")
def listar_anatomia():
    return {"partes": PARTES_ANATOMICAS}


@app.get("/casos")
def casos_calculados():
    return {"muslo": casos.muslo(), "craneo": casos.craneo(), "otras": casos.otras(),
            "visor_materiales": (RAIZ_PROYECTO / "figuras" / "visores_3d" / "materiales_y_muslo.html").exists()}


# Figuras y visores 3D generados por partes/ (solo lectura)
for carpeta in ("anatomia", "visores_3d"):
    app.mount(f"/figuras/{carpeta}", StaticFiles(directory=RAIZ_PROYECTO / "figuras" / carpeta, check_dir=False),
              name=f"figuras_{carpeta}")


def calcular_simulacion(solicitud, progreso=None):
    capas = solicitud.lista_capas()
    configuracion = ConfiguracionSimulacion(
        energia_kev=solicitud.energia_kev,
        n_fotones=solicitud.n_fotones,
        semilla=solicitud.semilla,
        capas=capas,
        lado_x_cm=solicitud.lado_cm,
        lado_y_cm=solicitud.lado_cm,
        voxeles=solicitud.voxeles,
        n_trayectorias=min(
            solicitud.n_trayectorias,
            solicitud.n_fotones
        ),
        **solicitud.opciones()
    )

    # Ejecutar el motor Monte Carlo original
    resultado = simular(configuracion, progreso)

    # Obtener el resumen general
    resumen = resultado.resumen()

    # Obtener el perfil de dosis en profundidad
    z, dosis, incertidumbre = resultado.perfil_z()

    # Incorporar los datos científicos a la respuesta web
    resumen["perfil_z"] = {
        "profundidad_cm": z.tolist(),
        "dosis_gy_por_foton": dosis.tolist(),
        "incertidumbre_gy_por_foton": incertidumbre.tolist()
    }

    # Obtener el mapa bidimensional de dosis
    dosis_xy, incertidumbre_xy = resultado.mapa_xy()

    # Calcular los centros de los vóxeles en X e Y
    x = (
        resultado.malla.bordes_x[:-1]
        + resultado.malla.bordes_x[1:]
    ) / 2

    y = (
        resultado.malla.bordes_y[:-1]
        + resultado.malla.bordes_y[1:]
    ) / 2

    # Incorporar el mapa XY a la respuesta web (matrices indexadas [ix][iy])
    resumen["mapa_xy"] = {
        "x_cm": x.tolist(),
        "y_cm": y.tolist(),
        "dosis_gy_por_foton": dosis_xy.tolist(),
        "incertidumbre_gy_por_foton": incertidumbre_xy.tolist()
    }

    # Obtener la distribución tridimensional de dosis
    dosis_3d, incertidumbre_3d = resultado.dosis_3d()

    # Incorporar los cortes de profundidad a la respuesta web.
    # Las matrices se indexan [ix][iy][iz]; z_cm es el centro de cada corte
    # (depende del espesor, no siempre es 10 cm / 50).
    resumen["cortes_profundidad"] = {
        "z_cm": resultado.malla.centros[2].tolist(),
        "dosis_gy_por_foton": dosis_3d.tolist(),
        "incertidumbre_gy_por_foton": incertidumbre_3d.tolist()
    }

    # Validación en vivo: primarios sin colisión frente a Beer-Lambert
    resumen["beer_lambert"] = validacion_beer_lambert(
        resultado, capas, solicitud.energia_kev, solicitud.modelo_rayleigh
    )
    return resumen


# Ejecutar una simulación Monte Carlo
@app.post("/simular")
def ejecutar_simulacion(solicitud: SolicitudSimulacion):
    try:
        return calcular_simulacion(solicitud)
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.post("/simulaciones", status_code=202)
def iniciar_simulacion(solicitud: SolicitudSimulacion):
    try:
        solicitud.opciones()
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    trabajo = trabajos.crear(solicitud.n_fotones, lambda progreso: calcular_simulacion(solicitud, progreso))
    if trabajo is None:
        raise HTTPException(status_code=429, detail="El servidor está ocupado. Inténtalo en unos segundos.")
    return {"id": trabajo.id, "total": trabajo.total}


@app.get("/simulaciones/{id_trabajo}")
def estado_simulacion(id_trabajo: str):
    t = trabajos.consultar(id_trabajo)
    if t is None:
        raise HTTPException(status_code=404, detail="La simulación ya no está disponible.")
    transcurrido = (t.fin or time.monotonic()) - t.inicio if t.inicio else 0.0
    return {"estado": t.estado, "hechos": t.hechos, "total": t.total, "transcurrido_s": transcurrido,
            "error": t.error, "resultado": t.resultado if t.estado == "terminado" else None}


@app.delete("/simulaciones/{id_trabajo}")
def cancelar_simulacion(id_trabajo: str):
    t = trabajos.cancelar(id_trabajo)
    if t is None:
        raise HTTPException(status_code=404, detail="La simulación ya no está disponible.")
    return {"estado": t.estado}


# Comparar los cuatro tejidos con los mismos parámetros
@app.post("/comparar")
def comparar_tejidos(solicitud: SolicitudComparacion):
    try:
        respuesta = {}
        opciones = solicitud.opciones()
        for material in materiales_disponibles():
            resultado = simular(ConfiguracionSimulacion(
                energia_kev=solicitud.energia_kev,
                n_fotones=solicitud.n_fotones,
                semilla=solicitud.semilla,
                capas=[(material, solicitud.espesor_cm)],
                lado_x_cm=solicitud.lado_cm,
                lado_y_cm=solicitud.lado_cm,
                voxeles=(1, 1, 50),  # solo se usa el perfil D(z): basta una columna
                n_trayectorias=0,
                **opciones,
            ))
            resumen = resultado.resumen()
            z, dosis, incertidumbre = resultado.perfil_z()
            datos_material = cargar_material(material)
            mu = mu_modelo(material, solicitud.energia_kev, solicitud.modelo_rayleigh)
            n = solicitud.n_fotones
            respuesta[material] = {
                "nombre": NOMBRES.get(material, material),
                "densidad_g_cm3": datos_material.densidad,
                "mu_cm": mu,
                "prob_fotoelectrica": datos_material.coef_lineal(solicitud.energia_kev, "fotoelectrico") / mu,
                "energia_depositada_kev": resumen["energia_depositada_media_por_foton_kev"],
                "error_estandar_kev": resumen["error_estandar_kev"],
                "fraccion_energia": resumen["energia_depositada_media_por_foton_kev"] / solicitud.energia_kev,
                "dosis_media_gy_por_foton": resumen["dosis_media_phantom_gy_por_foton"],
                "absorbidos": resultado.terminaciones["absorbido"] / n,
                "transmitidos": resultado.escapes["transmitidos_z_max"] / n,
                "retrodispersados": resultado.escapes["retrodispersados_z0"] / n,
                "laterales": resultado.escapes["laterales"] / n,
                "perfil_z": {
                    "profundidad_cm": z.tolist(),
                    "dosis_gy_por_foton": dosis.tolist(),
                    "incertidumbre_gy_por_foton": incertidumbre.tolist(),
                },
            }
        return respuesta

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/trayectorias-3d")
def obtener_trayectorias_3d(solicitud: SolicitudTrayectorias):

    try:
        capas = solicitud.lista_capas()
        fotones, inicio, n_frames, terminaciones = trayectorias(
            capas[0][0],
            solicitud.n_fotones,
            solicitud.energia_kev,
            solicitud.semilla,
            capas,
            solicitud.lado_cm,
            **solicitud.opciones()
        )

        return {
            "capas": [{"material": m, "espesor_cm": e} for m, e in capas],
            "lado_cm": solicitud.lado_cm,
            "radio_haz_cm": solicitud.radio_haz_cm,
            "inicio": inicio,
            "n_frames": n_frames,
            "terminaciones": terminaciones,
            "fotones": [
                {
                    "xyz": f["xyz"].tolist(),
                    "energia_kev": f["E"].tolist(),
                    "eventos": f["eventos"],
                    "distancia_cm": f["s"].tolist(),
                    "final": f["final"]
                }
                for f in fotones
            ]
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )