# 7. Cálculo de energía depositada y dosis

Código: `src/dosimetria.py`, `src/estadistica.py` y `src/simulacion.py`.

## Aproximación de deposición local

**El motor no transporta electrones.** La energía que un fotón transfiere a electrones (toda E en el fotoeléctrico, T = E − E' en Compton) se deposita en el punto de la interacción. Por tanto, la "dosis" calculada es en realidad la **energía transferida por unidad de masa**: se parece al kerma de colisión, porque en agua y a estas energías las pérdidas radiativas de los electrones son despreciables.

Esta aproximación es razonable cuando el alcance de los electrones es pequeño frente al vóxel. Estimación propia, integrando el poder de frenado total de NIST ESTAR para agua líquida: R ≈ 0.003 mm (10 keV), 0.018 mm (30 keV), 0.14 mm (100 keV) y 0.85 mm (300 keV). El electrón Compton más energético a 300 keV tiene ~162 keV. Con vóxeles de 0.2–0.5 cm el error espacial es pequeño en un medio homogéneo. **Cerca de interfaces entre materiales distintos (por ejemplo, músculo–hueso) la aproximación no reproduce el desequilibrio electrónico**, y la dosis cerca de la interfaz no debe interpretarse como dosis física.

## Contabilidad de la energía (keV, suma sobre historias)

| Término | Significado |
|---|---|
| `incidente` | N · E₀ |
| `transferida_fotoelectrico` | energía de los fotones absorbidos |
| `transferida_compton` | Σ (E − E') en las dispersiones Compton |
| `depositada_corte` | energía de fotones bajo el corte, depositada localmente |
| `depositada` | suma de las tres anteriores (= energía en los tallies) |
| `escapada` | energía de los fotones que salen de la caja |
| `no_contabilizada` | fotones terminados por límite de eventos o error numérico |

Se cumple incidente = depositada + escapada + no_contabilizada (se comprueba en cada ejecución).

## Masa de los vóxeles y conversión de unidades

- Volumen: V = Δx Δy Δz (cm³).
- Masa: m = Σ_capas ρ_j V_j, donde V_j es la parte del vóxel dentro de la capa j (g); m[kg] = m[g] × 10⁻³.
- Energía: E[J] = E[keV] × 1.602176634 × 10⁻¹⁶ (1 eV = 1.602176634 × 10⁻¹⁹ J, valor exacto del SI).
- Dosis: D = E[J]/m[kg] en Gy. Prueba: 1 MeV en 1 g → 1.602 × 10⁻¹⁰ Gy.

Todas las dosis se expresan en **Gy por fotón incidente**. Para una fluencia o un número de fotones dado, basta multiplicar.

**Ejemplo con un resultado real** (agua, 60 keV, 10⁶ fotones, `09_resultados.md`): la energía depositada media es 19.231 keV por fotón, y el bloque tiene 10 × 10 × 10 cm³ × 1.000 g/cm³ = 1000 g = 1 kg. Entonces:

$$D = \frac{19.231\ \text{keV} \times 1.602176634\times10^{-16}\ \text{J/keV}}{1\ \text{kg}} = 3.081\times10^{-15}\ \text{Gy por fotón}$$

que coincide con la dosis media que reporta el programa (3.08 × 10⁻¹⁵ Gy). Para 10¹² fotones, la dosis media del bloque sería ≈ 3.1 × 10⁻³ Gy (3.1 mGy).

## Magnitudes calculadas

| Magnitud | Definición | Archivo |
|---|---|---|
| D 3D | energía por vóxel / masa del vóxel | `resultados/<material>/<simulación>/dosis.npz` (`dosis_3d`, `error_3d`) |
| D(z) | energía en la rebanada completa [z_k, z_k+1] (toda la sección x-y) / masa de la rebanada | `perfil_z.csv` |
| D(x, y) | energía en la columna (ix, iy) que atraviesa todo el phantom / masa de la columna | `dosis.npz` (`mapa_xy`, `error_xy`) |
| Energía depositada por fotón | total | `resumen.json` |

D(z) no es la dosis en el eje central: promedia toda la sección de 10 × 10 cm. Por eso es mucho menor que la dosis dentro del haz.

## Incertidumbre

Cada magnitud tiene su propio `TallyHistorias`. Dentro de una historia se suman todos sus depósitos en cada bin y, al cerrarla, se acumulan x y x². El error estándar es s/√N (ver `03_modelo_matematico.md`). D(z) y D(x, y) no se obtienen sumando vóxeles con errores independientes, porque los vóxeles de una historia están correlacionados: tienen tallies propios.
