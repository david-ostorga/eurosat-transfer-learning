# Inciso c): accuracy de test por tercil de brillo (%, media ± DE de 3 semillas)

Δ = tercil extremo − tercil medio (negativo = más errores en el extremo), con la regla de 5.a.

| Brazo | Oscuro | Medio | Brillante | Peor tercil | Δ oscuro − medio | ¿Se interpreta? | Δ brillante − medio | ¿Se interpreta? |
|---|---|---|---|---|---|---|---|---|
| Desde cero (SimpleCNN3) | 73.31 ± 0.59 | 80.02 ± 0.58 | 63.48 ± 0.72 | brillante | -6.71 | sí | -16.54 | sí |
| ResNet-18 aleatoria | 79.66 ± 1.43 | 83.10 ± 3.33 | 73.70 ± 1.97 | brillante | -3.44 | sí | -9.40 | sí |
| Congelado + lineal | 91.57 ± 0.38 | 93.64 ± 0.10 | 91.61 ± 0.14 | oscuro | -2.06 | sí | -2.03 | sí |
| Fine-tuning parcial | 93.30 ± 0.35 | 94.68 ± 0.34 | 92.20 ± 0.29 | brillante | -1.38 | sí | -2.47 | sí |
| Fine-tuning completo | 94.24 ± 0.53 | 96.11 ± 0.61 | 93.64 ± 1.25 | brillante | -1.87 | sí | -2.46 | sí |

Criterio para cambiar de opinión ("ni el tercil más oscuro ni el más brillante son los de peor accuracy en ningún brazo"): el peor tercil es un extremo en 5 de 5 brazos → no se cumple el criterio de cambio.
