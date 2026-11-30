# 8. Validación científica

Las secciones 8.1–8.6 se reproducen con `python main.py --validar` (33 s); las tablas completas están en `resultados/validacion/` y las figuras en `figuras/validacion/` (ejecución del 2026-11-04, semillas fijas). La sección 8.7 reúne comprobaciones adicionales hechas a mano durante la auditoría del 2026-11-18: no forman parte de `--validar`, pero se indica cómo repetirlas.

Tipos de comprobación:
- **Prueba de software**: los tests de pytest.
- **Validación analítica**: comparación con una solución exacta del mismo modelo.
- **Validación con datos de referencia**: NIST.
- **Comparación con códigos externos**: **no realizada**.

## Resumen

| Comprobación | Tipo | Resultado | Sección |
|---|---|---|---|
| Interpolación de coeficientes frente a XCOM (240 valores) | datos de referencia | error ≤ 0.45 % | 8.1 |
| Tablas del proyecto frente a la segunda base del NIST (Hubbell y Seltzer) | datos de referencia | ≤ 0.31 % fuera de los bordes | 8.7.1 |
| Energía transferida del modelo frente a μ_en/ρ (fórmula) | datos de referencia | ≤ 1.25 % | 8.2 |
| Energía depositada por la **simulación** en una lámina delgada frente a μ_en/ρ | datos de referencia | compatible dentro de 1.3–3 % (estadística) | 8.7.3 |
| Primarios sin colisión frente a Beer-Lambert (agua y capas) | analítica | máx \|z\| = 2.87 en 80 puntos; 1.36 en capas | 8.3 |
| Beer-Lambert en las 12 simulaciones de producción | analítica | máx \|z\| = 1.93 | 8.7.4 |
| Distribución angular de Klein-Nishina | analítica | χ²: p = 0.29–0.43 | 8.4 |
| Conservación de la energía | exacta | error < 4 × 10⁻¹⁴ | 8.5 y 09 |
| Convergencia 1/√N | estadística | incert. rel. × √N = 1.16–1.17 | 8.6 |
| Error estándar frente a la dispersión de 40 réplicas | estadística | cociente 0.91 y 1.13 (compatible con 1) | 8.7.2 |
| Woodcock: fracción sin interactuar frente a exp(−Σμᵢ Lᵢ) | analítica | aprobada (`test_woodcock.py`) | pruebas |
| Woodcock frente al motor de capas, misma geometría y haz | consistencia interna | compatible dentro del error estadístico (`test_woodcock.py`) | pruebas |
| Comparación con Geant4/EGSnrc | código externo | **no realizada** | 8.8 |

## 8.1 Interpolación de coeficientes frente a XCOM (datos de referencia)

Se pidieron a XCOM 15 energías por material que **no** están en las tablas del proyecto (1.1–255 keV), y se compararon con la interpolación log-log. Son 240 comparaciones: 4 materiales × 15 energías × 4 magnitudes.

| Material | coherente | incoherente | fotoeléctrico | total |
|---|---|---|---|---|
| agua | 0.40 % | 0.45 % | 0.14 % | 0.13 % |
| adiposo | 0.37 % | 0.41 % | 0.12 % | 0.11 % |
| músculo | 0.27 % | 0.20 % | 0.09 % | 0.11 % |
| hueso cortical | 0.22 % | 0.21 % | 0.09 % | 0.10 % |

(Error relativo máximo en valor absoluto.) Además, en todas las tablas la suma de los procesos parciales coincide con el total tabulado por XCOM dentro del 0.07 %, que es el redondeo a 4 cifras. Detalle: `xcom_interpolacion.csv`.

## 8.2 Energía transferida del modelo frente a μ_en/ρ de NIST (agua)

Esta comprobación evalúa la **fórmula** del modelo (datos de XCOM + Klein-Nishina), no la simulación: no transporta fotones. La comprobación equivalente con la simulación completa está en la sección 8.7.3.

Del modelo se calcula μ_tr/ρ = τ/ρ + (σ_inc/ρ)·⟨T⟩/E. Aquí τ/ρ y σ_inc/ρ son los coeficientes fotoeléctrico e incoherente de XCOM, y ⟨T⟩/E es la fracción media de energía que Klein-Nishina cede al electrón. Se compara con μ_en/ρ de Hubbell y Seltzer (NIST). En agua, μ_en ≈ μ_tr porque las pérdidas radiativas son despreciables.

| E (keV) | 1 | 10 | 20 | 30 | 60 | 80 | 100 | 150 | 300 |
|---|---|---|---|---|---|---|---|---|---|
| diferencia | +0.27 % | +0.06 % | 0.00 % | −0.25 % | −1.25 % | −1.24 % | −1.01 % | −0.53 % | −0.14 % |

Máximo: 1.25 % a 60 keV. La diferencia se concentra donde domina Compton a baja energía, que es donde Klein-Nishina (electrón libre) se aparta más del tratamiento con ligadura de la referencia. Que esa sea la causa es una interpretación plausible, no una conclusión demostrada. Detalle: `mu_en_agua.csv` y la figura `mu_en_agua.png`.

## 8.3 Beer-Lambert para primarios sin colisión (validación analítica)

Se usó la fracción de historias cuya primera interacción ocurre más allá de z, comparada con e^{−μz}. Agua, N = 20 000 por energía, z = 0.5–10 cm (20 profundidades):

| E (keV) | μ (cm⁻¹) | máx \|z-score\| | ejemplo z = 1 cm: simulado / teórico |
|---|---|---|---|
| 20 | 0.810 | 1.68 | 0.4481 / 0.4449 |
| 60 | 0.206 | 1.90 | 0.8161 / 0.8140 |
| 100 | 0.171 | 0.93 | 0.8440 / 0.8431 |
| 300 | 0.119 | 2.87 | 0.8895 / 0.8882 |

z-score = (simulado − teórico)/σ_binomial. Los puntos de una misma energía están correlacionados porque S(z) es acumulativa. A 300 keV todos se desviaron en el mismo sentido; al repetir con N = 100 000 y dos semillas distintas, los z-scores fueron +0.59, +0.69, −0.50 y −1.39. No hay sesgo sistemático.

**Phantom de capas** (adiposo 2 cm, músculo 3 cm, hueso 1 cm, músculo 4 cm; 60 keV; N = 20 000): frente a exp(−Σμ_j d_j), máx |z-score| = 1.36 en 7 profundidades. Esto valida el tratamiento de la profundidad óptica en las interfaces.

**Transmisión total frente a primarios** (fotones que salen por z = 10 cm / incidentes):

| E | todos los transmitidos | primarios e^{−μ·10} |
|---|---|---|
| 20 keV | 0.0006 | 0.0003 |
| 60 keV | 0.240 | 0.128 |
| 100 keV | 0.331 | 0.181 |
| 300 keV | 0.501 | 0.305 |

La transmisión total supera a la de Beer-Lambert por la contribución de los fotones dispersados. Por eso Beer-Lambert solo se usa para los primarios.

## 8.4 Klein-Nishina (validación analítica)

Se tomaron 100 000 muestras de cos θ por energía y se compararon con la distribución analítica (40 bins, χ²):

| E (keV) | χ² / g.l. | p-valor | ⟨cos θ⟩ muestreado / analítico | ⟨E'⟩ muestreado / analítico (keV) |
|---|---|---|---|---|
| 20 | 39.9 / 39 | 0.43 | 0.0308 / 0.0294 | 19.28 / 19.28 |
| 100 | 43.5 / 39 | 0.29 | 0.1171 / 0.1177 | 86.20 / 86.20 |
| 300 | 40.5 / 39 | 0.40 | 0.2323 / 0.2324 | 219.1 / 219.1 |

La conservación E = E' + T se cumple con error máximo de 0 keV, y en las pruebas con tolerancia relativa de 10⁻¹⁴. Las pruebas automáticas también comprueban el límite de Thomson (E → 0), la retrodispersión con E = m_ec² (E' = E/3) y que el muestreo no es uniforme.

## 8.5 Conservación de energía

Seis simulaciones: agua a 1.5, 20, 60 y 300 keV, y el phantom de capas a 30 y 100 keV, con N = 5000. El error relativo máximo del balance incidente = depositada + escapada + no_contabilizada fue 7.2 × 10⁻¹⁶ (redondeo). En ninguna hubo energía no contabilizada ni depositada por corte.

## 8.6 Convergencia (agua, 60 keV, misma semilla)

| N | E depositada (keV/fotón) | incert. rel. | incert. rel. × √N | D(z) 1.ª rebanada: incert. rel. | tiempo (s) |
|---|---|---|---|---|---|
| 100 | 21.8 ± 2.3 | 10.7 % | 1.07 | 25 % | 0.01 |
| 1 000 | 18.8 ± 0.7 | 3.7 % | 1.17 | 15 % | 0.10 |
| 10 000 | 18.69 ± 0.22 | 1.17 % | 1.17 | 4.9 % | 0.92 |
| 100 000 | 19.13 ± 0.07 | 0.37 % | 1.16 | 1.5 % | 9.0 |

Desde N = 1000, la incertidumbre relativa × √N es constante (1.16–1.17): la convergencia sigue 1/√N. Con N = 100 la estimación de la propia varianza es todavía ruidosa. Figura: `convergencia.png`.

Nota: todas las N usan la misma semilla, así que las primeras 100 historias de cada corrida son las mismas. Las estimaciones están anidadas, no son independientes. Por eso esta tabla muestra cómo baja la incertidumbre, pero no prueba por sí sola que el error estándar esté bien calculado. Eso se comprueba con réplicas independientes en la sección 8.7.2.

## 8.7 Comprobaciones adicionales (auditoría del 2026-11-18)

Se ejecutaron a mano con el código del proyecto, **sin modificarlo**. Los fragmentos de código permiten repetirlas desde la carpeta raíz con `python -c "..."` o en un script aparte, después de `import sys; sys.path.insert(0, "src")`.

### 8.7.1 Tablas del proyecto frente a la segunda base del NIST

Los coeficientes totales μ/ρ interpolados del proyecto, que vienen de XCOM, se compararon con las tablas de Hubbell y Seltzer (NISTIR 5632), una base distinta del NIST. Para los tejidos se usaron las páginas `ComTab/adipose.html`, `muscle.html` y `bone.html`; para el agua, `datos/agua_mu_en_nist.csv`.

| Material | Energías comparadas (1–300 keV) | Diferencia máxima fuera de los bordes |
|---|---|---|
| agua | 20 | 0.05 % |
| adiposo | 28 | 0.13 % |
| músculo | 33 | 0.12 % |
| hueso cortical | 33 | 0.31 % |

En los bordes de absorción los valores también coinciden. Por ejemplo, en el borde K del fósforo en el hueso: debajo, 482.4 (NIST) frente a 482.2 cm²/g (proyecto); encima, 711.4 frente a 711.3. La única diferencia es la posición del borde: XCOM la da con 4 cifras (2.145 keV) y Hubbell y Seltzer con 5 (2.1455 keV). En el modelo, el borde queda desplazado 0.5 eV, lo que es despreciable.

### 8.7.2 ¿El error estándar es correcto? (40 réplicas independientes)

Se hicieron 40 simulaciones de agua a 60 keV con N = 2000, vóxeles 5 × 5 × 10 y semillas 1000 a 1039. La dispersión real de los 40 resultados se comparó con el error estándar que calcula `TallyHistorias` en cada una.

| Magnitud | Dispersión entre réplicas | Error estándar medio calculado | Cociente |
|---|---|---|---|
| Energía depositada por fotón | 0.4523 keV | 0.4987 keV | 0.91 |
| D(z), 3.ª rebanada | 3.81 × 10⁻¹⁶ Gy | 3.37 × 10⁻¹⁶ Gy | 1.13 |

Con 40 réplicas, la desviación estándar tiene una incertidumbre relativa de ≈ 1/√78 ≈ 11 %, así que ambos cocientes son compatibles con 1. El estimador por historia da incertidumbres correctas.

```python
from simulacion import ConfiguracionSimulacion, simular
import numpy as np
r = [simular(ConfiguracionSimulacion(energia_kev=60, n_fotones=2000, semilla=1000 + s,
                                     voxeles=(5, 5, 10), n_trayectorias=0)) for s in range(40)]
medias = [x.tally_total.media()[0] for x in r]
errores = [x.tally_total.error_estandar()[0] for x in r]
print(np.std(medias, ddof=1) / np.mean(errores))
```

### 8.7.3 La simulación completa frente a μ_en/ρ del NIST (lámina delgada)

En una lámina muy delgada casi toda la energía se deposita en la primera colisión. Por eso la energía depositada por fotón debe ser ≈ E·(μ_tr/μ)(1 − e^(−μt)). Se simuló agua de t = 0.05 cm, con una sección de 0.2 × 0.2 cm y un haz de radio 0.1 cm (estrecha, para que los fotones dispersados escapen sin volver a interactuar), y semilla 7.

| E | N | E depositada (keV/fotón) | Modelo, 1.ª colisión | z | μ_tr/ρ efectivo de la simulación | μ_en/ρ NIST | Diferencia |
|---|---|---|---|---|---|---|---|
| 20 keV | 200 000 | 0.5343 ± 0.0072 | 0.5393 | −0.70 | 0.5452 | 0.5503 | −0.9 ± 1.3 % |
| 60 keV | 400 000 | 0.0929 ± 0.0028 | 0.0940 | −0.42 | 0.0311 | 0.0319 | −2.5 ± 3.0 % |
| 150 keV | 400 000 | 0.2061 ± 0.0046 | 0.2054 | +0.14 | 0.0276 | 0.0276 | −0.2 ± 2.2 % |

La simulación reproduce el μ_en/ρ del NIST dentro de su incertidumbre estadística. Así se valida toda la cadena (transporte → interacción → depósito → tally), aunque con una precisión del 1–3 %, limitada por el número de fotones.

```python
from simulacion import ConfiguracionSimulacion, simular
r = simular(ConfiguracionSimulacion(energia_kev=60, n_fotones=400_000, semilla=7, capas=[("agua", 0.05)],
                                    lado_x_cm=0.2, lado_y_cm=0.2, radio_haz_cm=0.1,
                                    voxeles=(1, 1, 1), n_trayectorias=0))
print(r.tally_total.media()[0], r.tally_total.error_estandar()[0])
```

### 8.7.4 Beer-Lambert en las simulaciones de producción

En las 12 simulaciones de `09_resultados.md` (4 materiales × 10⁴, 10⁵ y 10⁶ fotones), la fracción de primarios que atravesó los 10 cm sin interactuar se comparó con e^(−μ·10). El |z-score| máximo fue 1.93 (hueso, N = 10⁵). Con N = 10⁶: adiposo 0.1534 frente a 0.1534; agua 0.1281 frente a 0.1276; músculo 0.1169 frente a 0.1165; hueso 0.0024 frente a 0.0024. Como las corridas de un mismo material comparten semilla, no son independientes entre sí.

## 8.8 Comparación con códigos externos

**No realizada.** No se ejecutó Geant4, EGSnrc, PENELOPE ni MCNP. Una comparación futura debería fijar el mismo phantom, el mismo haz y, sobre todo, la misma física: en esos códigos habría que desactivar el transporte de electrones (o usar un corte de producción alto) y la fluorescencia, y elegir el mismo tratamiento de Rayleigh. Las magnitudes a comparar serían D(z) en rebanadas y la fracción retrodispersada.

## 8.9 Lo que estas validaciones no demuestran

- Que la dosis cerca de interfaces sea correcta (no hay transporte de electrones).
- Que la distribución angular de Rayleigh sea correcta (aproximación).
- Que la **contribución de los fotones dispersados** a D(z) y D(x, y) sea correcta: Beer-Lambert valida solo a los primarios, y la lámina delgada solo la primera colisión.
- La exactitud absoluta de D(z) frente a medidas experimentales: no se compararon.
