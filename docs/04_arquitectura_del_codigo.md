# 4. Arquitectura del código

## Carpetas

```
main.py            punto de entrada (simulación y validación)
partes/            un archivo por parte anatómica (muslo.py, ...) con su geometría y análisis; comun.py con lo compartido
pytest.ini         configuración de pytest (el código está en src/, las pruebas en tests/)
.gitignore         excluye la caché de Python (__pycache__/, .pytest_cache/)
src/               código fuente
tests/             pruebas automáticas (pytest)
datos/             datos físicos de NIST, con su fuente en el encabezado de cada archivo
resultados/        salidas numéricas: resultados.csv (resumen de los cuatro tejidos) y una carpeta por simulación
figuras/           figuras PNG y PDF (materiales/, multicapa/, anatomia/, visores_3d/, validacion/, geometria/)
docs/              esta documentación
informe/           informe LaTeX (no lo modifica el código)
poster/            póster 1 (construcción), 2 (validación) y 3 (muslo y cráneo), en LaTeX y PDF
web/               página web interactiva, complemento de uso académico
```

### Organización de las salidas

```
resultados/                              figuras/
├── materiales/                          ├── materiales/
│   ├── agua/                            │   ├── agua/
│   │   └── 60keV_N10000/                │   │   ├── 60keV_N10000/
│   │       ├── resumen.json             │   │   │   ├── phantom, trayectorias, dosis_profundidad,
│   │       ├── perfil_z.csv             │   │   │   └── dosis_xy, dosis_cortes_3d (.png/.pdf)
│   │       └── dosis.npz                │   │   └── animacion/
│   └── adiposo/ musculo/ hueso_cortical/│   └── adiposo/ musculo/ hueso_cortical/
├── multicapa/   (capas dadas a mano)     ├── multicapa/
├── anatomia/    (una carpeta por parte)  ├── anatomia/
│   ├── muslo/                           │   ├── muslo/   (40-100 keV, animacion/)
│   └── craneo/                          │   └── craneo/
└── validacion/  (python main.py --validar) ├── visores_3d/ (visor combinado de materiales)
                                         ├── validacion/
                                         └── geometria/  (prueba de la caja: python src/graficas.py)
```

El nombre de la subcarpeta lo genera `carpeta_salida` en `main.py`:
- `<energía>keV_N<fotones>` para un bloque de 10 cm;
- `<espesor>cm_<energía>keV_N<fotones>` para otro espesor;
- `<material><espesor>_..._<energía>keV_N<fotones>` dentro de `multicapa/`;
- prefijos `lado<x>x<y>_` y `R<radio>cm_` si el lado no es 10 × 10 cm o el radio del haz no es 1 cm;
- si las capas y el tamaño coinciden con una parte de `partes/` (por ahora el muslo), `anatomia/<parte>/<energía>keV_N<fotones>`.

Las partes del cuerpo (`partes/<parte>.py`) guardan sus análisis en `resultados/anatomia/<parte>/` y `figuras/anatomia/<parte>/`, y sus animaciones (GIF 2D, GIF 3D y visor HTML) en `figuras/anatomia/<parte>/animacion/`. Las genera `partes/animaciones.py` si faltan, o con `--animar` o `--recalcular`: `generar_capas` para partes por capas y `generar_voxeles` para partes de vóxeles.

Si se repite exactamente la misma simulación, su carpeta se sobrescribe.

## Módulos (`src/`)

| Módulo | Responsabilidad | Elementos principales |
|---|---|---|
| `geometria.py` | Caja: límites, clasificación de puntos, distancia a la salida | `Caja`, `clasificar_punto`, `distancia_a_salida` |
| `materiales.py` | Lectura de datos y consulta de coeficientes | `Material`, `cargar_material`, `coef_masico`, `coef_lineal`, `coeficientes_lineales` |
| `fotones.py` | Estado validado del fotón y razones de terminación | `Foton`, `mover`, `terminar` |
| `interacciones.py` | Probabilidades, selección de proceso, Klein-Nishina, Rayleigh, rotación | `probabilidades`, `seleccionar_proceso`, `interactuar`, `rotar_direccion` |
| `phantom.py` | Capas de materiales en z, masa de rebanadas | `Phantom`, `Capa`, `phantom_multicapa` |
| `transporte.py` | Historia de un fotón, profundidad óptica entre capas | `transportar_foton`, `OpcionesTransporte`, `HistoriaFoton` |
| `estadistica.py` | Estimadores por historia | `TallyHistorias` |
| `dosimetria.py` | Malla de vóxeles, masas, conversión a Gy | `MallaVoxeles`, `dosis_gy`, `KEV_A_J` |
| `simulacion.py` | Fuente, bucle de historias, tallies, balance, guardado, aviso de avance | `ConfiguracionSimulacion`, `simular`, `ResultadoSimulacion`, `SimulacionCancelada` |
| `graficas.py` | Figuras de geometría y resultados | `figuras_simulacion` |
| `dialogo.py` | Ventanas (tkinter): elegir energía, fotones, phantom y tamaño lateral; validación; barra de progreso; mensaje final | `pedir_configuracion`, `DialogoConfiguracion`, `validar_configuracion`, `DialogoSimulacion`, `VentanaProgreso`, `miles` |
| `validacion.py` | Validaciones físicas y numéricas | `ejecutar_validaciones` |
| `voxeles.py` | Fantoma de vóxeles (material y órgano por vóxel), masas; `Lienzo` para construirlo con elipsoides y cáscaras | `PhantomVoxel`, `Lienzo` |
| `woodcock.py` | Transporte en vóxeles con seguimiento de Woodcock; energía por vóxel y por órgano con su error por historia | `Transporte`, `TallyVoxel`, `distancia_entrada` |
| `fuente_tc.py` | Haz de tomógrafo: abanico, foco que gira, colimación, inclinación del gantry | `HazTC` |
| `cabeza.py` | Cabeza adulta geométrica: cuero cabelludo, cráneo, LCR, cerebro, ventrículos, senos, órbitas, ojos con cristalino y retina | `construir_cabeza` |

En `main.py`:
- `argumentos` lee las opciones de la línea de comandos;
- `carpeta_salida` decide dónde se guarda cada simulación;
- `barra_terminal` dibuja el avance en la terminal;
- `main` coordina todo.

## Flujo de una simulación

```
python main.py
  ├─ ¿faltan --capas o --fotones? → pedir_configuracion()   (ventana: energía, fotones, phantom y tamaño lateral)
  ├─ VentanaProgreso (solo en modo con ventanas) y barra_terminal
  └─ simular(config, progreso=avance)
       ├─ phantom_multicapa(capas) ── cargar_material(nombre) ── datos/*.csv
       ├─ MallaVoxeles, 4 × TallyHistorias (vóxel, z, x-y, total)
       └─ para cada historia:
            muestrear_haz → Foton → transportar_foton
                 ├─ coeficientes_lineales(E)   (material de la capa actual)
                 ├─ τ = −ln(1−ξ); vuelo con cruces de capa (distancia_a_salida, distancia_a_frontera_capa)
                 ├─ seleccionar_proceso → interactuar
                 └─ depositar(r, energía) → tallies
            cerrar_historia() en cada tally
            ~200 veces por simulación: progreso(hechos, total) → actualiza las barras
  ├─ ResultadoSimulacion.guardar()  → resultados/<material>/<simulación>/
  ├─ figuras_simulacion()           → figuras/<material>/<simulación>/
  └─ mensaje "Simulación completada con éxito" (terminal y ventana, con botón "Abrir figuras")
```

Si se cierra la ventana de progreso durante la simulación, se lanza `SimulacionCancelada`. El programa termina sin guardar resultados parciales.

## Modos de uso

| Comando | Comportamiento |
|---|---|
| `python main.py` | Ventana para elegir energía (1–300 keV, sin valor por defecto), fotones (2 a 10 000 000), phantom homogéneo o de varias capas y tamaño lateral; valida antes de simular |
| `python main.py --capas "musculo:10" --fotones 50000` | Sin ventanas: solo la barra de la terminal (60 keV y 10 × 10 cm si no se indican) |
| `python main.py --capas "adiposo:1,musculo:3,hueso_cortical:1,musculo:5"` | Capas fijadas por comando; la ventana pide solo lo que falta |
| `python main.py --capas "agua:10" --fotones 50000 --lado 20 15` | Bloque de 20 × 15 cm; con un solo valor, `--lado 20`, x = y |
| `python main.py --validar` | Ejecuta las validaciones de `08_validacion_cientifica.md` |

Otras opciones: `--energia`, `--lado`, `--semilla`, `--voxeles`, `--radio-haz`, `--corte`, `--rayleigh`, `--trayectorias`, `--nombre`. Ver `python main.py --help`.

## Decisiones de diseño

- **Separación física/estadística/visualización.** `transporte.py` no conoce los tallies: recibe una función `depositar(r, E)`. Así se puede probar el transporte sin la malla. Las ventanas están en un módulo aparte (`dialogo.py`) y la física no depende de ellas.
- **Validación en el fotón.** `Foton` rechaza energías fuera de 1–300 keV, direcciones nulas y cualquier cambio después de terminar.
- **Consulta rápida.** `Material.coeficientes_lineales` hace la misma interpolación que `coef_masico`, escrita para un solo valor, porque el transporte la llama en cada vuelo. Una prueba comprueba que ambas coinciden (rel. 10⁻¹²).
- **Reproducibilidad.** Un único `numpy.random.default_rng(semilla)` por simulación. La semilla por defecto es 12345, así que dos ejecuciones iguales dan resultados idénticos.
- **Trayectorias.** Solo se guardan las de las primeras `n_trayectorias` historias (30 por defecto).

## Pruebas (`tests/`)

`python -m pytest`: **377 pruebas**, todas aprobadas (2026-11-30, ~22 s).

| Archivo | Pruebas | Qué verifica |
|---|---|---|
| `test_materiales.py` | 137 | Coeficientes frente a valores XCOM fuera de la malla, bordes de absorción, sin extrapolación, μ = (μ/ρ)ρ |
| `test_dialogo.py` | 75 | Ventanas: energía, capas, tamaño lateral, radio del haz, valores inválidos, opciones de terminal, carpeta de salida, cancelación, mensajes finales |
| `test_geometria.py` | 33 | Clasificación dentro/frontera/fuera, distancia a la salida |
| `test_fotones.py` | 23 | Dirección unitaria, energías válidas, fotón terminado inmodificable |
| `test_interacciones.py` | 23 | Klein-Nishina (χ²), límite de Thomson, conservación E = E' + T, rotación, selección de procesos |
| `test_phantom.py` | 20 | Capas, índices, masas de rebanadas mixtas |
| `test_transporte.py` | 15 | Beer-Lambert (también en dos materiales), τ conservada en interfaces, escapes, balance por historia |
| `test_simulacion.py` | 12 | Balance global, haz uniforme, reproducibilidad, guardado, aviso de avance |
| `test_dosimetria.py` | 9 | keV → J, masas de vóxeles, índices |
| `test_voxeles.py` | 12 | Fantomas de vóxeles y herramientas para dibujarlos |
| `test_cabeza.py` | 7 | Estructuras, masas y simetría de la cabeza; haz de TC fijo, girando e inclinado |
| `test_woodcock.py` | 6 | Atenuación analítica, balance y coincidencia con el motor de capas |
| `test_estadistica.py` | 5 | Media, error estándar por historia, 1/√N |

## Dependencias

Python 3.13, NumPy 2.2, SciPy 1.15 (solo para el p-valor de χ² en pruebas y validación), Matplotlib 3.10, Pillow 11.2 (animaciones GIF y logo del póster) y pytest 9.1. Los visores 3D usan además Plotly 7.1. `tkinter` viene incluido con Python. Los comandos de instalación están en el README principal; la página web tiene sus propias dependencias.

## Rendimiento medido (60 keV, bloque de 10 cm, vóxeles 20 × 20 × 50)

| Fotones | Tiempo registrado |
|---|---|
| 10 000 | 1–2 s |
| 100 000 | 9–12 s |
| 1 000 000 | 89–109 s (una corrida de agua tardó 208 s, probablemente por la carga del equipo en ese momento) |

Es decir, unos 0.1 ms por historia. Los tiempos dependen del material, de la energía y de lo que esté haciendo el computador.
