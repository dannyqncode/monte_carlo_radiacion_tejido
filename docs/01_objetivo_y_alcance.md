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

## Alcance

| Aspecto | Alcance actual |
|---|---|
| Partícula | Fotones (los electrones **no** se transportan) |
| Energía | 1–300 keV, haz monoenergético |
| Materiales | Agua líquida; tejido adiposo, músculo esquelético y hueso cortical (ICRU-44) |
| Geometría | Caja de 10 × 10 × 10 cm (configurable), capas perpendiculares a z |
| Haz | Circular, radio 1 cm, uniforme, entra por z = 0 en dirección +z |
| Magnitudes | Energía depositada por vóxel, D(z), D(x, y), D 3D, incertidumbres, balance de energía |
| Unidades | keV, cm, g/cm³, cm²/g, cm⁻¹, Gy (por fotón incidente) |

## Fuera del alcance

- Transporte de electrones (fotoelectrones, electrones Compton, Auger).
- Fluorescencia de rayos X.
- Distribución angular de Rayleigh con factores de forma.
- Haces polienergéticos (espectros de tubo de rayos X).
- Uso clínico: los resultados no sirven para planificar tratamientos.
