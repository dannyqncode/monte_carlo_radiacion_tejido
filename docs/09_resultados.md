# 9. Resultados de simulaciones ejecutadas

Todos los valores de esta página salen de ejecuciones reales del 2026-11-04. Las dosis están en **Gy por fotón incidente** y usan la **aproximación de deposición local** (sin transporte de electrones). No son dosis clínicas.

## 9.1 Agua homogénea, 60 keV

```
python main.py --energia 60 --fotones 10000 --semilla 12345
```

Condiciones: caja de 10 × 10 × 10 cm de agua, haz circular de R = 1 cm, vóxeles de 20 × 20 × 50 (0.5 × 0.5 × 0.2 cm), Rayleigh `thomson`, corte de 1 keV. Tiempo: 0.9 s.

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

Observación: entre la primera rebanada y la de 0.8–1.0 cm, D(z) pasa de 4.6 a 5.4 × 10⁻¹⁵ Gy, pero la diferencia es de solo ~1.5 veces la incertidumbre combinada, así que con 10 000 fotones no es significativa. Haría falta más estadística para afirmar que existe un aumento cerca de la superficie.

Resultados: `resultados/agua/60keV_N10000/`. Figuras: `figuras/agua/60keV_N10000/` (phantom, trayectorias, dosis_profundidad, dosis_xy, dosis_cortes_3d).

## 9.2 Phantom de capas, 60 keV

```
python main.py --energia 60 --fotones 10000 --semilla 12345 --capas "adiposo:1,musculo:3,hueso_cortical:1,musculo:5"
```

Los resultados y las figuras se generan al ejecutar este comando (carpeta `multicapa/adiposo1_musculo3_hueso_cortical1_musculo5_60keV_N10000`).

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

## 9.3 Validaciones

Ver `08_validacion_cientifica.md`.
