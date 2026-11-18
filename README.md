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
├── main.py                 punto de entrada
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
│   ├── dialogo.py          ventana para elegir material y fotones
│   └── validacion.py       validaciones físicas y numéricas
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
python main.py                                    # abre una ventana para elegir material y número de fotones
python main.py --energia 30 --fotones 50000 --semilla 1
python main.py --capas "adiposo:1,musculo:3,hueso_cortical:1,musculo:5"
python main.py --rayleigh omitir --voxeles 20 20 100
python main.py --help                             # todas las opciones
python main.py --validar                          # validaciones (~30 s)
```

Cada simulación guarda:
- en `resultados/<material>/<simulación>/` (por ejemplo `resultados/agua/60keV_N10000/`): `resumen.json` (eventos, balance, energía depositada, incertidumbre), `perfil_z.csv` y `dosis.npz` (3D y x-y con errores);
- en `figuras/<material>/<simulación>/`: phantom, trayectorias, D(z), D(x, y) y cortes 3D, en PNG y PDF.

Hay una carpeta por material (`agua`, `adiposo`, `musculo`, `hueso_cortical`); las simulaciones de varias capas van a `multicapa/`. Las validaciones van a `resultados/validacion/` y `figuras/validacion/`.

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
