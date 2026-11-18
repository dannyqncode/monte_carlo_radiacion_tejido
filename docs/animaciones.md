# Fotones en movimiento

Trayectorias **reales** del simulador: fotones de 60 keV que entran por arriba en un bloque de 10 × 10 × 10 cm de cada tejido. Son las primeras historias de las simulaciones de `resultados/` (semilla 12345). Entre dos interacciones el fotón viaja en línea recta; la velocidad de la animación es solo visual.

Colores: **azul** Compton · **verde** Rayleigh · **rojo** fotoeléctrico (el fotón se absorbe) · **✕** escape.

## En 3D (la cámara gira alrededor del bloque)

| Agua | Hueso cortical |
|---|---|
| ![Agua 3D](../figuras/agua/60keV_N10000/animacion_3d.gif) | ![Hueso cortical 3D](../figuras/hueso_cortical/60keV_N10000/animacion_3d.gif) |
| **Músculo** | **Tejido adiposo** |
| ![Músculo 3D](../figuras/musculo/60keV_N10000/animacion_3d.gif) | ![Adiposo 3D](../figuras/adiposo/60keV_N10000/animacion_3d.gif) |

## En 2D (proyección x-z)

| Agua | Hueso cortical |
|---|---|
| ![Agua 2D](../figuras/agua/60keV_N10000/animacion.gif) | ![Hueso cortical 2D](../figuras/hueso_cortical/60keV_N10000/animacion.gif) |
| **Músculo** | **Tejido adiposo** |
| ![Músculo 2D](../figuras/musculo/60keV_N10000/animacion.gif) | ![Adiposo 2D](../figuras/adiposo/60keV_N10000/animacion.gif) |

En la proyección 2D, un fotón que sale por las caras laterales (y = ±5 cm) puede parecer que se detiene dentro del bloque; la vista 3D lo muestra.

## Visor 3D interactivo

[`figuras/visor_3d.html`](../figuras/visor_3d.html): descárgalo y ábrelo en el navegador para girar el bloque con el ratón, cambiar de material, reproducir la animación y ver la energía de cada interacción.

Se regeneran con `python animacion.py` y `python visor_3d.py`.
