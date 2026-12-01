
import argparse
import json
import math
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

import matplotlib

matplotlib.use("Agg")

from dialogo import miles
from graficas import figuras_simulacion
from materiales import materiales_disponibles
from phantom import leer_capas
from simulacion import ConfiguracionSimulacion, SimulacionCancelada, simular


def argumentos(argv=None):
    p = argparse.ArgumentParser(description="Simulación Monte Carlo de fotones en un phantom de capas.")
    p.add_argument("--energia", type=float, default=None,
                   help="energía inicial (keV), 1-300 (sin ventana, 60 si no se indica)")
    p.add_argument("--fotones", type=int, default=None,
                   help="número de historias (si no se indica, se pide en un cuadro de diálogo)")
    p.add_argument("--semilla", type=int, default=12345)
    p.add_argument("--capas", default=None,
                   help='"material:espesor_cm,..." desde z = 0 (si no se indica, se elige el material en una ventana)')
    p.add_argument("--lado", type=float, nargs="+", default=None, metavar="CM",
                   help="tamaño lateral del bloque: un valor (x = y) o dos (x y); 10 cm si no se indica")
    p.add_argument("--voxeles", type=int, nargs=3, default=(20, 20, 50), metavar=("NX", "NY", "NZ"))
    p.add_argument("--radio-haz", type=float, default=None,
                   help="radio del haz (cm); 1 cm si no se indica")
    p.add_argument("--corte", type=float, default=1.0, help="energía de corte (keV)")
    p.add_argument("--max-interacciones", type=int, default=1000)
    p.add_argument("--rayleigh", choices=("thomson", "omitir"), default="thomson")
    p.add_argument("--trayectorias", type=int, default=30, help="historias cuya trayectoria se dibuja")
    p.add_argument("--nombre", default=None, help="nombre de la subcarpeta de salida (dentro de la carpeta del material)")
    p.add_argument("--validar", action="store_true", help="ejecuta las validaciones físicas y numéricas")
    a = p.parse_args(argv)
    if a.energia is not None and not 1 <= a.energia <= 300:
        p.error("--energia debe estar entre 1 y 300 keV")
    if a.fotones is not None and a.fotones < 2:
        p.error("--fotones debe ser al menos 2")
    if a.semilla < 0:
        p.error("--semilla no puede ser negativa")
    if min(a.voxeles) < 1:
        p.error("--voxeles debe tener al menos un vóxel por eje")
    if a.max_interacciones < 1:
        p.error("--max-interacciones debe ser al menos 1")
    if a.trayectorias < 0:
        p.error("--trayectorias no puede ser negativo")
    if not 1 <= a.corte <= (300 if a.energia is None else a.energia):
        p.error("--corte debe estar entre 1 keV y la energía del haz")
    if a.nombre is not None and (a.nombre in ("", ".", "..") or any(c in '<>:"/\\|?*' for c in a.nombre)):
        p.error("--nombre debe ser un nombre de carpeta, sin rutas")
    radio = 1.0 if a.radio_haz is None else a.radio_haz
    if not (math.isfinite(radio) and radio > 0):
        p.error("--radio-haz debe ser mayor que 0 cm")
    if a.capas is not None:
        try:
            capas = leer_capas(a.capas)
        except ValueError:
            p.error('--capas debe tener la forma "material:espesor,..."')
        for material, espesor in capas:
            if material not in materiales_disponibles():
                p.error(f"material desconocido: {material}")
            if not (math.isfinite(espesor) and espesor > 0):
                p.error(f"el espesor de {material} debe ser mayor que 0 cm")
    if a.lado is not None:
        if len(a.lado) > 2:
            p.error("--lado admite uno o dos valores")
        a.lado = (a.lado[0], a.lado[-1])
        if not all(math.isfinite(l) and l > 0 for l in a.lado):
            p.error("--lado debe ser mayor que 0 cm")
        if radio > min(a.lado) / 2:
            p.error(f"el haz (diámetro {2 * radio:g} cm) es más ancho que el bloque")
    return a


def parte_anatomica(capas, lado_x_cm, lado_y_cm) -> str | None:
    """Nombre de la parte del cuerpo de partes/ cuyas capas y tamaño coinciden, si hay alguna."""
    from partes import muslo
    for nombre, mod in (("muslo", muslo),):
        if [(m, float(e)) for m, e in capas] == [(m, float(e)) for m, e in mod.CAPAS] and lado_x_cm == lado_y_cm == mod.LADO:
            return nombre
    return None


def carpeta_salida(capas: list[tuple[str, float]], energia_kev: float, n_fotones: int, nombre: str | None = None,
                   lado_x_cm: float = 10.0, lado_y_cm: float = 10.0, radio_haz_cm: float = 1.0) -> str:
    """Ruta relativa 'grupo/simulación' dentro de resultados/ y figuras/.

    Un solo material va a materiales/<material>/ (materiales/agua/60keV_N10000); varias capas van a
    multicapa/, salvo que coincidan con una parte del cuerpo de partes/ (anatomia/muslo/60keV_N1000000).
    Un tamaño lateral distinto de 10 cm añade un prefijo (lado20x15_60keV_N10000),
    y un radio de haz distinto de 1 cm otro (R2cm_60keV_N10000).
    """
    parte = parte_anatomica(capas, lado_x_cm, lado_y_cm)
    if parte:
        sim = f"{energia_kev:g}keV_N{n_fotones}"
        if radio_haz_cm != 1:
            sim = f"R{radio_haz_cm:.10g}cm_{sim}"
        return f"anatomia/{parte}/{nombre or sim}"
    if len(capas) == 1:
        material, espesor = capas[0]
        grupo = f"materiales/{material}"
        sim = f"{energia_kev:g}keV_N{n_fotones}" if espesor == 10 else f"{espesor:g}cm_{energia_kev:g}keV_N{n_fotones}"
    else:
        grupo = "multicapa"
        sim = "_".join(f"{m}{e:g}" for m, e in capas) + f"_{energia_kev:g}keV_N{n_fotones}"
    if (lado_x_cm, lado_y_cm) != (10, 10):
        sim = f"lado{lado_x_cm:.10g}x{lado_y_cm:.10g}_{sim}"
    if radio_haz_cm != 1:
        sim = f"R{radio_haz_cm:.10g}cm_{sim}"
    return f"{grupo}/{nombre or sim}"


def main():
    args = argumentos()
    if args.validar:
        from validacion import ejecutar_validaciones
        ejecutar_validaciones(RAIZ / "resultados" / "validacion", RAIZ / "figuras" / "validacion")
        return

    capas = leer_capas(args.capas) if args.capas else None
    interactivo = capas is None or args.fotones is None
    if interactivo:
        from dialogo import pedir_configuracion
        eleccion = pedir_configuracion(args.energia, args.fotones, capas, args.lado, args.radio_haz)
        if eleccion is None:
            print("Simulación cancelada.")
            return
        energia, fotones, capas = eleccion.energia_kev, eleccion.n_fotones, eleccion.capas
        lado_x, lado_y, radio = eleccion.lado_x_cm, eleccion.lado_y_cm, eleccion.radio_haz_cm
    else:
        energia, fotones = 60.0 if args.energia is None else args.energia, args.fotones
        lado_x, lado_y = args.lado or (10.0, 10.0)
        radio = 1.0 if args.radio_haz is None else args.radio_haz

    config = ConfiguracionSimulacion(
        energia_kev=energia, n_fotones=fotones, semilla=args.semilla, capas=capas, lado_x_cm=lado_x, lado_y_cm=lado_y,
        voxeles=tuple(args.voxeles), radio_haz_cm=radio, corte_kev=args.corte,
        max_interacciones=args.max_interacciones, modelo_rayleigh=args.rayleigh, n_trayectorias=args.trayectorias)
    nombre = carpeta_salida(config.capas, energia, fotones, args.nombre, lado_x, lado_y, radio)
    medio = " + ".join(f"{mat} ({esp:g} cm)" for mat, esp in config.capas)
    titulo = f"Simulando {miles(config.n_fotones)} fotones de {config.energia_kev:g} keV en {medio}, sección {lado_x:g} × {lado_y:g} cm, haz de radio {radio:g} cm"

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
            f"Haz: radio {radio:g} cm (diámetro {2 * radio:g} cm)\n"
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
