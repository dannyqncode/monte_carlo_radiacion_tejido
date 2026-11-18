# 10. Limitaciones y trabajo futuro

## Física no implementada

| Elemento | Consecuencia | Qué haría falta |
|---|---|---|
| Transporte de electrones | La "dosis" es energía transferida, depositada en el punto de interacción. No hay desequilibrio electrónico cerca de interfaces ni build-up electrónico | Historia condensada de electrones (con datos de poder de frenado de ESTAR y dispersión múltiple) |
| Fluorescencia de rayos X | La energía de ligadura se deposita localmente. En hueso (Ca K, ~3.7 keV) puede viajar algo antes de absorberse | Rendimientos de fluorescencia y energías de líneas de una base de datos (por ejemplo, EADL) |
| Factores de forma de Rayleigh | La distribución angular es aproximada (`thomson` u `omitir`). A 20 keV la elección cambia la energía depositada en ~2 % | F(x, Z) de Hubbell et al. (1975) o EPDL97, combinados según la composición |
| Función de dispersión incoherente S(x, Z) y Doppler | Ángulos Compton de electrón libre; el modelo transfiere hasta un 1.25 % menos de energía que μ_en de NIST | S(x, Z) y perfiles de Compton |
| Haces polienergéticos | Solo haces monoenergéticos | Muestrear la energía de un espectro de tubo de rayos X |

## Aproximaciones de datos

- Interpolación log-log entre nodos de XCOM: error ≤ 0.45 % frente a valores de XCOM fuera de la malla.
- Densidades y composiciones de ICRU-44 (NISTIR 5632, tabla 2): son tejidos de referencia, no de un paciente concreto.
- Los datos se usan solo entre 1 y 300 keV. No se extrapola.

## Limitaciones estadísticas

- Con 10⁴ fotones, los vóxeles alejados del haz tienen incertidumbres relativas del 50 % o más, y muchos no reciben ningún depósito.
- Para mapas 3D con incertidumbre < 5 % fuera del haz harían falta del orden de 10⁶–10⁷ historias.
- No se usan técnicas de reducción de varianza.

## Limitaciones de rendimiento

- Python puro, historia por historia: ~0.1 ms por historia a 60 keV en agua. 10⁶ historias ≈ 2 minutos.
- No hay paralelización.

## Limitaciones geométricas

- Solo capas planas perpendiculares a z, dentro de una caja. No hay inclusiones (por ejemplo, un cilindro de hueso) ni geometría voxelizada desde imágenes.

## Trabajo futuro sugerido (en orden)

1. Comparación con un código de referencia (EGSnrc, PENELOPE o Geant4) en condiciones equivalentes: misma física, electrones sin transportar o con corte alto, mismo phantom y mismo haz.
2. Factores de forma de Rayleigh y S(x, Z) a partir de datos publicados.
3. Transporte de electrones simplificado (CSDA) para evaluar el efecto en las interfaces.
4. Espectros de rayos X polienergéticos.
5. Vectorización o paralelización para 10⁶–10⁷ historias.
