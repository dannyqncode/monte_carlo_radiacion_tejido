# 6. Transporte de fotones

Código: `src/transporte.py` (`transportar_foton`) y `src/simulacion.py` (fuente y bucle de historias).

## Fuente

- Haz circular de radio R = 1 cm en z = 0, dirección (0, 0, 1), monoenergético.
- Muestreo uniforme en el área del disco: ρ = R√ξ₁, φ = 2πξ₂. Con ρ = Rξ los puntos se acumularían en el centro.

## Una historia

```
capa ← capa que contiene z (según la dirección si está sobre un plano)
mientras el fotón esté activo:
    si n_interacciones ≥ máximo → terminar (limite_eventos)
    μ ← coeficientes de la capa a la energía E
    τ ← −ln(1 − ξ)
    repetir (vuelo):
        d_salida ← distancia a la pared de la caja
        d_capa   ← distancia al plano de la capa en la dirección de avance
        d ← min(d_salida, d_capa)
        si τ < μ_total d: avanzar τ/μ_total y salir del vuelo (interacción)
        avanzar d;  τ ← τ − μ_total d
        si d_salida ≤ d_capa: terminar (escapado)
        capa ← capa ± 1;  μ ← coeficientes de la nueva capa
    elegir proceso con P_i = μ_i/μ_total
    aplicar el proceso; depositar la energía transferida en r
    fotoeléctrico → terminar (absorbido)
    si E' < corte → depositar E' en r; terminar (corte_energia)
```

## Cruce de fronteras

- Al cruzar un plano entre capas, **no** se vuelve a muestrear τ: se descuenta la parte consumida. Prueba: un phantom de agua dividido en dos capas de agua da, con la misma semilla, exactamente las mismas historias que el agua homogénea (`test_interfaz_no_vuelve_a_muestrear_tau`).
- La capa se sigue con un índice (capa ± 1 según el signo de u_z) y no se recalcula a partir de la posición. Así se evita que el redondeo deje al fotón "atascado" en un plano.
- Si u_z = 0, la distancia al plano es infinita.
- Protección: si un vuelo hace más de 10 000 cruces, la historia termina con `error_numerico` y su energía queda como no contabilizada. No ha ocurrido en ninguna simulación ejecutada.

## Condiciones de terminación

| Razón | Cuándo | Destino de la energía |
|---|---|---|
| `absorbido` | efecto fotoeléctrico | depositada localmente |
| `escapado` | el fotón sale de la caja | escapada |
| `corte_energia` | E' < corte (por defecto 1 keV, el mínimo de los datos) | depositada localmente |
| `limite_eventos` | n_interacciones ≥ máximo (por defecto 1000) | no contabilizada (se informa) |
| `error_numerico` | demasiados cruces en un vuelo | no contabilizada (se informa) |

Ningún fotón se descarta en silencio: cada historia termina con una de estas razones y se cuenta.

**Detalle del corte.** El corte se comprueba solo **después** de una dispersión Compton. Si la energía inicial ya fuera menor que el corte (por ejemplo, E₀ = 2 keV con `--corte 5`), el fotón se transportaría normalmente. Con los valores por defecto (corte de 1 keV, igual al mínimo de los datos) esto no puede ocurrir, porque `Foton` no admite energías menores de 1 keV. En todas las simulaciones de `09_resultados.md` ningún fotón terminó por corte, por límite de eventos ni por error numérico.

## Balance de energía

Para cada historia: E₀ = depositada + escapada + no_contabilizada. En la suma de todas las historias el error relativo es ≤ 10⁻¹⁵, es decir, redondeo de punto flotante (`balance_energia.csv`).
