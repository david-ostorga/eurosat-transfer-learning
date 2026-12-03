# Inciso a): cinco configuraciones sin aumento (test, 15,000 imágenes)

Accuracy y F1 macro en % (media ± DE de 3 semillas). La semilla 0 es la corrida de la búsqueda con la LR elegida. s/época = mediana por corrida (entrenamiento + validación); se reporta la mediana de las tres.

| Brazo | LR (backbone / cabeza) | Parámetros totales | Entrenables | Accuracy test | F1 macro test | Accuracy por semilla | s/época | Mejor época por semilla | Tope de 30 |
|---|---|---|---|---|---|---|---|---|---|
| Desde cero (SimpleCNN3) | 0.001 | 422,218 | 422,218 | 72.17 ± 0.32 | 72.07 ± 0.21 | 72.09, 72.53, 71.91 | 1.46 | 27, 20, 17 | 1 de 3 |
| ResNet-18 aleatoria | 0.0001 | 11,181,642 | 11,181,642 | 78.77 ± 1.96 | 78.72 ± 1.76 | 79.25, 80.45, 76.61 | 2.68 | 11, 14, 5 | 0 de 3 |
| Congelado + lineal | 0.003 | 11,181,642 | 5,130 | 92.25 ± 0.14 | 92.26 ± 0.13 | 92.25, 92.11, 92.39 | 1.44 | 21, 20, 24 | 0 de 3 |
| Fine-tuning parcial | 0.0001 / 0.001 | 11,181,642 | 8,398,858 | 93.38 ± 0.29 | 93.38 ± 0.28 | 93.55, 93.54, 93.04 | 1.59 | 12, 6, 7 | 0 de 3 |
| Fine-tuning completo | 0.0003 / 0.003 | 11,181,642 | 11,181,642 | 94.64 ± 0.66 | 94.64 ± 0.66 | 93.98, 94.65, 95.29 | 2.59 | 6, 6, 16 | 0 de 3 |
