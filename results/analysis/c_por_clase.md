# Inciso c): error de test por clase (%, media ± DE de 3 semillas; 1,500 imágenes por clase)

La última columna compara desde cero contra fine-tuning completo con la regla de 5.a.

| Clase | Desde cero (SimpleCNN3) | ResNet-18 aleatoria | Congelado + lineal | Fine-tuning parcial | Fine-tuning completo | Δ desde cero − completo | ¿Se interpreta? |
|---|---|---|---|---|---|---|---|
| AnnualCrop | 23.00 ± 5.83 | 23.67 ± 6.06 | 8.76 ± 1.28 | 7.07 ± 1.79 | 8.49 ± 1.22 | +14.51 | sí |
| Forest | 15.80 ± 5.49 | 20.47 ± 14.03 | 3.51 ± 0.40 | 3.36 ± 1.49 | 1.60 ± 0.96 | +14.20 | sí |
| HerbaceousVegetation | 43.11 ± 2.29 | 31.29 ± 13.26 | 6.49 ± 0.20 | 5.82 ± 1.05 | 6.11 ± 2.48 | +37.00 | sí |
| Highway | 52.07 ± 3.93 | 42.04 ± 6.78 | 13.16 ± 2.39 | 12.98 ± 1.20 | 6.84 ± 1.98 | +45.22 | sí |
| Industrial | 13.27 ± 1.63 | 10.02 ± 7.37 | 6.49 ± 2.13 | 3.38 ± 0.67 | 4.71 ± 4.58 | +8.56 | sí |
| Pasture | 24.24 ± 0.42 | 20.93 ± 8.68 | 8.22 ± 0.69 | 6.67 ± 0.81 | 7.13 ± 2.76 | +17.11 | sí |
| PermanentCrop | 33.89 ± 4.34 | 23.84 ± 6.79 | 11.76 ± 0.93 | 11.20 ± 1.25 | 8.20 ± 2.75 | +25.69 | sí |
| Residential | 16.47 ± 4.97 | 9.36 ± 4.50 | 3.18 ± 0.37 | 3.00 ± 0.24 | 2.04 ± 1.52 | +14.42 | sí |
| River | 34.93 ± 3.94 | 22.98 ± 7.65 | 12.31 ± 3.01 | 9.38 ± 0.25 | 7.31 ± 2.84 | +27.62 | sí |
| SeaLake | 21.49 ± 2.64 | 7.71 ± 5.45 | 3.62 ± 0.25 | 3.40 ± 0.20 | 1.16 ± 0.54 | +20.33 | sí |
