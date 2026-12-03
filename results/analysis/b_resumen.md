# Inciso b): un aumento a la vez (test, 15,000 imágenes)

Regla (especificación 5.a): una diferencia no se interpreta como ganador si |Δ| < max(1 punto, DE). Con dos condiciones se usa la mayor de sus DE. DE muestral (ddof=1) de las semillas 0, 1 y 2.

| Brazo | Aumento | Accuracy test | F1 macro test | Δ accuracy vs sin aumento | ¿Se interpreta? | Δ F1 | ¿Se interpreta? | s/época | Tope de 30 |
|---|---|---|---|---|---|---|---|---|---|
| Desde cero (SimpleCNN3) | sin aumento | 72.17 ± 0.32 | 72.07 ± 0.21 | — | — | — | — | 1.46 | 1 de 3 |
| Desde cero (SimpleCNN3) | flips + rotaciones | 74.31 ± 0.86 | 74.06 ± 0.84 | +2.13 | sí | +1.99 | sí | 1.48 | 2 de 3 |
| Desde cero (SimpleCNN3) | intercambio R/B | 69.71 ± 1.54 | 69.44 ± 1.63 | -2.46 | sí | -2.63 | sí | 1.45 | 1 de 3 |
| Desde cero (SimpleCNN3) | tono | 65.12 ± 0.32 | 64.64 ± 0.50 | -7.05 | sí | -7.43 | sí | 2.99 | 3 de 3 |
| Desde cero (SimpleCNN3) | recorte | 66.79 ± 0.52 | 66.20 ± 0.82 | -5.38 | sí | -5.87 | sí | 1.60 | 2 de 3 |
| Fine-tuning completo | sin aumento | 94.64 ± 0.66 | 94.64 ± 0.66 | — | — | — | — | 2.59 | 0 de 3 |
| Fine-tuning completo | flips + rotaciones | 94.88 ± 0.13 | 94.90 ± 0.13 | +0.24 | **no** (umbral 1.00) | +0.25 | **no** (umbral 1.00) | 2.69 | 0 de 3 |
| Fine-tuning completo | intercambio R/B | 94.06 ± 0.55 | 94.05 ± 0.55 | -0.58 | **no** (umbral 1.00) | -0.60 | **no** (umbral 1.00) | 2.65 | 1 de 3 |
| Fine-tuning completo | tono | 92.02 ± 0.20 | 91.99 ± 0.23 | -2.62 | sí | -2.65 | sí | 4.20 | 0 de 3 |
| Fine-tuning completo | recorte | 77.24 ± 4.36 | 77.34 ± 4.24 | -17.40 | sí | -17.30 | sí | 2.79 | 0 de 3 |
