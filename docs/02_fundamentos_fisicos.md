# 2. Fundamentos físicos

## Atenuación de fotones

Un fotón atraviesa la materia sin perder energía de forma continua: interactúa en puntos discretos. La probabilidad de interactuar por unidad de longitud es el coeficiente lineal de atenuación μ (cm⁻¹). Las tablas dan el coeficiente másico μ/ρ (cm²/g), que no depende del estado físico del material:

$$\mu = \left(\frac{\mu}{\rho}\right)\rho$$

Para un haz estrecho, la fracción de fotones que **no ha interactuado** después de recorrer x es

$$\frac{I(x)}{I_0} = e^{-\mu x}$$

Esta ley (Beer-Lambert) vale solo para los primarios sin colisión. Los fotones dispersados también pueden atravesar el medio, así que la transmisión total es mayor que e^{−μx} (en este proyecto se ve en `docs/08_validacion_cientifica.md`).

El coeficiente total es la suma de los procesos:

$$\mu_{\text{total}} = \mu_{\text{Rayleigh}} + \mu_{\text{Compton}} + \mu_{\text{fotoeléctrico}}$$

La producción de pares solo es posible por encima de 1.022 MeV, así que no interviene en 1–300 keV.

## Efecto fotoeléctrico

El fotón es absorbido por un átomo y desaparece. Se emite un electrón de una capa interna con energía cinética E − B (B, energía de ligadura). El átomo se relaja emitiendo electrones Auger o rayos X de fluorescencia que, en conjunto, se llevan la energía B. Domina a baja energía y en materiales con Z alto: en agua, por debajo de ~25 keV. En el hueso, el calcio (borde K en 4.038 keV) y el fósforo lo hacen mucho más probable que en los tejidos blandos.

## Dispersión Compton (incoherente)

El fotón choca con un electrón, le cede parte de su energía y cambia de dirección. Para un electrón libre en reposo, la conservación de energía y momento da

$$E' = \frac{E}{1 + \dfrac{E}{m_ec^2}(1-\cos\theta)}, \qquad T = E - E'$$

donde m_ec² = 510.99895 keV (CODATA 2018) y T es la energía cinética del electrón. La distribución angular está dada por la sección eficaz de Klein-Nishina:

$$\frac{d\sigma}{d\Omega} = \frac{r_e^2}{2}\left(\frac{E'}{E}\right)^2\left(\frac{E'}{E} + \frac{E}{E'} - \sin^2\theta\right)$$

En agua, Compton domina entre ~30 keV y varios MeV.

## Dispersión Rayleigh (coherente)

El fotón se dispersa en el átomo en conjunto, sin cambiar de energía. Su distribución angular es la de Thomson, (1 + cos²θ), multiplicada por el cuadrado del factor de forma atómico F(x, Z)². El factor de forma concentra la dispersión hacia delante, más cuanto mayor es la energía. XCOM da la probabilidad total de Rayleigh, pero **no** la distribución angular.

## Dosimetría

La dosis absorbida es la energía depositada por unidad de masa:

$$D = \frac{E_{\text{dep}}}{m} \quad [\text{Gy} = \text{J/kg}]$$

Los fotones no depositan energía directamente: se la transfieren a electrones, y son los electrones los que la depositan a lo largo de su recorrido. Si los electrones se detienen muy cerca de donde se crean (su alcance es pequeño frente al tamaño del vóxel), la energía transferida es una buena aproximación de la depositada. En agua, integrando el poder de frenado de ESTAR, el alcance estimado es de ~0.14 mm para 100 keV y ~0.85 mm para 300 keV. El coeficiente que describe la energía transferida y finalmente absorbida es μ_en (absorción de energía).

## Método Monte Carlo

Cada historia sigue un fotón desde la fuente hasta que se absorbe o escapa:

1. Se muestrea la distancia a la siguiente interacción con la distribución exponencial.
2. Se elige el proceso con probabilidades μ_i/μ.
3. Se muestrean la energía y la dirección nuevas.
4. Se registra la energía cedida.

El promedio sobre N historias estima la magnitud buscada, y su error estándar disminuye como 1/√N.

## Referencias

Todas se verificaron en línea el 2026-11-18: los artículos y libros en Crossref (registro oficial de DOI), y las bases de datos en las páginas del NIST.

**Datos usados por el programa**
- Berger, M. J., Hubbell, J. H., Seltzer, S. M., Chang, J., Coursey, J. S., Sukumar, R., Zucker, D. S. y Olsen, K. *XCOM: Photon Cross Sections Database*, NIST Standard Reference Database 8 (última actualización de datos: noviembre de 2010). https://doi.org/10.18434/T48G6X. El registro DataCite de este DOI figura con fecha de 1987, la del informe original NBSIR 87-3597.
- Hubbell, J. H. y Seltzer, S. M. (1995). *Tables of X-Ray Mass Attenuation Coefficients and Mass Energy-Absorption Coefficients 1 keV to 20 MeV for Elements Z = 1 to 92 and 48 Additional Substances of Dosimetric Interest*. NISTIR 5632. https://doi.org/10.6028/NIST.IR.5632. Origen de las densidades, composiciones y μ_en/ρ del agua.
- NIST ESTAR, *Stopping Power and Range Tables for Electrons*. https://physics.nist.gov/PhysRefData/Star/Text/ESTAR.html. Usado solo para estimar el alcance de los electrones.
- Tiesinga, E., Mohr, P. J., Newell, D. B. y Taylor, B. N. (2021). CODATA recommended values of the fundamental physical constants: 2018. *Reviews of Modern Physics*, 93, 025010. https://doi.org/10.1103/RevModPhys.93.025010. Origen de m_ec² = 510.99895 keV y de e = 1.602176634 × 10⁻¹⁹ C (exacto).

**Física y método**
- Klein, O. y Nishina, Y. (1929). Über die Streuung von Strahlung durch freie Elektronen nach der neuen relativistischen Quantendynamik von Dirac. *Zeitschrift für Physik*, 52, 853–868. https://doi.org/10.1007/BF01366453
- Attix, F. H. (1986). *Introduction to Radiological Physics and Radiation Dosimetry*. Wiley. https://doi.org/10.1002/9783527617135
- Hubbell, J. H., Veigele, W. J., Briggs, E. A., Brown, R. T., et al. (1975). Atomic form factors, incoherent scattering functions, and photon scattering cross sections. *Journal of Physical and Chemical Reference Data*, 4, 471–538. https://doi.org/10.1063/1.555523. Fuente posible para Rayleigh y S(x, Z); **aún no usada**. La consulta a Crossref solo mostró los cuatro primeros autores; la lista completa debe tomarse del artículo antes de citarlo en el informe.
- Rogers, D. W. O. (2006). Fifty years of Monte Carlo simulations for medical physics. *Physics in Medicine and Biology*, 51, R287–R301. https://doi.org/10.1088/0031-9155/51/13/R17 (ya en `informe/Bibliography.bib`).

**Tejidos de referencia**
- ICRU (1989). *Tissue Substitutes in Radiation Dosimetry and Measurement*. ICRU Report 44. International Commission on Radiation Units and Measurements. El título y el año se confirmaron por su reseña en *Radiation Research*, 119(3), 582 (1989); no se encontró un DOI del propio informe. Las composiciones se tomaron de la tabla 2 de NISTIR 5632, que reproduce las de ICRU 44.
