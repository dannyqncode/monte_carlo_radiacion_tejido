# Monte Carlo de radiación en tejido

Proyecto 16 (nivel III) de Herramientas Computacionales para la Física II.
Autores: D. A. Quenguán, M. F. Mera y A. L. Naranjo.

Motor Monte Carlo propio, en Python, para el transporte de fotones de 1–300 keV en phantoms de capas (agua, tejido adiposo, músculo, hueso cortical) y de vóxeles (cabeza), y el cálculo de la energía depositada y la dosis con su incertidumbre estadística.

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
| Transporte en vóxeles (Woodcock) | Implementado; compatible con el motor de capas y con exp(−Σμᵢ Lᵢ) |
| Casos anatómicos: muslo y cráneo en una TC | Implementados (ilustrativos, no clínicos) |
| Página web interactiva (FastAPI y React) | Complemento de uso académico, para uso local |
| Energía depositada, D(z), D(x, y), D 3D | Implementado con deposición local |
| Incertidumbre por historia, convergencia 1/√N | Implementado y comprobado |
| Transporte de electrones, fluorescencia | No implementado |
| Comparación con Geant4/EGSnrc | No realizada |

## Entorno

Python 3.13 con NumPy, SciPy, Matplotlib, pytest y Pillow (versiones probadas: 2.2.5, 1.15.3, 3.10.3, 9.1.1 y 11.2.1). Los visores 3D interactivos usan además Plotly (7.1.0).

La plataforma web tiene su propio entorno (`web/backend/requirements.txt`) y necesita Node.js (probado con 26.13.1).

## Estructura

```
├── animacion.py            animaciones GIF de los materiales y el muslo
├── visor_3d.py             visor 3D interactivo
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
│   ├── dialogo.py          ventana para elegir energía, fotones, phantom, tamaño y radio del haz
│   ├── validacion.py       validaciones físicas y numéricas
│   ├── voxeles.py          fantomas de vóxeles y herramientas para dibujarlos
│   ├── woodcock.py         transporte en vóxeles (seguimiento de Woodcock)
│   ├── fuente_tc.py        haz de tomógrafo (abanico, giro, inclinación del gantry)
│   └── cabeza.py           cabeza con cráneo, cerebro y ojos
├── tests/                  pruebas (pytest)
├── datos/                  datos de NIST con su fuente en el encabezado
├── docs/                   documentación técnica y científica (01 a 10)
├── resultados/             salidas numéricas (se generan al ejecutar) y resultados.csv
├── figuras/                figuras (se generan al ejecutar)
├── informe/                informe LaTeX
├── poster/                 póster 1 (construcción), 2 (validación) y 3 (muslo y cráneo), en LaTeX y PDF
└── web/
    ├── backend/            API en FastAPI
    │   ├── main.py         rutas, validación de parámetros y simulación
    │   ├── trabajos.py     simulaciones en segundo plano, con progreso y cancelación
    │   ├── anatomia.py     partes del selector de capas (muslo)
    │   └── casos.py        resultados guardados de muslo, cráneo y otras configuraciones
    └── frontend/           página en React, Vite y Plotly
```

Equivalencia con la estructura de carpetas de la guía del curso:

| Guía | En este proyecto |
|---|---|
| `datos/datos.txt` | `datos/*.csv` (coeficientes y materiales) |
| `src/modelo.py` | `src/materiales.py`, `interacciones.py`, `transporte.py`, `geometria.py`, `phantom.py`, `fotones.py` |
| `src/simulacion.py`, `src/graficas.py` | `src/simulacion.py`, `src/graficas.py` |
| `main` | `main.py` |
| `figuras/figura_01.png`, `.pdf` | `figuras/`, cada figura en PNG y PDF |
| `datos/resultados.txt`, `resultados/resultados.csv` | `resultados/resultados.csv` y una carpeta por simulación |
| `informe/informe.tex` | `informe/monte_carlo_radiacion.tex` |

## Instalación

Desde la carpeta raíz del proyecto:

```
python -m pip install numpy==2.2.5 scipy==1.15.3 matplotlib==3.10.3 pytest==9.1.1 pillow==11.2.1
python -m pip install plotly==7.1.0     # solo para los visores 3D
```

## Cómo ejecutar

Desde la carpeta raíz del proyecto, en la terminal de VS Code:

```
python main.py                                    # ventana: energía, fotones, phantom, tamaño lateral y radio del haz
python main.py --energia 30 --fotones 50000 --semilla 1
python main.py --capas "adiposo:1,musculo:3,hueso_cortical:1,musculo:5"
python main.py --capas "agua:10" --fotones 50000 --lado 20 15   # bloque de 20 x 15 cm, sin ventana
python main.py --capas "agua:10" --fotones 50000 --radio-haz 2     # haz de radio 2 cm (1 cm por defecto)
python main.py --rayleigh omitir --voxeles 20 20 100
python main.py --help                             # todas las opciones
python main.py --validar                          # validaciones (~30 s)
```

`resultados/resultados.csv` resume los cuatro tejidos a 60 keV con 10⁶ fotones: destino de los fotones, energía depositada con su error estándar, dosis media y balance de energía.

Cada simulación guarda:
- en `resultados/materiales/<material>/<simulación>/` (por ejemplo `resultados/materiales/agua/60keV_N10000/`): `resumen.json` (eventos, balance, energía depositada, incertidumbre), `perfil_z.csv` y `dosis.npz` (3D y x-y con errores);
- en `figuras/materiales/<material>/<simulación>/`: phantom, trayectorias, D(z), D(x, y) y cortes 3D, en PNG y PDF.

Hay una carpeta por material dentro de `materiales/` (`agua`, `adiposo`, `musculo`, `hueso_cortical`); las simulaciones de varias capas van a `multicapa/`, y las partes del cuerpo a `anatomia/<parte>/`. Cada parte guarda sus animaciones (`animacion.gif`, `animacion_3d.gif`, `visor_3d.html`) en `figuras/anatomia/<parte>/animacion/`; el visor combinado de los materiales está en `figuras/visores_3d/`. Si el tamaño lateral no es 10 × 10 cm, el nombre lleva un prefijo (`lado20x15_60keV_N10000`); si el radio del haz no es 1 cm, otro (`R2cm_60keV_N10000`). La ventana admite hasta 10⁷ fotones. Las validaciones van a `resultados/validacion/` y `figuras/validacion/`.

## Plataforma web

Complemento de uso académico agregado por los autores para la simulación demostrativa y la presentación del proyecto. Es una página local que usa el mismo motor para simular y consultar los resultados desde el navegador; no forma parte del modelo físico ni es una herramienta clínica.

Instalación, solo la primera vez, desde la carpeta raíz (PowerShell):

```powershell
python -m venv web/backend/.venv
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force
.\web\backend\.venv\Scripts\Activate.ps1
python -m pip install -r web/backend/requirements.txt
cd web/frontend
npm install
```

Para iniciarla, dos terminales en la carpeta raíz.

Terminal 1 (simulador):

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force
.\web\backend\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --app-dir web/backend
```

Terminal 2 (página):

```powershell
cd web/frontend
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force
npm run dev
```

Abrir http://localhost:5173/ en el navegador. Se detiene con Ctrl + C en cada terminal.

| Sección | Contenido |
|---|---|
| 01 Configuración | Energía, fotones, semilla, haz, corte, Rayleigh y capas (o la plantilla del muslo) |
| 02 Resultados | D(z), mapas de dosis, destino de los fotones, balance, Beer-Lambert y descargas (JSON y CSV) |
| 03 Comparación de tejidos | Los cuatro tejidos con el mismo haz, 10⁴ fotones por tejido |
| 04 Trayectorias 3D | Recorrido de 30 fotones |
| 05 Estudios calculados | Cráneo, muslo y otras configuraciones, leídos de `resultados/` y `figuras/` |
| 06 Sobre el modelo | Validaciones, datos y limitaciones |

Admite de 2 a 10⁵ fotones por simulación. No guarda nada en `resultados/` ni en `figuras/`: lo simulado se pierde al recargar, salvo que se descargue. Para corridas mayores se usa `main.py`.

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

Los resultados están en `docs/09_resultados.md` (sección 9.9). La comparación del gantry no es a igual cobertura: el barrido recto contiene el 99.4 % del volumen del cerebro y el inclinado el 90.0 %.

Las dimensiones de la cabeza son aproximadas, sin contrastar con valores de referencia, y el haz es monoenergético. Las dosis son por fotón emitido, no mGy clínicos.

## Pruebas

```
python -m pytest -v
```

Son 377 pruebas del motor, la ventana y los casos. No cubren la plataforma web.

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
- Solo haces monoenergéticos. `main.py`, la web y el muslo usan capas planas; los vóxeles solo se usan en la cabeza, que es un modelo geométrico.
- No se ha comparado con códigos de referencia ni con medidas.
