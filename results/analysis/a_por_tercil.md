# Inciso a): accuracy de test por tercil de brillo (%, media ± DE de 3 semillas)

Terciles dentro de cada clase con umbrales de train (especificación 4.c). El análisis del inciso c) va en la fase 4.

| Brazo | Oscuro | Medio | Brillante | Máx − mín |
|---|---|---|---|---|
| Desde cero (SimpleCNN3) | 73.31 ± 0.59 | 80.02 ± 0.58 | 63.48 ± 0.72 | 16.54 |
| ResNet-18 aleatoria | 79.66 ± 1.43 | 83.10 ± 3.33 | 73.70 ± 1.97 | 9.40 |
| Congelado + lineal | 91.57 ± 0.38 | 93.64 ± 0.10 | 91.61 ± 0.14 | 2.06 |
| Fine-tuning parcial | 93.30 ± 0.35 | 94.68 ± 0.34 | 92.20 ± 0.29 | 2.47 |
| Fine-tuning completo | 94.24 ± 0.53 | 96.11 ± 0.61 | 93.64 ± 1.25 | 2.46 |
