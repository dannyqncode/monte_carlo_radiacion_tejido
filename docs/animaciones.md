# Fotones en movimiento

Trayectorias **reales** del simulador: fotones de 60 keV que entran por arriba en un bloque de 10 × 10 × 10 cm de cada tejido. Son las primeras historias de las simulaciones de `resultados/` (semilla 12345). Entre dos interacciones el fotón viaja en línea recta; la velocidad de la animación es solo visual.

Colores: **azul** Compton · **verde** Rayleigh · **rojo** fotoeléctrico (el fotón se absorbe) · **✕** escape.

## En 3D (la cámara gira alrededor del bloque)

| Agua | Hueso cortical |
|---|---|
| ![Agua 3D](../figuras/materiales/agua/animacion/animacion_3d.gif) | ![Hueso cortical 3D](../figuras/materiales/hueso_cortical/animacion/animacion_3d.gif) |
| **Músculo** | **Tejido adiposo** |
| ![Músculo 3D](../figuras/materiales/musculo/animacion/animacion_3d.gif) | ![Adiposo 3D](../figuras/materiales/adiposo/animacion/animacion_3d.gif) |

## En 2D (proyección x-z)

| Agua | Hueso cortical |
|---|---|
| ![Agua 2D](../figuras/materiales/agua/animacion/animacion.gif) | ![Hueso cortical 2D](../figuras/materiales/hueso_cortical/animacion/animacion.gif) |
| **Músculo** | **Tejido adiposo** |
| ![Músculo 2D](../figuras/materiales/musculo/animacion/animacion.gif) | ![Adiposo 2D](../figuras/materiales/adiposo/animacion/animacion.gif) |

En la proyección 2D, un fotón que sale por las caras laterales (y = ±5 cm) puede parecer que se detiene dentro del bloque; la vista 3D lo muestra.

## Phantom multicapa

Bloque de 16.5 × 16.5 × 16.5 cm con 7 capas: adiposo 1, músculo 2.9, hueso cortical 0.75, adiposo 1.4, hueso cortical 0.75, músculo 8.7 y adiposo 1 cm. Fotones de 60 keV, semilla 12345.

| En 3D | En 2D |
|---|---|
| ![Multicapa 3D](../figuras/anatomia/muslo/animacion/animacion_3d.gif) | ![Multicapa 2D](../figuras/anatomia/muslo/animacion/animacion.gif) |

## Cráneo en una TC

Cabeza de vóxeles con el tubo girando a la altura de los ojos, 60 keV.

| En 3D | Corte | Detalle del ojo |
|---|---|---|
| ![Cráneo 3D](../figuras/anatomia/craneo/animacion/animacion_3d.gif) | ![Cráneo](../figuras/anatomia/craneo/animacion/animacion.gif) | ![Ojo](../figuras/anatomia/craneo/animacion/animacion_ojo.gif) |

Visores por parte: [muslo](../figuras/anatomia/muslo/animacion/visor_3d.html) y [cráneo](../figuras/anatomia/craneo/animacion/visor_3d.html).

## Visor 3D interactivo

[`figuras/visores_3d/materiales_y_muslo.html`](../figuras/visores_3d/materiales_y_muslo.html): descárgalo y ábrelo en el navegador para girar el bloque con el ratón, cambiar de material, reproducir la animación y ver la energía de cada interacción.

Se regeneran con `python animacion.py` y `python visor_3d.py`.
