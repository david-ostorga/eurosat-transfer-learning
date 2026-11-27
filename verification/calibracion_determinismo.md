# Diagnóstico de determinismo de la calibración

Generado por `scripts/check_calibration_determinism.py` el 2026-11-27T04:37:14+00:00.

Celda: dropout_p = 0.5, weight_decay = 0.001, semilla 1234, 40 épocas, la misma receta de `src/eurosat_tl/calibration.py`. La corrida oficial se compara con 2 repeticiones hechas en el mismo proceso, una después de otra. Las métricas se comparan con igualdad exacta de floats.

## Entorno

| Campo | Valor |
|---|---|
| Commit de la corrida oficial | `06e394b` |
| Commit de las repeticiones (HEAD) | `2445a07` |
| Diferencias de código (`src configs scripts/calibrate_mnist.py`) entre ambos | ninguna |
| `git status --porcelain` al correr | `?? scripts/check_calibration_determinism.py` |
| Dispositivo | cuda, NVIDIA GeForce RTX 5070 |
| torch / CUDA / cuDNN | 2.11.0+cu128 / 12.8 / 91900 |
| Mismos índices de small_data y validación que la oficial | sí (SHA-256) |

Banderas de cuDNN y precisión (las de la corrida oficial eran las mismas: sí):

| Bandera | Valor |
|---|---|
| `cudnn_allow_tf32` | `True` |
| `cuda_matmul_allow_tf32` | `False` |
| `float32_matmul_precision` | `highest` |
| `cudnn_benchmark` | `False` |
| `cudnn_deterministic` | `False` |
| `deterministic_algorithms` | `False` |
| `cuda_matmul_fp32_precision` | `none` |
| `cudnn_conv_fp32_precision` | `tf32` |

## val_acc final

| Corrida | Origen | val_acc final (%) | Aciertos de 6,000 | val_loss final |
|---|---|---|---|---|
| oficial | results/calibration/calib_mnist_p0.5_wd0.001_cuda.json | 96.333 | 5780 | 0.137396 |
| repetición 1 | este script | 96.583 | 5795 | 0.134564 |
| repetición 2 | este script | 96.733 | 5804 | 0.125715 |

## Primera época en que difieren

| Par | Primera época con alguna diferencia | train_loss | train_acc | val_loss | val_acc | |Δ train_loss| en esa época |
|---|---|---|---|---|---|---|
| oficial vs repetición 1 | 1 | 1 | 3 | 1 | 2 | 1.907e-09 |
| oficial vs repetición 2 | 1 | 1 | 3 | 1 | 2 | 2.861e-08 |
| repetición 1 vs repetición 2 | 1 | 1 | 3 | 1 | 2 | 3.052e-08 |

Cada columna de métrica indica la primera época en que esa métrica difiere; — = idéntica en las 40.

## val_acc por época (%)

| Época | oficial | repetición 1 | repetición 2 |
|---|---|---|---|
| 1 | 74.200 | 74.200 | 74.200 |
| 2 | 85.917 | 85.933 | 85.900 |
| 3 | 89.467 | 89.517 | 89.517 |
| 5 | 92.933 | 92.683 | 92.983 |
| 10 | 95.083 | 94.817 | 94.950 |
| 15 | 95.717 | 96.267 | 95.833 |
| 20 | 95.967 | 95.833 | 96.167 |
| 25 | 96.467 | 96.367 | 96.533 |
| 30 | 96.500 | 96.367 | 96.467 |
| 35 | 96.467 | 96.700 | 96.783 |
| 40 | 96.333 | 96.583 | 96.733 |

## Resultado

Las corridas no son idénticas: la primera diferencia aparece en la época 1. El val_acc final va de 96.333% a 96.733% (rango de 0.400 puntos).
