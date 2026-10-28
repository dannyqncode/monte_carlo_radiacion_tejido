# Monte Carlo de radiación en tejido

Proyecto 16 (nivel III) de Física Computacional.
Autores: M. F. Mera y D. A. Quenguán.

Desarrollo progresivo de un modelo Monte Carlo propio, en Python, para el
transporte de radiación ionizante en un medio material.

## Estado actual

| Etapa | Estado |
|---|---|
| 1. Geometría inicial (caja rectangular) | Implementada y probada |
| Partícula, energía, procesos físicos, material | Sin decidir |
| Transporte, depósito de energía, dosis | No implementado |

## Estructura

```
├── README.md
├── pytest.ini            configuración de las pruebas
├── src/
│   ├── geometria.py      caja rectangular y clasificación de puntos
│   └── graficas.py       figura de la geometría
├── tests/
│   └── test_geometria.py pruebas de la geometría
├── figuras/              figuras generadas (PNG y PDF)
└── informe/
    ├── monte_carlo_radiacion.tex
    └── Bibliography.bib
```

Las carpetas `datos/` y `resultados/` se añadirán cuando el programa produzca datos.

## Geometría

Caja rectangular, con longitudes en cm:

    -L_x/2 <= x <= L_x/2,   -L_y/2 <= y <= L_y/2,   0 <= z <= L_z

El eje z es la profundidad y la cara de entrada está en z = 0. Por defecto,
L_x = L_y = L_z = 10 cm. Ese valor es ilustrativo: todavía no hay material ni
partícula definidos, así que la caja no representa ningún tejido.

## Requisitos

Python 3 con `numpy`, `matplotlib` y `pytest`.

## Ejecución

Todos los comandos se ejecutan desde la carpeta raíz del proyecto.

Pruebas:

    python -m pytest -v

Figura de la geometría (se guarda en `figuras/`):

    python src/graficas.py
    python src/graficas.py --lado-z 20 --no-mostrar
