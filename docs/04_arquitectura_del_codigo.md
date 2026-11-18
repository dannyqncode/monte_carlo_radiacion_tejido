# 4. Arquitectura del código

## Carpetas

```
main.py            punto de entrada (simulación y validación)
src/               código fuente
tests/             pruebas automáticas (pytest)
datos/             datos físicos de NIST, con su fuente en el encabezado
resultados/        salidas numéricas de cada ejecución (JSON, CSV, NPZ)
figuras/           figuras PNG y PDF de cada ejecución
docs/              esta documentación
informe/           informe LaTeX (no lo modifica el código)
```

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
| `simulacion.py` | Fuente, bucle de historias, tallies, balance, guardado | `ConfiguracionSimulacion`, `simular`, `ResultadoSimulacion` |
| `graficas.py` | Figuras de geometría y resultados | `figuras_simulacion` |
| `dialogo.py` | Ventana (tkinter) para elegir material y número de fotones | `pedir_configuracion`, `DialogoSimulacion` |
| `validacion.py` | Validaciones físicas y numéricas | `ejecutar_validaciones` |

## Flujo de una simulación

```
main.py
  └─ simular(config)
       ├─ phantom_multicapa(capas) ── cargar_material(nombre) ── datos/*.csv
       ├─ MallaVoxeles, 4 × TallyHistorias (vóxel, z, x-y, total)
       └─ para cada historia:
            muestrear_haz → Foton → transportar_foton
                 ├─ coeficientes_lineales(E)   (material de la capa actual)
                 ├─ τ = −ln(1−ξ); vuelo con cruces de capa (distancia_a_salida, distancia_a_frontera_capa)
                 ├─ seleccionar_proceso → interactuar
                 └─ depositar(r, energía) → tallies
            cerrar_historia() en cada tally
  └─ ResultadoSimulacion.guardar() y figuras_simulacion()
```

## Decisiones de diseño

- **Separación física/estadística/visualización.** `transporte.py` no conoce los tallies: recibe una función `depositar(r, E)`. Así se puede probar el transporte sin la malla.
- **Validación en el fotón.** `Foton` rechaza energías fuera de 1–300 keV, direcciones nulas y cualquier cambio después de terminar.
- **Consulta rápida.** `Material.coeficientes_lineales` hace la misma interpolación que `coef_masico`, escrita para un solo valor, porque el transporte la llama en cada vuelo. Una prueba comprueba que ambas coinciden (rel. 10⁻¹²).
- **Reproducibilidad.** Un único `numpy.random.default_rng(semilla)` por simulación.
- **Trayectorias.** Solo se guardan las de las primeras `n_trayectorias` historias.

## Dependencias

Python 3.13, NumPy 2.2, SciPy 1.15 (solo el p-valor de χ² en pruebas y validación), Matplotlib 3.10 y pytest 9.1. No se instaló ningún paquete nuevo.

## Rendimiento medido

Unos 90 µs por historia a 60 keV en agua (transporte puro); 100 000 historias con tallies tardan ~9 s.
