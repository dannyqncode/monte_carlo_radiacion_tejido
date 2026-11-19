
import os
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

# Localizar el proyecto científico original
RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
RUTA_SRC = RAIZ_PROYECTO / "src"

if str(RUTA_SRC) not in sys.path:
    sys.path.insert(0, str(RUTA_SRC))

if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

# Importar el motor Monte Carlo original
import numpy as np

from simulacion import ConfiguracionSimulacion, simular
from materiales import cargar_material, materiales_disponibles

# Funciones para generar las trayectorias reales de los fotones
from animacion import NOMBRES, trayectorias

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


# Parámetros que recibirá la plataforma
class SolicitudSimulacion(BaseModel):
    energia_kev: float = Field(default=60.0, gt=0)
    n_fotones: int = Field(default=1000, ge=2, le=100000)
    material: str = "agua"
    espesor_cm: float = Field(default=10.0, gt=0, le=100)
    semilla: int = 12345
    voxeles: tuple[int, int, int] = (20, 20, 50)
    radio_haz_cm: float = Field(default=1.0, gt=0)
    n_trayectorias: int = Field(default=30, ge=0, le=100)

class SolicitudComparacion(BaseModel):
    energia_kev: float = Field(default=60.0, gt=0)
    n_fotones: int = Field(default=10000, ge=2, le=20000)
    espesor_cm: float = Field(default=10.0, gt=0, le=100)
    semilla: int = 12345


def validacion_beer_lambert(resultado, material, energia_kev, espesor_cm, n_puntos=20):
    """Fotones primarios sin colisión frente a la ley de Beer-Lambert, I/I0 = exp(-mu z).

    Fracción de historias cuya primera interacción ocurre más allá de z, con su
    incertidumbre binomial sqrt(p (1 - p) / N).
    """
    mu = cargar_material(material).coef_lineal(energia_kev)
    z_primera = resultado.z_primera_interaccion
    n = len(z_primera)
    z = np.linspace(0, espesor_cm, n_puntos + 1)[1:]
    simulado = np.array([(z_primera > zi).mean() for zi in z])
    teorico = np.exp(-mu * z)
    sigma = np.sqrt(teorico * (1 - teorico) / n)
    # Prueba única e independiente: primarios que atraviesan todo el espesor sin
    # interactuar (los puntos de la curva están correlacionados entre sí).
    t_sim = float(np.isinf(z_primera).mean())
    t_teo = float(np.exp(-mu * espesor_cm))
    t_sigma = float(np.sqrt(t_teo * (1 - t_teo) / n))
    return {
        "mu_cm": mu,
        "z_cm": z.tolist(),
        "simulado": simulado.tolist(),
        "teorico": teorico.tolist(),
        "sigma": sigma.tolist(),
        "transmision_simulada": t_sim,
        "transmision_teorica": t_teo,
        "transmision_z_score": (t_sim - t_teo) / t_sigma if t_sigma > 0 else 0.0,
    }


class SolicitudTrayectorias(BaseModel):
    energia_kev: float = Field(default=60.0, gt=0)
    n_fotones: int = Field(default=30, ge=1, le=100)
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


# Ejecutar una simulación Monte Carlo
@app.post("/simular")
def ejecutar_simulacion(solicitud: SolicitudSimulacion):

    if solicitud.material not in materiales_disponibles():
        raise HTTPException(
            status_code=400,
            detail="Material no disponible"
        )

    
    try:
        configuracion = ConfiguracionSimulacion(
            energia_kev=solicitud.energia_kev,
            n_fotones=solicitud.n_fotones,
            semilla=solicitud.semilla,
            capas=[(solicitud.material, solicitud.espesor_cm)],
            voxeles=solicitud.voxeles,
            radio_haz_cm=solicitud.radio_haz_cm,
            n_trayectorias=min(
                solicitud.n_trayectorias,
                solicitud.n_fotones
            )
        )

        # Ejecutar el motor Monte Carlo original
        resultado = simular(configuracion)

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
            resultado, solicitud.material, solicitud.energia_kev, solicitud.espesor_cm
        )


        return resumen

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

# Comparar los cuatro tejidos con los mismos parámetros
@app.post("/comparar")
def comparar_tejidos(solicitud: SolicitudComparacion):
    try:
        respuesta = {}
        for material in materiales_disponibles():
            resultado = simular(ConfiguracionSimulacion(
                energia_kev=solicitud.energia_kev,
                n_fotones=solicitud.n_fotones,
                semilla=solicitud.semilla,
                capas=[(material, solicitud.espesor_cm)],
                voxeles=(1, 1, 50),  # solo se usa el perfil D(z): basta una columna
                n_trayectorias=0,
            ))
            resumen = resultado.resumen()
            z, dosis, incertidumbre = resultado.perfil_z()
            datos_material = cargar_material(material)
            mu = datos_material.coef_lineal(solicitud.energia_kev)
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
        respuesta = {}

        for material in NOMBRES:
            fotones, inicio, n_frames, terminaciones = trayectorias(
                material,
                solicitud.n_fotones,
                solicitud.energia_kev,
                solicitud.semilla
            )

            respuesta[material] = {
                "nombre": NOMBRES[material],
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

        return respuesta

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )