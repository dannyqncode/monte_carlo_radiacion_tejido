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

Verificadas en línea en esta sesión (2026-11-04):
- Berger, M. J. et al. *XCOM: Photon Cross Sections Database*, NIST Standard Reference Database 8. https://doi.org/10.18434/T48G6X
- Hubbell, J. H. y Seltzer, S. M. (1995). *Tables of X-Ray Mass Attenuation Coefficients and Mass Energy-Absorption Coefficients*, NISTIR 5632. https://physics.nist.gov/PhysRefData/XrayMassCoef/
- NIST ESTAR, *Stopping Power and Range Tables for Electrons*. https://physics.nist.gov/PhysRefData/Star/Text/ESTAR.html

Bibliografía estándar (no se abrió en línea en esta sesión; conviene comprobar los datos antes de citarla en el informe):
- Klein, O. y Nishina, Y. (1929). Über die Streuung von Strahlung durch freie Elektronen nach der neuen relativistischen Quantendynamik von Dirac. *Zeitschrift für Physik*, 52, 853–868.
- Attix, F. H. (1986). *Introduction to Radiological Physics and Radiation Dosimetry*. Wiley.
- Hubbell, J. H. et al. (1975). Atomic form factors, incoherent scattering functions, and photon scattering cross sections. *J. Phys. Chem. Ref. Data*, 4, 471.
- ICRU Report 44 (1989). *Tissue Substitutes in Radiation Dosimetry and Measurement*.
- Rogers, D. W. O. (2006). Fifty years of Monte Carlo simulations for medical physics. *Phys. Med. Biol.*, 51, R287–R301 (ya en `informe/Bibliography.bib`).
