# 3. Modelo matemático

## Variables y unidades

| Símbolo | Significado | Unidad |
|---|---|---|
| E, E' | energía del fotón antes y después de dispersarse | keV |
| **r** = (x, y, z) | posición | cm |
| **u** = (u_x, u_y, u_z) | dirección, \|**u**\| = 1 | — |
| ρ | densidad | g/cm³ |
| μ_i/ρ | coeficiente másico del proceso i | cm²/g |
| μ_i | coeficiente lineal, μ_i = (μ_i/ρ)ρ | cm⁻¹ |
| τ | profundidad óptica | — |
| ξ | número aleatorio uniforme en [0, 1) | — |
| θ, φ | ángulos polar y azimutal de dispersión | rad |
| D | dosis por fotón incidente | Gy |

## Coeficientes: interpolación log-log

XCOM tabula μ_i/ρ en energías E_k. Entre dos nodos se interpola linealmente en ln μ frente a ln E:

$$\ln\mu_i(E) = \ln\mu_i(E_k) + \frac{\ln E - \ln E_k}{\ln E_{k+1} - \ln E_k}\left[\ln\mu_i(E_{k+1}) - \ln\mu_i(E_k)\right]$$

Se aplica a cada proceso por separado y el total se obtiene sumando. Interpolar el total directamente da errores de ~1 % en agua cerca de 20 keV, porque la suma de potencias distintas no es una recta en log-log. En un borde de absorción la tabla repite la energía; justo en la energía del borde se usa el valor de encima. Fuera de 1–300 keV no se extrapola: se lanza un error.

## Probabilidad de interacción

$$P_i = \frac{\mu_i}{\mu_{\text{total}}}, \qquad \sum_i P_i = 1$$

El proceso se elige con un solo ξ: el primero cuya probabilidad acumulada supera ξ.

## Distancia libre y profundidad óptica

La probabilidad de recorrer s sin interactuar es e^{−μs}. Invirtiendo la distribución acumulada:

$$\tau = -\ln(1-\xi), \qquad s = \tau/\mu$$

Se usa 1 − ξ ∈ (0, 1] para no evaluar nunca ln(0). Con varias capas, τ se reparte entre ellas: al llegar a un plano tras recorrer d en un medio de coeficiente μ, la profundidad óptica restante es τ − μd y continúa en la capa siguiente. La probabilidad de llegar a z sin interactuar es entonces exp(−Σ μ_j d_j).

## Muestreo angular

**Compton (Klein-Nishina).** Con μ_c = cos θ y r = E'/E:

$$f(\mu_c) = r^2\left(r + \frac{1}{r} - (1-\mu_c^2)\right), \qquad 0 < f \le 2$$

Se usa el método de rechazo: se propone μ_c = 2ξ₁ − 1 y se acepta si 2ξ₂ ≤ f(μ_c). Las muestras aceptadas tienen densidad proporcional a f, porque f ≤ 2 para cualquier ángulo y energía (el máximo es f(1) = 2).

**Rayleigh (aproximación de Thomson).** f(μ_c) = 1 + μ_c², rechazo con la cota 2.

**Azimut.** φ = 2πξ, uniforme, porque el haz no está polarizado.

**Nueva dirección.** Con a = √(1 − u_z²):

$$u'_x = \frac{\sin\theta\,(u_x u_z\cos\varphi - u_y\sin\varphi)}{a} + u_x\cos\theta$$
$$u'_y = \frac{\sin\theta\,(u_y u_z\cos\varphi + u_x\sin\varphi)}{a} + u_y\cos\theta$$
$$u'_z = -a\sin\theta\cos\varphi + u_z\cos\theta$$

Si |u_z| ≈ 1: **u**' = (sinθ cosφ, sinθ sinφ, sgn(u_z) cosθ).

## Energía tras Compton

$$E' = \frac{E}{1 + \frac{E}{m_ec^2}(1-\cos\theta)}, \qquad T = E - E' \quad(\text{conservación exacta})$$

## Dosis

$$D_v = \frac{\bar{\varepsilon}_v\,[\text{keV}]\times 1.602176634\times10^{-16}\,[\text{J/keV}]}{\rho_v V_v\,[\text{g}]\times10^{-3}\,[\text{kg/g}]}$$

donde ε̄_v es la energía media depositada por historia en el vóxel v. Un vóxel que cruza un plano entre capas suma la masa de cada parte.

## Incertidumbre estadística

Para N historias con contribución x_i (todo lo que la historia i depositó en el bin):

$$\bar x = \frac{1}{N}\sum x_i, \qquad s^2 = \frac{\sum x_i^2 - N\bar x^2}{N-1}, \qquad \sigma_{\bar x} = \frac{s}{\sqrt N}$$

La unidad estadística es la historia completa y no cada interacción, porque los depósitos de una misma historia están correlacionados.
