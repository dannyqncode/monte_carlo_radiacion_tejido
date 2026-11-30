# Documentación del motor Monte Carlo de fotones

Documentación técnica y científica del Proyecto 16, "Monte Carlo de radiación en tejido". El informe académico está aparte, en `informe/`.

| # | Documento | Contenido |
|---|---|---|
| 01 | [Objetivo y alcance](01_objetivo_y_alcance.md) | Problema, objetivos, estado de cumplimiento, qué se simula y qué no |
| 02 | [Fundamentos físicos](02_fundamentos_fisicos.md) | Atenuación, fotoeléctrico, Compton, Rayleigh, dosimetría, Monte Carlo y **referencias verificadas** |
| 03 | [Modelo matemático](03_modelo_matematico.md) | Ecuaciones con variables y unidades: interpolación, probabilidades, distancia libre, Klein-Nishina, rotación, dosis, incertidumbre |
| 04 | [Arquitectura del código](04_arquitectura_del_codigo.md) | Carpetas, módulos, flujo de ejecución, modos de uso, pruebas y rendimiento |
| 05 | [Modelo de interacciones](05_modelo_de_interacciones.md) | Cómo se implementa cada interacción y qué es aproximación |
| 06 | [Transporte de fotones](06_transporte_de_fotones.md) | Fuente, algoritmo de una historia, cruce de capas, terminación, balance |
| 07 | [Cálculo de dosis](07_calculo_de_dosis.md) | Deposición local, contabilidad de la energía, unidades, magnitudes e incertidumbre |
| 08 | [Validación científica](08_validacion_cientifica.md) | **Resultados reales de las validaciones** y lo que no demuestran |
| 09 | [Resultados](09_resultados.md) | Los cuatro tejidos con 10⁶ fotones, convergencia, agua, phantom de capas, dependencia con la energía, muslo, cráneo y otras configuraciones |
| 10 | [Limitaciones y trabajo futuro](10_limitaciones_y_trabajo_futuro.md) | Física pendiente, lo que falta validar, detalles conocidos del código, próximos pasos |

**Lectura rápida:** 01 → 08 → 09 → 10.

Todos los números de estos documentos provienen de ejecuciones reales del programa (`resultados/`, `figuras/`) o de datos del NIST citados en el documento 02. Las aproximaciones se identifican explícitamente: en particular, **los electrones no se transportan** y las dosis son energía transferida y depositada localmente.

Última revisión: 2026-11-30.
