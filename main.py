"""Punto de entrada del motor Monte Carlo de fotones.

Ejemplos:
    python main.py                      (abre una ventana para elegir material y número de fotones)
    python main.py --energia 30 --fotones 20000 --semilla 1
    python main.py --capas "adiposo:1,musculo:3,hueso_cortical:1,musculo:5"
    python main.py --validar
"""

import argparse
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")  # solo guardar figuras, sin ventanas

from dialogo import miles  # noqa: E402
from graficas import figuras_simulacion  # noqa: E402
from phantom import leer_capas  # noqa: E402
from simulacion import ConfiguracionSimulacion, SimulacionCancelada, simular  # noqa: E402


def argumentos():
    p = argparse.ArgumentParser(description="Simulación Monte Carlo de fotones en un phantom de capas.")
    p.add_argument("--energia", type=float, default=60.0, help="energía inicial (keV), 1-300")
    p.add_argument("--fotones", type=int, default=None,
                   help="número de historias (si no se indica, se pide en un cuadro de diálogo)")
    p.add_argument("--semilla", type=int, default=12345)
    p.add_argument("--capas", default=None,
                   help='"material:espesor_cm,..." desde z = 0 (si no se indica, se elige el material en una ventana)')
    p.add_argument("--voxeles", type=int, nargs=3, default=(20, 20, 50), metavar=("NX", "NY", "NZ"))
    p.add_argument("--radio-haz", type=float, default=1.0, help="radio del haz (cm)")
    p.add_argument("--corte", type=float, default=1.0, help="energía de corte (keV)")
    p.add_argument("--max-interacciones", type=int, default=1000)
    p.add_argument("--rayleigh", choices=("thomson", "omitir"), default="thomson")
    p.add_argument("--trayectorias", type=int, default=30, help="historias cuya trayectoria se dibuja")
    p.add_argument("--nombre", default=None, help="nombre de la subcarpeta de salida (dentro de la carpeta del material)")
    p.add_argument("--validar", action="store_true", help="ejecuta las validaciones físicas y numéricas")
    return p.parse_args()


def carpeta_salida(capas: list[tuple[str, float]], energia_kev: float, n_fotones: int, nombre: str | None = None) -> str:
    """Ruta relativa 'material/simulación' dentro de resultados/ y figuras/.

    Un solo material va a su carpeta (agua/60keV_N10000); varias capas van a multicapa/.
    """
    if len(capas) == 1:
        material, espesor = capas[0]
        grupo = material
        sim = f"{energia_kev:g}keV_N{n_fotones}" if espesor == 10 else f"{espesor:g}cm_{energia_kev:g}keV_N{n_fotones}"
    else:
        grupo = "multicapa"
        sim = "_".join(f"{m}{e:g}" for m, e in capas) + f"_{energia_kev:g}keV_N{n_fotones}"
    return f"{grupo}/{nombre or sim}"


def main():
    args = argumentos()
    if args.validar:
        from validacion import ejecutar_validaciones
        ejecutar_validaciones(RAIZ / "resultados" / "validacion", RAIZ / "figuras" / "validacion")
        return

    interactivo = args.capas is None or args.fotones is None
    if interactivo:
        from dialogo import ESPESOR_CM, pedir_configuracion
        eleccion = pedir_configuracion(pedir_material=args.capas is None, pedir_fotones=args.fotones is None)
        if eleccion is None:
            print("Simulación cancelada.")
            return
        material, n = eleccion
        args.capas = args.capas or f"{material}:{ESPESOR_CM:g}"
        args.fotones = args.fotones or n

    config = ConfiguracionSimulacion(
        energia_kev=args.energia, n_fotones=args.fotones, semilla=args.semilla, capas=leer_capas(args.capas),
        voxeles=tuple(args.voxeles), radio_haz_cm=args.radio_haz, corte_kev=args.corte,
        max_interacciones=args.max_interacciones, modelo_rayleigh=args.rayleigh, n_trayectorias=args.trayectorias)
    nombre = carpeta_salida(config.capas, args.energia, args.fotones, args.nombre)
    medio = " + ".join(f"{mat} ({esp:g} cm)" for mat, esp in config.capas)
    titulo = f"Simulando {miles(config.n_fotones)} fotones de {config.energia_kev:g} keV en {medio}"

    ventana = None
    if interactivo:
        from dialogo import VentanaProgreso
        ventana = VentanaProgreso(titulo)
    print(titulo)
    inicio = time.perf_counter()

    def avance(hechos, total):
        segundos = time.perf_counter() - inicio
        barra_terminal(hechos, total, segundos)
        if ventana:
            ventana.actualizar(hechos, total, segundos)

    try:
        resultado = simular(config, progreso=avance)
        if ventana:
            ventana.estado("Guardando resultados y generando figuras ...")
        print("Guardando resultados y generando figuras ...")
        resumen = resultado.resumen()
        resultado.guardar(RAIZ / "resultados" / nombre)
        figuras = figuras_simulacion(resultado, RAIZ / "figuras" / nombre)
    except SimulacionCancelada:
        print("\nSimulación cancelada: se cerró la ventana de progreso.")
        return
    except Exception as e:
        print(f"\nLA SIMULACIÓN FALLÓ: {e}")
        if ventana:
            ventana.error(str(e))
        raise

    b = resumen["balance_kev"]
    print(f"Phantom: {resumen['phantom']}")
    print(f"Tiempo: {resumen['tiempo_s']:.1f} s")
    print(f"Eventos: {resumen['eventos']}")
    print(f"Terminaciones: {resumen['terminaciones']}")
    print(f"Escapes: {resumen['escapes']}")
    print(f"Fotones con al menos una dispersión: {resumen['fotones_con_dispersion']}")
    print("Balance (keV): " + json.dumps({k: round(v, 3) for k, v in b.items()}))
    print(f"Error relativo del balance: {resumen['balance_error_relativo']:.2e}")
    print(f"Energía depositada por fotón: {resumen['energia_depositada_media_por_foton_kev']:.4f} "
          f"± {resumen['error_estandar_kev']:.4f} keV ({100 * resumen['incertidumbre_relativa']:.2f} %)")
    print(f"Dosis media en el phantom: {resumen['dosis_media_phantom_gy_por_foton']:.4e} Gy por fotón")
    print(f"AVISO: {resumen['aproximacion']}")
    print(f"Resultados: resultados/{nombre}/   Figuras: figuras/{nombre}/ ({', '.join(figuras)})")
    print("\n*** Simulación completada con éxito ***")

    if ventana:
        ventana.exito(
            f"Material: {resumen['phantom']}\n"
            f"Fotones: {miles(config.n_fotones)}   Tiempo: {resumen['tiempo_s']:.1f} s\n"
            f"Absorbidos: {miles(resumen['terminaciones']['absorbido'])}   "
            f"Escapados: {miles(resumen['terminaciones']['escapado'])}\n"
            f"Energía depositada por fotón: {resumen['energia_depositada_media_por_foton_kev']:.2f} "
            f"± {resumen['error_estandar_kev']:.2f} keV\n"
            f"Balance de energía: error relativo {resumen['balance_error_relativo']:.1e}\n\n"
            f"Resultados: resultados/{nombre}/\nFiguras: figuras/{nombre}/",
            carpeta_figuras=RAIZ / "figuras" / nombre)


def barra_terminal(hechos: int, total: int, segundos: float, ancho: int = 30) -> None:
    llenos = ancho * hechos // total
    restante = segundos * (total - hechos) / hechos if hechos else 0
    print(f"\r  [{'#' * llenos}{'.' * (ancho - llenos)}] {100 * hechos / total:5.1f} %  "
          f"{hechos}/{total} fotones  {segundos:5.1f} s  faltan ~{restante:4.0f} s ",
          end="", flush=True)
    if hechos == total:
        print()


if __name__ == "__main__":
    main()
