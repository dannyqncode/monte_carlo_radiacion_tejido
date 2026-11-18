# 5. Modelo de interacciones

Código: `src/interacciones.py`. Probabilidades totales de cada proceso: NIST XCOM (`datos/*_xcom.csv`).

| Proceso | Estado | Qué se hace | Aproximación |
|---|---|---|---|
| Fotoeléctrico | Implementado con aproximación | El fotón se absorbe; toda su energía E se registra como transferida y se deposita en el punto | No se transportan el fotoelectrón ni la fluorescencia; la energía de ligadura también se deposita localmente |
| Compton | Implementado con aproximación | Ángulo por Klein-Nishina (rechazo), E' por la cinemática de Compton, T = E − E' se deposita en el punto | Electrón libre en reposo para el ángulo (sin función de dispersión incoherente S(x, Z) ni ensanchamiento Doppler); el electrón no se transporta |
| Rayleigh | Parcial | Probabilidad de XCOM. Ángulo: `thomson` (1 + cos²θ) o `omitir` | Sin factores de forma atómicos; ninguna de las dos opciones es la distribución real |
| Producción de pares | No aplica | — | Umbral de 1.022 MeV, fuera de 1–300 keV |
| Transporte de electrones | No implementado | — | Deposición local |

## Fotoeléctrico

- Energía transferida a electrones: E (fotoelectrón con E − B, más la relajación del átomo con B).
- Energía depositada: E, en el punto de la interacción (**aproximación de deposición local**).
- En el hueso, la fluorescencia K del calcio (~3.7 keV) se trataría como depositada localmente. Su recorrido medio en hueso es corto (μ grande a esa energía), pero el efecto no se ha cuantificado.

## Compton

- Muestreo de cos θ por rechazo con la cota f ≤ 2 (ver `03_modelo_matematico.md`).
- E' = E/(1 + (E/m_ec²)(1 − cos θ)) con m_ec² = 510.99895 keV.
- Energía transferida T = E − E', depositada localmente.
- Inconsistencia conocida: la probabilidad total (XCOM incoherente) incluye la ligadura electrónica, que reduce la dispersión a ángulos pequeños, pero el ángulo se muestrea con Klein-Nishina libre. El efecto se ve en la validación con μ_en de NIST: el modelo transfiere hasta un 1.25 % menos de energía que la referencia a 60–80 keV en agua (`08_validacion_cientifica.md`). Atribuir esa diferencia a la ligadura es plausible, pero no se ha separado con un cálculo aparte.

## Rayleigh: limitación documentada

XCOM da μ_coherente, pero la distribución angular necesita el factor de forma atómico F(x, Z), por ejemplo de Hubbell et al. (1975) o de la biblioteca EPDL. Esos datos no están en el proyecto. Por eso:

- `thomson`: se usa (1 + cos²θ), la distribución sin factor de forma. **Sobreestima** los ángulos grandes, porque la dispersión real está más concentrada hacia delante. Es la opción por defecto, para que la atenuación total coincida con XCOM.
- `omitir`: el proceso se excluye de μ_total, y el fotón sigue como si se dispersara a θ = 0. **Subestima** los ángulos.
- Cabe esperar que la distribución real quede entre ambas: el factor de forma concentra la dispersión hacia delante, pero no la reduce a θ = 0. Es un argumento cualitativo, **no comprobado** con datos de F(x, Z); por eso las dos opciones se presentan como un rango de sensibilidad y no como cotas demostradas.
- `factor_forma` está reservado en la interfaz (`validar_modelo_rayleigh`) y lanza `NotImplementedError`.
- No se usa una distribución isotrópica.

Sensibilidad medida (agua, 10 cm, N = 20 000, `sensibilidad_rayleigh.csv`):

| E | Modelo | Energía depositada por fotón | Fracción retrodispersada |
|---|---|---|---|
| 20 keV | thomson | 18.76 ± 0.03 keV | 6.2 % |
| 20 keV | omitir | 19.16 ± 0.03 keV | 4.2 % |
| 60 keV | thomson | 19.02 ± 0.16 keV | 21.6 % |
| 60 keV | omitir | 18.88 ± 0.16 keV | 20.2 % |

A 20 keV la elección cambia la energía depositada en un ~2 % (bien por encima de la incertidumbre estadística). A 60 keV la diferencia no se resuelve con esta estadística.
