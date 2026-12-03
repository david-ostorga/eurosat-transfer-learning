# Inciso a): comparaciones entre brazos (test)

Regla (especificación 5.a): una diferencia no se interpreta como ganador si |Δ| < max(1 punto, DE). Con dos condiciones se usa la mayor de sus DE. DE muestral (ddof=1) de las semillas 0, 1 y 2.

| A | B | Δ accuracy (A − B) | ¿Se interpreta? | Δ F1 macro | ¿Se interpreta? |
|---|---|---|---|---|---|
| Fine-tuning completo | Fine-tuning parcial | +1.26 | sí | +1.26 | sí |
| Fine-tuning completo | Congelado + lineal | +2.39 | sí | +2.38 | sí |
| Fine-tuning completo | ResNet-18 aleatoria | +15.87 | sí | +15.93 | sí |
| Fine-tuning completo | Desde cero (SimpleCNN3) | +22.47 | sí | +22.57 | sí |
| Fine-tuning parcial | Congelado + lineal | +1.12 | sí | +1.12 | sí |
| Fine-tuning parcial | ResNet-18 aleatoria | +14.61 | sí | +14.66 | sí |
| Fine-tuning parcial | Desde cero (SimpleCNN3) | +21.20 | sí | +21.31 | sí |
| Congelado + lineal | ResNet-18 aleatoria | +13.48 | sí | +13.55 | sí |
| Congelado + lineal | Desde cero (SimpleCNN3) | +20.08 | sí | +20.20 | sí |
| ResNet-18 aleatoria | Desde cero (SimpleCNN3) | +6.60 | sí | +6.65 | sí |
