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

- Python puro, historia por historia: ~0.1 ms por historia a 60 keV. Medido: 10⁶ historias tardaron 89–109 s (una corrida, 208 s). 10⁷ historias llevarían ~15–20 minutos (estimación).
- Con 10⁶ fotones la incertidumbre estadística de la energía depositada es ≈ 0.1 %, menor que las incertidumbres del modelo (hasta 1.25 % en la energía transferida y ~2 % por Rayleigh a 20 keV). Simular más no mejora la exactitud.
- `main.py` no está paralelizado; los casos de `partes/` reparten lotes independientes entre procesos.

## Limitaciones geométricas

- `main.py` y el muslo usan capas planas perpendiculares a z. La geometría de vóxeles solo se usa en la cabeza (`partes/craneo.py`), que es un modelo de elipsoides, no una imagen de un paciente.
- Cabeza: dimensiones aproximadas sin contrastar con valores de referencia (por ejemplo ICRP 89); vóxeles de 1 mm, con la retina de un vóxel de espesor.
- TC de cabeza: haz monoenergético, sin filtro en corbatín ni mesa; las dosis son por fotón emitido, no mGy clínicos.
- Las partes de vóxeles no se configuran desde la ventana: se ejecutan con `python partes/craneo.py`.

## Lo que falta validar

- La **contribución de los fotones dispersados** a D(z) y D(x, y). Beer-Lambert valida a los primarios y la lámina delgada valida la primera colisión, pero la forma completa de D(z) no se ha comparado con ninguna referencia independiente (código externo, datos publicados o medidas).
- La dosis cerca de las interfaces entre tejidos (requiere transporte de electrones).
- El efecto real de la aproximación de Rayleigh: solo se acotó comparando `thomson` con `omitir`.

## Detalles menores del código detectados en la auditoría (2026-11-18)

No afectan a ninguno de los resultados publicados en `09_resultados.md`. Se documentan aquí y el código no se modificó.

| Detalle | Efecto | Situación en los resultados |
|---|---|---|
| El corte de energía solo se aplica después de una dispersión | Con `--corte` mayor que la energía inicial, el fotón inicial se transportaría igual | No ocurre con el corte por defecto (1 keV) |
| No se admite un haz de radio 0 (haz puntual), y el mensaje dice "el haz debe caber en la cara de entrada" | Solo impide un caso de configuración | Todas las simulaciones usan R = 1 cm o R = 0.1 cm |
| `validacion.py` mezcla números y texto en la columna `z_cm` de `beer_lambert.csv` (fila `transmision_total_z10`) | Solo afecta a quien lea ese CSV con otro programa | Los valores son correctos |
| La convergencia de `--validar` usa la misma semilla para todas las N | Las estimaciones están anidadas | Se complementa con las réplicas independientes de la sección 8.7.2 |

## Trabajo futuro sugerido (en orden)

1. Comparación con un código de referencia (EGSnrc, PENELOPE o Geant4) en condiciones equivalentes: misma física, electrones sin transportar o con corte alto, mismo phantom y mismo haz. Validaría la contribución de los dispersados.
2. Separar en D(z) la componente primaria (primera colisión) y compararla con su solución analítica, E·(μ_tr/ρ)·e^(−μz) por rebanada.
3. Incorporar a `python main.py --validar` las comprobaciones manuales de la sección 8.7 (réplicas y lámina delgada).
4. Factores de forma de Rayleigh y S(x, Z) a partir de datos publicados (Hubbell et al., 1975, o EPDL97), comprobando que al integrarlos se recuperen μ_coh y μ_inc de XCOM.
5. Transporte de electrones simplificado (CSDA) para evaluar el efecto en las interfaces.
6. Espectros de rayos X polienergéticos.
7. Vectorización o paralelización para 10⁷ historias o más.
