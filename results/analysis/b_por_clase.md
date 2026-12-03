# Inciso b): Δ accuracy de test por clase contra el baseline sin aumento (puntos, media de 3 semillas)

Un asterisco marca las diferencias que se interpretan: |Δ| >= max(1, DE por clase de las dos condiciones).

## Desde cero (SimpleCNN3)

| Clase | Baseline | flips + rotaciones | intercambio R/B | tono | recorte |
|---|---|---|---|---|---|
| AnnualCrop | 77.00 | +2.11 | -0.62 | +1.36 | -2.18 |
| Forest | 84.20 | -4.36 | -3.89 | +1.02 | -5.42 |
| HerbaceousVegetation | 56.89 | +7.89* | -1.31 | -14.07* | -2.36 |
| Highway | 47.93 | +0.27 | -8.20* | -6.69* | -20.82* |
| Industrial | 86.73 | +6.38* | -6.24* | -6.29* | +1.62 |
| Pasture | 75.76 | +9.49* | +4.58* | -14.00* | +5.02* |
| PermanentCrop | 66.11 | -8.91* | -6.22 | -8.04* | -12.49* |
| Residential | 83.53 | -1.18 | +0.11 | +3.00 | -4.18 |
| River | 65.07 | +6.51* | -1.84 | -17.64* | -7.02* |
| SeaLake | 78.51 | +3.13 | -0.98 | -9.18* | -6.02* |

## Fine-tuning completo

| Clase | Baseline | flips + rotaciones | intercambio R/B | tono | recorte |
|---|---|---|---|---|---|
| AnnualCrop | 91.51 | -0.04 | +2.82* | -1.00 | -19.42* |
| Forest | 98.40 | -0.91 | -1.02* | +0.80 | -17.27* |
| HerbaceousVegetation | 93.89 | -0.60 | -0.69 | -3.98 | -23.38* |
| Highway | 93.16 | -0.64 | -5.71* | -8.62* | -24.36* |
| Industrial | 95.29 | +1.56 | +1.64 | -3.78 | -4.36 |
| Pasture | 92.87 | -0.80 | +0.84 | -1.67 | -6.31 |
| PermanentCrop | 91.80 | +2.40 | -4.00* | -5.22* | -11.00* |
| Residential | 97.96 | -1.73 | +0.71 | -0.29 | -28.58* |
| River | 92.69 | +3.24* | -0.18 | -1.42 | -21.24* |
| SeaLake | 98.84 | -0.04 | -0.24 | -1.02* | -18.09* |
