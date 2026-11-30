# Monte Carlo de radiación en tejido

Proyecto 16 (nivel III) de Física Computacional.
Autores: M. F. Mera y D. A. Quenguán.

Motor Monte Carlo propio, en Python, para el transporte de fotones de 1–300 keV en un phantom de capas (agua, tejido adiposo, músculo, hueso cortical) y el cálculo de la energía depositada y la dosis con su incertidumbre estadística.

> **Aproximación principal:** los electrones no se transportan. La energía que los fotones ceden a los electrones se deposita en el punto de interacción (deposición local). Las "dosis" son, por tanto, aproximadas, y no son válidas cerca de interfaces entre materiales. No es una herramienta clínica.

## Objetivo científico

Construir y verificar un modelo de transporte de fotones cuya física se pueda justificar: datos de NIST XCOM, muestreo de Klein-Nishina, profundidad óptica conservada entre capas y estimadores por historia. Después, cuantificar sus límites.

## Estado

| Componente | Estado |
|---|---|
| Materiales (XCOM 1–300 keV, ICRU-44) | Implementado y validado frente a XCOM (≤ 0.45 %) |
| Fotoeléctrico | Implementado con deposición local |
| Compton (Klein-Nishina) | Implementado y validado (χ²); ángulo de electrón libre |
| Rayleigh | Parcial: probabilidad de XCOM, ángulo aproximado (`thomson` u `omitir`) |
| Transporte por capas | Implementado y validado (Beer-Lambert, también en capas) |
| Energía depositada, D(z), D(x, y), D 3D | Implementado con deposición local |
| Incertidumbre por historia, convergencia 1/√N | Implementado y comprobado |
| Transporte de electrones, fluorescencia | No implementado |
| Comparación con Geant4/EGSnrc | No realizada |

## Entorno

Python 3.13 con NumPy, SciPy, Matplotlib y pytest (versiones probadas: 2.2.5, 1.15.3, 3.10.3 y 9.1.1). No se necesita ningún otro paquete.

## Estructura

```
├── main.py                 punto de entrada (phantom de capas genérico y validaciones)
├── partes/                 un archivo por parte anatómica (muslo.py, ...) y comun.py
├── pytest.ini              configuración de pytest
├── src/
│   ├── geometria.py        caja, clasificación de puntos, distancia a la salida
│   ├── materiales.py       materiales y coeficientes de XCOM (interpolación log-log)
│   ├── fotones.py          estado validado del fotón
│   ├── interacciones.py    fotoeléctrico, Compton (Klein-Nishina), Rayleigh
│   ├── phantom.py          capas de materiales en z
│   ├── transporte.py       historia de un fotón
│   ├── estadistica.py      estimadores por historia
│   ├── dosimetria.py       vóxeles, masas, conversión a Gy
│   ├── simulacion.py       fuente, bucle, tallies, balance, guardado
│   ├── graficas.py         figuras
│   ├── dialogo.py          ventana para elegir energía, fotones, phantom y tamaño
│   ├── validacion.py       validaciones físicas y numéricas
│   ├── voxeles.py          fantomas de vóxeles y herramientas para dibujarlos
│   ├── woodcock.py         transporte en vóxeles (seguimiento de Woodcock)
│   ├── fuente_tc.py        haz de tomógrafo (abanico, giro, inclinación del gantry)
│   └── cabeza.py           cabeza con cráneo, cerebro y ojos
├── tests/                  pruebas (pytest)
├── datos/                  datos de NIST con su fuente en el encabezado
├── docs/                   documentación técnica y científica (01 a 10)
├── resultados/             salidas numéricas (se generan al ejecutar)
├── figuras/                figuras (se generan al ejecutar)
└── informe/                informe LaTeX
```

## Cómo ejecutar

Desde la carpeta raíz del proyecto, en la terminal de VS Code:

```
python main.py                                    # ventana: energía, fotones, phantom y tamaño lateral
python main.py --energia 30 --fotones 50000 --semilla 1
python main.py --capas "adiposo:1,musculo:3,hueso_cortical:1,musculo:5"
python main.py --capas "agua:10" --fotones 50000 --lado 20 15   # bloque de 20 x 15 cm, sin ventana
python main.py --rayleigh omitir --voxeles 20 20 100
python main.py --help                             # todas las opciones
python main.py --validar                          # validaciones (~30 s)
```

Cada simulación guarda:
- en `resultados/materiales/<material>/<simulación>/` (por ejemplo `resultados/materiales/agua/60keV_N10000/`): `resumen.json` (eventos, balance, energía depositada, incertidumbre), `perfil_z.csv` y `dosis.npz` (3D y x-y con errores);
- en `figuras/materiales/<material>/<simulación>/`: phantom, trayectorias, D(z), D(x, y) y cortes 3D, en PNG y PDF.

Hay una carpeta por material dentro de `materiales/` (`agua`, `adiposo`, `musculo`, `hueso_cortical`); las simulaciones de varias capas van a `multicapa/`, y las partes del cuerpo a `anatomia/<parte>/`. Cada parte guarda sus animaciones (`animacion.gif`, `animacion_3d.gif`, `visor_3d.html`) en `figuras/anatomia/<parte>/animacion/`; el visor combinado de los materiales está en `figuras/visores_3d/`. Si el tamaño lateral no es 10 × 10 cm, el nombre lleva un prefijo (`lado20x15_60keV_N10000`). Las validaciones van a `resultados/validacion/` y `figuras/validacion/`.

## Partes anatómicas

Cada parte del cuerpo tiene su propio archivo en `partes/`, con su geometría y su análisis; lo compartido está en `partes/comun.py`. La web y la animación toman la geometría de ahí.

### Muslo humano

Phantom de 7 capas (grasa, cuádriceps, fémur con cavidad medular, músculo posterior y grasa) de 16.5 cm, a 40, 60, 80 y 100 keV con 10⁶ fotones. Las figuras están en `figuras/anatomia/muslo/<E>keV_N1000000/`; los datos, la geometría y sus fuentes, en `docs/09_resultados.md` (sección 9.8). Para repetir la comparación con y sin fémur:

```
python partes/muslo.py --recalcular
```

### Cráneo: dosis en el ojo en una TC de cabeza

Cabeza de vóxeles de 1 mm (cuero cabelludo, cráneo, LCR, cerebro con ventrículos, senos paranasales, órbitas con grasa, ojos con esclera, humor vítreo, retina y cristalino) y un tomógrafo cuyo tubo gira, sin protección ocular. Escenarios: energía, altura del corte respecto de los ojos, haz de frente, de atrás o girando, y gantry recto contra inclinado 20°. El transporte usa seguimiento de Woodcock, validado contra el motor de capas (`tests/test_woodcock.py`). Figuras, imágenes de TC sintéticas, radiografías sintéticas en `figuras/anatomia/craneo/`, animaciones y visor 3D en `figuras/anatomia/craneo/animacion/`; datos en `resultados/anatomia/craneo/`.

```
python partes/craneo.py --animar          # solo rehace las animaciones (~8 min)
python partes/craneo.py --recalcular     # ~45 min con 12 núcleos; --rapido usa 10 veces menos fotones
```

Las dimensiones de la cabeza son aproximadas (adulto típico, no un paciente) y la energía es monoenergética.

## Pruebas

```
python -m pytest -v
```

## Documentación

En `docs/`:
1. Objetivo y alcance
2. Fundamentos físicos
3. Modelo matemático
4. Arquitectura del código
5. Interacciones
6. Transporte
7. Dosis
8. **Validación** (resultados reales)
9. Resultados
10. **Limitaciones**

## Limitaciones principales

- Sin transporte de electrones ni fluorescencia (deposición local).
- Rayleigh sin factores de forma (a 20 keV, la elección cambia la energía depositada en ~2 %).
- Compton con ángulos de electrón libre (la energía transferida difiere hasta un 1.25 % de μ_en de NIST).
- Solo haces monoenergéticos y capas planas.
- No se ha comparado con códigos de referencia ni con medidas.
