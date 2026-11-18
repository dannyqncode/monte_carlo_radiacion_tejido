# 8. Validación científica

Comando: `python main.py --validar` (33 s). Tablas completas en `resultados/validacion/` y figuras en `figuras/validacion/`. Ejecución del 2026-11-04 con semillas fijas.

Tipos de comprobación:
- **Prueba de software**: los tests de pytest.
- **Validación analítica**: comparación con una solución exacta del mismo modelo.
- **Validación con datos de referencia**: NIST.
- **Comparación con códigos externos**: **no realizada**.

## 8.1 Interpolación de coeficientes frente a XCOM (datos de referencia)

Se pidieron a XCOM 15 energías por material que **no** están en las tablas del proyecto (1.1–255 keV), y se compararon con la interpolación log-log. Son 240 comparaciones: 4 materiales × 15 energías × 4 magnitudes.

| Material | coherente | incoherente | fotoeléctrico | total |
|---|---|---|---|---|
| agua | 0.40 % | 0.45 % | 0.14 % | 0.13 % |
| adiposo | 0.37 % | 0.41 % | 0.12 % | 0.11 % |
| músculo | 0.27 % | 0.20 % | 0.09 % | 0.11 % |
| hueso cortical | 0.22 % | 0.21 % | 0.09 % | 0.10 % |

(Error relativo máximo en valor absoluto.) Además, en todas las tablas la suma de los procesos parciales coincide con el total tabulado por XCOM dentro del 0.07 %, que es el redondeo a 4 cifras. Detalle: `xcom_interpolacion.csv`.

## 8.2 Energía transferida frente a μ_en/ρ de NIST (datos de referencia, agua)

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

## 8.7 Comparación con códigos externos

**No realizada.** No se ejecutó Geant4, EGSnrc, PENELOPE ni MCNP. Una comparación futura debería fijar el mismo phantom, el mismo haz y, sobre todo, la misma física: en esos códigos habría que desactivar el transporte de electrones (o usar un corte de producción alto) y la fluorescencia, y elegir el mismo tratamiento de Rayleigh. Las magnitudes a comparar serían D(z) en rebanadas y la fracción retrodispersada.

## 8.8 Lo que estas validaciones no demuestran

- Que la dosis cerca de interfaces sea correcta (no hay transporte de electrones).
- Que la distribución angular de Rayleigh sea correcta (aproximación).
- La exactitud absoluta de D(z) frente a medidas experimentales: no se compararon.
