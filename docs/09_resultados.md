# 9. Resultados de simulaciones ejecutadas

Todos los valores de esta página salen de simulaciones reales, guardadas en `resultados/` y `figuras/`. Las dosis están en **Gy por fotón incidente** y usan la **aproximación de deposición local** (sin transporte de electrones). No son dosis clínicas.

## 9.1 Condiciones comunes

Salvo que se indique otra cosa, todas las simulaciones usan:

| Parámetro | Valor |
|---|---|
| Phantom | bloque homogéneo de 10 × 10 × 10 cm |
| Haz | circular, R = 1 cm, uniforme, en z = 0 hacia +z |
| Energía | 60 keV, monoenergético |
| Vóxeles | 20 × 20 × 50 (0.5 × 0.5 × 0.2 cm) |
| Rayleigh | `thomson` (aproximación, ver `05_modelo_de_interacciones.md`) |
| Corte | 1 keV |
| Semilla | 12345 |

Comando equivalente, sin ventanas: `python main.py --capas "<material>:10" --fotones <N>`.

Como todas usan la semilla 12345, las primeras historias de las corridas de 10⁴, 10⁵ y 10⁶ fotones de un mismo material son idénticas: los tres resultados **no son independientes** entre sí.

## 9.2 Comparación de los cuatro tejidos (N = 1 000 000)

Resultados: `resultados/<material>/60keV_N1000000/`.

| | Adiposo | Agua | Músculo | Hueso cortical |
|---|---|---|---|---|
| Densidad ρ (g/cm³) | 0.95 | 1.00 | 1.05 | 1.92 |
| μ a 60 keV (cm⁻¹) | 0.187 | 0.206 | 0.215 | 0.604 |
| Camino libre medio 1/μ (cm) | 5.33 | 4.86 | 4.65 | 1.65 |
| Probabilidad fotoeléctrica a 60 keV | 4.4 % | 7.3 % | 7.7 % | 39.9 % |
| Interacciones fotoeléctricas / Compton / Rayleigh | 129 340 / 1 703 610 / 122 494 | 217 741 / 1 677 811 / 160 021 | 238 934 / 1 723 418 / 161 821 | 867 606 / 917 443 / 177 488 |
| Fotones absorbidos | 12.9 % | 21.8 % | 23.9 % | 86.8 % |
| Transmitidos (z = 10 cm) | 28.2 % | 24.1 % | 22.5 % | 0.5 % |
| Retrodispersados (z = 0) | 22.3 % | 21.7 % | 22.0 % | 11.3 % |
| Escapes laterales | 36.6 % | 32.4 % | 31.6 % | 1.4 % |
| Primarios sin colisión: simulado / Beer-Lambert | 0.1534 / 0.1534 | 0.1281 / 0.1276 | 0.1169 / 0.1165 | 0.0024 / 0.0024 |
| **Energía depositada por fotón** | **14.739 ± 0.019 keV** | **19.231 ± 0.022 keV** | **20.470 ± 0.023 keV** | **53.114 ± 0.018 keV** |
| Fracción de la energía incidente | 24.6 % | 32.1 % | 34.1 % | 88.5 % |
| Dosis media en el bloque (Gy por fotón) | 2.49 × 10⁻¹⁵ | 3.08 × 10⁻¹⁵ | 3.12 × 10⁻¹⁵ | 4.43 × 10⁻¹⁵ |
| D(z), primera rebanada (0–0.2 cm) | (3.58 ± 0.03) × 10⁻¹⁵ | (4.57 ± 0.04) × 10⁻¹⁵ | (4.66 ± 0.04) × 10⁻¹⁵ | (1.762 ± 0.005) × 10⁻¹⁴ |
| D(z), última rebanada (9.8–10 cm) | (9.3 ± 0.2) × 10⁻¹⁶ | (1.03 ± 0.02) × 10⁻¹⁵ | (1.02 ± 0.02) × 10⁻¹⁵ | (1.10 ± 0.05) × 10⁻¹⁶ |
| Error relativo del balance de energía | 9 × 10⁻¹⁵ | 2 × 10⁻¹⁴ | 3 × 10⁻¹⁴ | 7 × 10⁻¹⁵ |
| Tiempo | 97 s | 208 s | 109 s | 89 s |

En ninguna simulación hubo fotones terminados por corte, por límite de eventos ni por error numérico.

### Interpretación

- **El hueso absorbe casi 4 veces más energía que el tejido adiposo** (88.5 % frente a 24.6 %). Hay dos causas. La densidad es casi el doble, y el camino libre medio es 3 veces más corto. Pero sobre todo, el hueso contiene calcio (Z = 20) y fósforo (Z = 15): el efecto fotoeléctrico crece muy rápido con Z, y en el hueso es el 40 % de las interacciones a 60 keV, frente al 4–8 % en los tejidos blandos.
- **El adiposo deposita menos que el agua:** tiene menos densidad y está formado sobre todo por carbono (Z = 6, fracción de masa 0.598), mientras que el agua es sobre todo oxígeno (Z = 8, 0.888).
- **El músculo queda algo por encima del agua:** tiene mayor densidad y contiene pequeñas cantidades de P, S, Cl y K.
- **El hueso retrodispersa menos** (11 % frente a ~22 %): los fotones se absorben antes de poder volver a la superficie.
- **Dosis frente a energía:** el hueso absorbe 2.76 veces más energía que el agua, pero su dosis media es solo 1.44 veces mayor, porque la dosis es energía entre masa y el hueso tiene 1.92 veces más masa (2.76 / 1.92 = 1.44).
- **Los dispersados aumentan la dosis en profundidad.** Entre la primera y la última rebanada, D(z) cae un factor 3.8 (adiposo), 4.4 (agua) y 4.6 (músculo), mientras que los primarios caen un factor e^(μ·9.8) = 6.3, 7.5 y 8.2. La dosis disminuye más despacio que el haz primario porque los fotones dispersados también depositan energía en profundidad. En el hueso, la caída es de un factor 161 (primarios: 374).
- **Cerca de la superficie:** en los tres tejidos blandos, el máximo de D(z) aparece entre 0.5 y 0.9 cm, un 2–4 % por encima de la primera rebanada (2.5–3.9 desviaciones estándar). Es compatible con el aporte de los fotones que se dispersan más adentro y vuelven hacia la superficie. Sin embargo, al elegir el máximo entre 50 rebanadas se sobreestima la significancia, y la contribución de los dispersados no está validada (ver `08_validacion_cientifica.md`, sección 8.9). Se reporta como observación, no como resultado demostrado. En el hueso no aparece: el máximo está en la superficie.

## 9.3 Convergencia con el número de fotones

Energía depositada por fotón (keV) y su incertidumbre relativa:

| Material | N = 10⁴ | N = 10⁵ | N = 10⁶ |
|---|---|---|---|
| Adiposo | 14.87 ± 0.19 (1.25 %) | 14.765 ± 0.059 (0.40 %) | 14.739 ± 0.019 (0.13 %) |
| Agua | 19.46 ± 0.22 (1.15 %) | 19.287 ± 0.071 (0.37 %) | 19.231 ± 0.022 (0.12 %) |
| Músculo | 20.50 ± 0.23 (1.12 %) | 20.463 ± 0.072 (0.35 %) | 20.470 ± 0.023 (0.11 %) |
| Hueso cortical | 52.97 ± 0.18 (0.34 %) | 53.191 ± 0.056 (0.10 %) | 53.114 ± 0.018 (0.03 %) |

- Cada vez que N se multiplica por 10, la incertidumbre baja unas 3.1–3.2 veces (√10 ≈ 3.16), como predice 1/√N.
- Los valores con distinta N son compatibles entre sí dentro de su incertidumbre.
- En el hueso la incertidumbre relativa es menor porque casi todos los fotones depositan casi toda su energía, así que hay poca variación de una historia a otra.
- D(z) en la última rebanada: incertidumbre de ~17 % (10⁴), ~5 % (10⁵) y ~1.6 % (10⁶) en los tejidos blandos; 31 %, 14 % y 4.5 % en el hueso, al que llegan muy pocos fotones a 10 cm.

Con 10⁶ fotones, la incertidumbre estadística (≈ 0.1 %) ya es menor que las incertidumbres del modelo: hasta 1.25 % en la energía transferida (sección 8.2) y ~2 % por el modelo de Rayleigh a 20 keV (`05_modelo_de_interacciones.md`). Más fotones darían resultados más precisos, pero no más exactos.

## 9.4 Detalle: agua, N = 10 000

Resultados: `resultados/agua/60keV_N10000/`. Figuras: `figuras/agua/60keV_N10000/` (phantom, trayectorias, dosis_profundidad, dosis_xy, dosis_cortes_3d).

| Magnitud | Valor |
|---|---|
| Interacciones | 2220 fotoeléctricas, 16 944 Compton, 1635 Rayleigh |
| Terminaciones | 2220 absorbidos, 7780 escapados, 0 por corte, 0 por límite |
| Escapes | 2343 por z = 10 cm (1235 primarios sin colisión), 2190 retrodispersados por z = 0, 3247 laterales |
| Fotones con al menos una dispersión | 8133 |
| Energía depositada por fotón | 19.46 ± 0.22 keV (1.15 %) |
| Balance (keV) | incidente 600 000 = depositada 194 598 + escapada 405 402; error relativo 5 × 10⁻¹⁵ |
| Dosis media en el phantom (1 kg) | 3.12 × 10⁻¹⁵ Gy por fotón |
| D(z), rebanada 0–0.2 cm | (4.6 ± 0.4) × 10⁻¹⁵ Gy |
| D(z), rebanada 0.8–1.0 cm | (5.4 ± 0.4) × 10⁻¹⁵ Gy |
| D(z), rebanada 9.8–10 cm | (1.05 ± 0.18) × 10⁻¹⁵ Gy |
| D(x, y) máximo (columna en el haz) | 5.7 × 10⁻¹⁴ Gy (incert. rel. 6 %) |

Con 10 000 fotones, la diferencia entre las dos primeras rebanadas citadas es de solo ~1.5 desviaciones estándar y no es significativa. Con 10⁶ fotones, ver la sección 9.2.

**Proporción de interacciones.** En el agua, la probabilidad fotoeléctrica a 60 keV es del 7.3 %, pero el 10.7 % de las interacciones simuladas son fotoeléctricas. No hay contradicción: tras cada dispersión Compton el fotón tiene menos energía, y a menor energía el efecto fotoeléctrico es más probable. En el adiposo ocurre lo mismo (4.4 % a 60 keV, 6.6 % en la simulación).

## 9.5 Phantom de capas, 60 keV, N = 10 000

```
python main.py --energia 60 --fotones 10000 --semilla 12345 --capas "adiposo:1,musculo:3,hueso_cortical:1,musculo:5"
```

Simulación ejecutada el 2026-11-04. Su carpeta de resultados se eliminó al limpiar el proyecto; el comando la vuelve a generar, con los mismos resultados gracias a la semilla, en `multicapa/adiposo1_musculo3_hueso_cortical1_musculo5_60keV_N10000`.

Esta disposición de capas es **ilustrativa**: no representa una anatomía concreta.

| Magnitud | Valor |
|---|---|
| Interacciones | 4007 fotoeléctricas, 15 564 Compton, 1611 Rayleigh |
| Terminaciones | 4007 absorbidos, 5993 escapados |
| Escapes | 1607 por z = 10 cm (820 primarios sin colisión), 2178 retrodispersados, 2208 laterales |
| Energía depositada por fotón | 28.78 ± 0.26 keV (0.90 %) |
| Balance | error relativo 2.9 × 10⁻¹⁶ |
| D(z) músculo, 3.8–4.0 cm | (3.3 ± 0.3) × 10⁻¹⁵ Gy |
| D(z) hueso, 4.0–4.2 cm | (1.32 ± 0.05) × 10⁻¹⁴ Gy |
| D(z) músculo, 5.0–5.2 cm | (2.4 ± 0.3) × 10⁻¹⁵ Gy |

La dosis en el hueso es unas 4 veces la del músculo vecino. En el modelo, esto se debe al mayor coeficiente fotoeléctrico del hueso (Ca, P). **Advertencia:** sin transporte de electrones, el cambio de dosis en las interfaces músculo–hueso es abrupto; en la realidad, los electrones que cruzan la interfaz lo suavizan en distancias del orden de su alcance (≲ 0.1 mm a estas energías). Además, el músculo detrás del hueso recibe menos dosis porque el hueso atenúa el haz.

## 9.6 Validaciones

Ver `08_validacion_cientifica.md`.
