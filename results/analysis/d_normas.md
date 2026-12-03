# Inciso d): cambio de la primera capa (conv1) entre la ResNet-18 preentrenada y el fine-tuning completo

W = conv1.weight (64 x 3 x 7 x 7). Fine-tuning completo con LR 0.0003 (backbone), semilla 0.

| Métrica | Semilla 0 |
|---|---|
| **Principal**: ‖W_ft − W_pre‖ / ‖W_pre‖ | **1.92%** |
| Secundaria: (‖W_ft‖ − ‖W_pre‖) / ‖W_pre‖ | +0.03% |
| Principal por filtro: mediana | 1.35% |
| Principal por filtro: máximo | 13.03% |
| ‖W_pre‖ / ‖W_ft‖ | 12.5794 / 12.5827 |

Predicción de la especificación: cambio relativo menor a 10%; se cambia de opinión si supera 30%.

Verificación: el conv1 del congelado y del parcial (semilla 0) es idéntico bit a bit al preentrenado: sí.

## Complementario (fuera de la especificación, que pide semilla 0)

| Semilla | Principal | Secundaria |
|---|---|---|
| 1 | 1.53% | +0.02% |
| 2 | 2.22% | +0.03% |
