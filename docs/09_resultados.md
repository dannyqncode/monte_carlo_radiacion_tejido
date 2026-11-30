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

Resultados: `resultados/materiales/<material>/60keV_N1000000/`.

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

- **El hueso absorbe 3.6 veces la energía que absorbe el tejido adiposo** (88.5 % frente a 24.6 %). Hay dos causas. La densidad es casi el doble, y el camino libre medio es 3 veces más corto. Pero sobre todo, el hueso contiene calcio (Z = 20) y fósforo (Z = 15): el efecto fotoeléctrico crece muy rápido con Z, y en el hueso es el 40 % de las interacciones a 60 keV, frente al 4–8 % en los tejidos blandos.
- **El adiposo deposita menos que el agua:** tiene menos densidad y está formado sobre todo por carbono (Z = 6, fracción de masa 0.598), mientras que el agua es sobre todo oxígeno (Z = 8, 0.888).
- **El músculo queda algo por encima del agua:** tiene mayor densidad y contiene pequeñas cantidades de P, S, Cl y K.
- **El hueso retrodispersa menos** (11 % frente a ~22 %): los fotones se absorben antes de poder volver a la superficie.
- **Dosis frente a energía:** el hueso absorbe 2.76 veces más energía que el agua, pero su dosis media es solo 1.44 veces mayor, porque la dosis es energía entre masa y el hueso tiene 1.92 veces más masa (2.76 / 1.92 = 1.44).
- **Los dispersados aumentan la dosis en profundidad.** Entre la primera y la última rebanada, D(z) cae un factor 3.8 (adiposo), 4.4 (agua) y 4.6 (músculo), mientras que los primarios caen un factor e^(μ·9.8) = 6.3, 7.5 y 8.2. La dosis disminuye más despacio que el haz primario porque los fotones dispersados también depositan energía en profundidad. En el hueso, la caída es de un factor 161 (primarios: 374).
- **Cerca de la superficie:** en los tres tejidos blandos, el máximo de D(z) aparece entre 0.5 y 0.9 cm, un 2–4 % por encima de la primera rebanada (2.5–3.9 desviaciones estándar). Es compatible con el aporte de los fotones que se dispersan más adentro y vuelven hacia la superficie. Sin embargo, al elegir el máximo entre 50 rebanadas se sobreestima la significancia, y la contribución de los dispersados no está validada (ver `08_validacion_cientifica.md`, sección 8.9). Se reporta como observación, no como resultado demostrado. En el hueso no aparece: el máximo está en la superficie.

### Origen de la energía depositada

Del mismo `resumen.json` (campos `eventos`, `fotones_con_dispersion` y `balance_kev`):

| | Adiposo | Agua | Músculo | Hueso cortical |
|---|---|---|---|---|
| Interacciones por fotón incidente | 1.96 | 2.06 | 2.12 | 1.96 |
| Fotones con al menos una dispersión | 80.9 % | 80.8 % | 81.5 % | 60.0 % |
| Interacciones fotoeléctricas | 6.6 % | 10.6 % | 11.2 % | 44.2 % |
| Energía depositada por efecto fotoeléctrico | 44.3 % | 57.7 % | 59.3 % | 91.0 % |
| Energía depositada por efecto Compton | 55.7 % | 42.3 % | 40.7 % | 9.0 % |

En el agua, solo el 10.6 % de las interacciones son fotoeléctricas, pero aportan el 57.7 % de la energía depositada: en el efecto fotoeléctrico el fotón cede toda su energía, mientras que en una dispersión Compton a 60 keV cede en promedio una fracción pequeña.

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

Resultados: `resultados/materiales/agua/60keV_N10000/`. Figuras: `figuras/materiales/agua/60keV_N10000/` (phantom, trayectorias, dosis_profundidad, dosis_xy, dosis_cortes_3d).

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

**Repetición con 10⁵ historias y comparación con músculo homogéneo** (2026-11-23, con `python informe/generar_figuras.py`; figura `informe/figuras/multicapa_dz.pdf`). Mismas capas, 60 keV, semilla 12345, vóxeles 20 × 20 × 50:

| Rebanada | Phantom de capas | Músculo homogéneo (10 cm) | Cociente |
|---|---|---|---|
| 0–0.2 cm (adiposo) | (3.54 ± 0.09) × 10⁻¹⁵ Gy | (4.76 ± 0.11) × 10⁻¹⁵ Gy | 0.74 |
| 3.8–4.0 cm (músculo, antes del hueso) | (3.41 ± 0.10) × 10⁻¹⁵ Gy | (3.72 ± 0.10) × 10⁻¹⁵ Gy | 0.92 |
| 4.0–4.2 cm (hueso) | (1.465 ± 0.017) × 10⁻¹⁴ Gy | (3.63 ± 0.10) × 10⁻¹⁵ Gy | 4.04 |
| 5.0–5.2 cm (músculo, detrás del hueso) | (2.12 ± 0.08) × 10⁻¹⁵ Gy | (2.89 ± 0.09) × 10⁻¹⁵ Gy | 0.73 |
| 9.8–10 cm (músculo) | (6.3 ± 0.4) × 10⁻¹⁶ Gy | (9.3 ± 0.5) × 10⁻¹⁶ Gy | 0.67 |
| Energía depositada por fotón | 29.01 ± 0.08 keV | 20.46 ± 0.07 keV | 1.42 |

Balance de energía: error relativo 5.4 × 10⁻¹⁶ (capas) y 3.9 × 10⁻¹⁵ (músculo). La energía depositada con 10⁵ historias (29.01 ± 0.08 keV) es compatible con la de 10⁴ (28.78 ± 0.26 keV). El músculo detrás del hueso recibe un 27 % menos de dosis que en el bloque homogéneo. La diferencia antes del hueso (0.92, unas 2.3 desviaciones estándar) es compatible con que el hueso retrodispersa menos fotones que el músculo, pero no es significativa con esta estadística.

La dosis en el hueso es unas 4 veces la del músculo vecino. En el modelo, esto se debe al mayor coeficiente fotoeléctrico del hueso (Ca, P). **Advertencia:** sin transporte de electrones, el cambio de dosis en las interfaces músculo–hueso es abrupto; en la realidad, los electrones que cruzan la interfaz lo suavizan en distancias del orden de su alcance (≲ 0.1 mm a estas energías). Además, el músculo detrás del hueso recibe menos dosis porque el hueso atenúa el haz.

## 9.6 Dependencia con la energía del haz

Ejecutado el 2026-11-23 con `python informe/generar_figuras.py` (figura `informe/figuras/energia_tejidos.pdf`). Bloque homogéneo de 10 cm, haz de R = 1 cm, semilla 12345, N = 20 000 por punto, vóxeles 1 × 1 × 10 (solo se usa la energía total). Energía depositada en porcentaje de la incidente; incertidumbre ≤ 0.3 puntos:

| Tejido | 20 keV | 30 | 40 | 50 | 60 | 80 | 100 | 150 | 200 | 300 keV |
|---|---|---|---|---|---|---|---|---|---|---|
| Adiposo | 89.1 | 62.0 | 40.5 | 29.5 | 24.4 | 21.6 | 21.5 | 23.1 | 24.7 | 26.5 |
| Agua | 93.6 | 77.2 | 55.8 | 40.3 | 32.0 | 25.7 | 24.2 | 24.8 | 25.9 | 27.7 |
| Músculo | 93.9 | 79.3 | 58.5 | 43.2 | 34.0 | 27.1 | 25.5 | 25.9 | 26.9 | 28.6 |
| Hueso cortical | 98.6 | 97.2 | 94.6 | 92.3 | 88.5 | 78.6 | 68.4 | 54.8 | 50.0 | 47.6 |

- A 60 keV coinciden con las corridas de 10⁶ fotones de la sección 9.2 (24.4 frente a 24.6 %, 32.0 frente a 32.1 %, 34.0 frente a 34.1 %, 88.5 frente a 88.5 %).
- A baja energía casi toda la energía se deposita en cualquier tejido: domina el efecto fotoeléctrico y el bloque es muy opaco.
- En los tejidos blandos la fracción cae hasta un mínimo de 21–26 % alrededor de 100 keV y luego crece algo, porque en Compton el electrón recibe una fracción mayor de la energía del fotón a energías altas.
- La diferencia entre hueso y músculo es máxima alrededor de 60 keV (54 puntos) y supera los 40 puntos entre 40 y 100 keV.

La probabilidad fotoeléctrica μ_fot/μ_total de la misma figura se calcula directamente con los coeficientes de XCOM, sin simulación.

## 9.7 Validaciones

Ver `08_validacion_cientifica.md`.

## 9.8 Caso de aplicación: muslo humano

Sección media del muslo de un adulto, haz anteroposterior de R = 1 cm, bloque de 16.5 × 16.5 × 16.5 cm. Ejecutado el 2026-11-23.

```
python main.py --energia 60 --fotones 1000000 --semilla 12345 --lado 16.5 --capas "adiposo:1,musculo:2.9,hueso_cortical:0.75,adiposo:1.4,hueso_cortical:0.75,musculo:8.7,adiposo:1"
python partes/muslo.py           # dosis por capa, caso sin fémur y figuras (--recalcular para repetir)
```

Figuras en `figuras/anatomia/muslo/<E>keV_N1000000/` (40, 60, 80 y 100 keV). Dosis por capa en `resultados/anatomia/muslo/dosis_por_capa.json`.

**Origen de la geometría.** Diámetro: circunferencia media de 51.7 cm en hombres ≥ 20 años (McDowell et al., 2009, tabla 45), suponiendo sección circular. Grasa y músculo anterior: 9.9 ± 4.7 mm y 28.6 ± 7.1 mm por MRI (Mechelli et al., 2019, tabla 1). Fémur: lectura aproximada de las figuras 6 y 8 de Pueyo et al. (2003) al 50 % de su longitud. La grasa posterior se supone igual a la anterior y el músculo posterior se obtiene por diferencia.

Dosis media por capa a 60 keV (10⁻¹⁵ Gy por fotón; 10 lotes de 10⁵ historias, error estándar entre lotes):

| Capa | Espesor (cm) | Con fémur | Sin fémur | Cociente |
|---|---|---|---|---|
| Grasa anterior | 1.0 | 1.421 ± 0.008 | 1.488 ± 0.005 | 0.955 |
| Cuádriceps | 2.9 | 1.699 ± 0.004 | 1.902 ± 0.005 | 0.893 |
| Cortical anterior | 0.75 | 5.311 ± 0.008 | 1.654 ± 0.004 | 3.21 |
| Cavidad medular (adiposo) | 1.4 | 0.652 ± 0.004 | 1.461 ± 0.004 | 0.447 |
| Cortical posterior | 0.75 | 3.189 ± 0.009 | 1.260 ± 0.006 | 2.53 |
| Músculo posterior | 8.7 | 0.3532 ± 0.0008 | 0.6516 ± 0.0009 | 0.542 |
| Grasa posterior | 1.0 | 0.0854 ± 0.0010 | 0.1469 ± 0.0012 | 0.581 |

| Energía (keV) | E_dep con fémur | E_dep sin fémur | Dosis posterior con/sin fémur |
|---|---|---|---|
| 40 | 79.4 % | 70.7 % | 21.1 ± 0.1 % |
| 60 | 65.0 % | 50.2 % | 54.2 ± 0.1 % |
| 80 | 54.5 % | 41.9 % | 71.4 ± 0.2 % |
| 100 | 48.9 % | 39.2 % | 80.0 ± 0.2 % |

**Limitaciones.** Caso ilustrativo, no clínico: capas planas en lugar de un fémur cilíndrico, fuentes de poblaciones distintas, sin piel, cavidad medular como adiposo, haz monoenergético y deposición local de la energía.

**Referencias.** McDowell MA, Fryar CD, Ogden CL. *Anthropometric reference data for children and adults: United States, 1988–1994*. Vital Health Stat 11(249), 2009. · Mechelli F, Arendt-Nielsen L, Stokes M, Agyapong-Badu S. *Methods and Protocols* 2(3):58, 2019, doi:10.3390/mps2030058. · Pueyo J, Ripalda P, Forriol F. *Rev Ortop Traumatol* 47:354–361, 2003.

## 9.9 Cráneo: dosis en el ojo en una TC de cabeza

Cabeza de vóxeles de 1 mm, 60 keV salvo en el barrido de energía, sin protección ocular. Ejecutado el 2026-11-24: 26 escenarios, 1.17 × 10⁸ fotones, `python partes/craneo.py --recalcular`. Datos en `resultados/anatomia/craneo/resultados.json`; figuras en `figuras/anatomia/craneo/`.

Dosis por fotón **emitido** (10⁻¹⁶ Gy, ± error estándar). Los barridos de 15 cm y los cortes de 1 cm no se comparan directamente: la misma cantidad de fotones se reparte en longitudes distintas.

| Escenario | Cristalino | Retina | Humor vítreo | Cerebro |
|---|---|---|---|---|
| Barrido, 50 keV | 7.1 ± 0.3 | 6.49 ± 0.15 | 7.01 ± 0.07 | 4.940 ± 0.004 |
| Barrido, 60 keV | 6.6 ± 0.3 | 6.95 ± 0.15 | 6.84 ± 0.07 | 5.893 ± 0.005 |
| Barrido, 80 keV | 8.1 ± 0.3 | 7.76 ± 0.15 | 8.02 ± 0.07 | 7.472 ± 0.005 |
| Barrido, 100 keV | 10.4 ± 0.4 | 9.60 ± 0.16 | 9.90 ± 0.08 | 9.233 ± 0.006 |
| Corte en los ojos, de frente | 174.0 ± 3.5 | 75.22 ± 1.11 | 99.74 ± 0.58 | 4.209 ± 0.009 |
| Corte en los ojos, desde atrás | 1.6 ± 0.3 | 2.29 ± 0.19 | 2.58 ± 0.09 | 6.549 ± 0.011 |
| Corte en los ojos, girando | 80.8 ± 2.4 | 35.11 ± 0.76 | 46.90 ± 0.40 | 6.365 ± 0.011 |
| Corte 2 cm arriba, girando | 2.1 ± 0.3 | 4.43 ± 0.23 | 3.13 ± 0.08 | 8.030 ± 0.010 |
| Barrido recto | 6.5 ± 0.3 | 6.85 ± 0.15 | 6.93 ± 0.07 | 5.902 ± 0.005 |
| Barrido inclinado 20° | 0.6 ± 0.1 | 1.01 ± 0.06 | 0.85 ± 0.02 | 6.544 ± 0.005 |

- **Altura del corte:** a la altura de los ojos el cristalino recibe 40 ± 6 veces más que con el corte 2 cm más arriba. A 5 cm la razón es 310 ± 94, con mucha incertidumbre.
- **Dirección:** el haz fijo de frente da al cristalino 110 ± 20 veces la dosis del haz desde atrás; con el tubo girando es 0.464 ± 0.017 de la frontal.
- **Energía:** entre 50 y 100 keV la dosis por fotón aumenta 1.46 ± 0.09 veces en el cristalino y 1.869 ± 0.002 en el cerebro.
- **Inclinación de 20°:** a igual número de fotones por cm de barrido, la dosis del cristalino se divide por 13.9 ± 2.3 (queda en 7.2 ± 1.2 %) y la de la retina queda en 11.9 ± 0.7 %. Por fotón emitido el factor del cristalino es 11.2 ± 1.9. El barrido recto contiene geométricamente el 99.4 % del volumen del cerebro y el inclinado el **90.0 %**: las órbitas salen del campo, pero la cobertura no es idéntica.
- `energia_60` e `inclinacion_0` son la misma configuración con semillas distintas: cristalino 6.6 ± 0.3 y 6.5 ± 0.3, compatibles.
- Balance de energía: error relativo ≤ 2.8 × 10⁻¹⁵ en todos los escenarios.

**Limitaciones.** Cabeza geométrica de dimensiones aproximadas, sin contrastar con valores de referencia; retina de 1 mm por el tamaño de vóxel; haz monoenergético, sin filtro en corbatín; deposición local; dosis por fotón emitido, no mGy. No es un resultado clínico.

## 9.10 Otras configuraciones: orden de las capas, energía y radio del haz

N = 10⁶, semilla 12345. Espesores en cm; haz de R = 1 cm salvo indicación.

| Phantom | E (keV) | E_dep (keV/fotón) | E_dep (%) | Transmitidos (%) | Retrodispersados (%) | Laterales (%) |
|---|---|---|---|---|---|---|
| agua 3, hueso 1, adiposo 2, músculo 4 | 30 | 25.752 ± 0.010 | 85.8 | 0.5 | 12.4 | 2.4 |
| agua 3, hueso 1, adiposo 2, músculo 4 | 60 | 29.651 ± 0.026 | 49.4 | 16.7 | 20.0 | 21.4 |
| agua 3, hueso 1, adiposo 2, músculo 4 | 100 | 31.958 ± 0.033 | 32.0 | 28.4 | 21.1 | 34.3 |
| músculo 4, adiposo 2, hueso 1, agua 3 | 60 | 26.711 ± 0.025 | 44.5 | 16.3 | 21.5 | 26.2 |
| agua 10, haz R = 1 cm | 60 | 19.231 ± 0.022 | 32.1 | 24.1 | 21.7 | 32.4 |
| agua 10, haz R = 5 cm | 60 | 17.185 ± 0.021 | 28.6 | 21.9 | 18.4 | 41.0 |

- Invertir el orden de las capas cambia la energía depositada de 29.65 a 26.71 keV: con el hueso más profundo le llega un haz más atenuado.
- Con R = 5 cm el haz llega al borde del bloque y escapan más fotones por los lados (41.0 % frente a 32.4 %).
- Agua dividida en capas de 3, 4 y 3 cm (N = 10⁵) da exactamente el mismo resultado que el bloque homogéneo: 19.287 ± 0.071 keV. Las fronteras entre capas iguales no alteran el transporte.
- También se ejecutaron corridas con 10⁴ y 10⁵ fotones, compatibles con estas: R = 5 cm, 17.20 ± 0.21 y 17.28 ± 0.07 keV; agua–hueso–adiposo–músculo a 60 keV, 29.49 ± 0.26 y 29.64 ± 0.08 keV.
