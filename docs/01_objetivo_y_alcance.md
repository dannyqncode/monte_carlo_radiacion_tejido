# 1. Objetivo y alcance

## Problema científico

Cuando un haz de fotones de baja y media energía (rayos X de 1–300 keV) entra en un medio material, parte de los fotones atraviesa el medio sin interactuar, parte se dispersa y parte se absorbe. La energía que los fotones ceden a los electrones del medio termina depositándose en él y produce dosis absorbida. Calcular dónde y cuánta energía se deposita no tiene solución analítica cerrada cuando se incluyen las dispersiones múltiples, la geometría finita y las capas de distintos materiales. El método Monte Carlo resuelve el problema simulando historias individuales de fotones y promediando.

## Objetivo general

Desarrollar un motor Monte Carlo propio, en Python, para el transporte de fotones en un phantom de capas y el cálculo de la energía depositada y de la dosis, con su incertidumbre estadística, y verificar el modelo frente a soluciones analíticas y datos de referencia.

## Objetivos específicos

1. Representar los materiales (agua y tejidos ICRU-44) con datos de NIST XCOM y NISTIR 5632.
2. Implementar la selección de interacciones (fotoeléctrico, Compton, Rayleigh) y el muestreo de Klein-Nishina.
3. Transportar fotones a través de capas conservando la profundidad óptica en las interfaces.
4. Calcular la energía depositada por vóxel, D(z), D(x, y) y su incertidumbre por historia.
5. Validar: interpolación frente a XCOM, Beer-Lambert para primarios, Klein-Nishina, balance de energía, convergencia 1/√N y energía transferida frente a μ_en/ρ de NIST.

## Estado de los objetivos (2026-11-18)

| Objetivo | Estado | Evidencia |
|---|---|---|
| 1. Materiales con datos NIST | Cumplido | 4 materiales de 1 a 300 keV; interpolación ≤ 0.45 % frente a XCOM y ≤ 0.31 % frente a NISTIR 5632 (`08`, secciones 8.1 y 8.7.1) |
| 2. Interacciones y Klein-Nishina | Cumplido, con aproximaciones | Klein-Nishina validado con χ² (8.4); Rayleigh aproximado (`05`) |
| 3. Transporte por capas | Cumplido | Beer-Lambert en agua y en capas (8.3); τ conservada en interfaces (`06`) |
| 4. Energía depositada, D(z), D(x, y) e incertidumbre | Cumplido, con deposición local | 12 simulaciones en 4 materiales (`09`); error estándar comprobado con réplicas (8.7.2) |
| 5. Validación | Cumplida salvo la comparación externa | XCOM, Beer-Lambert, Klein-Nishina, balance, 1/√N, μ_en/ρ del NIST (`08`); sin comparación con otro código (8.8) |

## Alcance

| Aspecto | Alcance actual |
|---|---|
| Partícula | Fotones (los electrones **no** se transportan) |
| Energía | 1–300 keV, haz monoenergético |
| Materiales | Agua líquida; tejido adiposo, músculo esquelético y hueso cortical (ICRU-44). Para la cabeza, además: tejido blando, cerebro, cristalino y aire |
| Geometría | Caja de 10 × 10 × 10 cm (configurable), capas perpendiculares a z; cabeza de vóxeles de 1 mm |
| Haz | Circular, radio 1 cm (configurable), uniforme, entra por z = 0 en dirección +z; haz de TC en abanico para la cabeza |
| Magnitudes | Energía depositada por vóxel, D(z), D(x, y), D 3D, incertidumbres, balance de energía |
| Unidades | keV, cm, g/cm³, cm²/g, cm⁻¹, Gy (por fotón incidente) |

## Fuera del alcance

- Transporte de electrones (fotoelectrones, electrones Compton, Auger).
- Fluorescencia de rayos X.
- Distribución angular de Rayleigh con factores de forma.
- Haces polienergéticos (espectros de tubo de rayos X).
- Uso clínico: los resultados no sirven para planificar tratamientos.
