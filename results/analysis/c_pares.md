# Inciso c): pares de clases que se confunden

Tasa del par = (a→b + b→a) / (n_a + n_b), en % de las 3,000 imágenes de test del par; media ± DE de 3 semillas. Rango = posición del par entre los 45 pares posibles de ese brazo (1 = el más confundido).

## Pares predichos

| Par | Desde cero (SimpleCNN3) | ResNet-18 aleatoria | Congelado + lineal | Fine-tuning parcial | Fine-tuning completo | Δ desde cero − completo | ¿Se interpreta? |
|---|---|---|---|---|---|---|---|
| AnnualCrop–PermanentCrop | 6.79 ± 0.11 (rango 7) | 3.94 ± 0.21 (rango 8) | 2.77 ± 0.03 (rango 3) | 2.59 ± 0.33 (rango 3) | 2.36 ± 0.20 (rango 3) | +4.43 | sí |
| HerbaceousVegetation–Pasture | 3.58 ± 0.27 (rango 13) | 1.90 ± 0.85 (rango 22) | 1.46 ± 0.04 (rango 10) | 1.66 ± 0.20 (rango 4) | 2.27 ± 0.41 (rango 4) | +1.31 | sí |
| Highway–River | 14.37 ± 1.47 (rango 1) | 11.92 ± 0.94 (rango 1) | 6.72 ± 0.15 (rango 1) | 5.72 ± 0.47 (rango 1) | 2.68 ± 0.39 (rango 2) | +11.69 | sí |
| Residential–Industrial | 7.51 ± 0.91 (rango 6) | 4.52 ± 1.46 (rango 6) | 2.37 ± 0.17 (rango 4) | 1.58 ± 0.07 (rango 5) | 1.20 ± 0.26 (rango 7) | +6.31 | sí |

## Los 5 pares más confundidos de cada brazo

| Brazo | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Desde cero (SimpleCNN3) | Highway–River (14.37) | HerbaceousVegetation–PermanentCrop (13.52) | Highway–PermanentCrop (9.96) | Forest–SeaLake (8.97) | Highway–Residential (8.17) |
| ResNet-18 aleatoria | Highway–River (11.92) | HerbaceousVegetation–PermanentCrop (11.64) | Forest–SeaLake (8.26) | Highway–PermanentCrop (7.72) | Pasture–River (4.90) |
| Congelado + lineal | Highway–River (6.72) | HerbaceousVegetation–PermanentCrop (3.64) | AnnualCrop–PermanentCrop (2.77) | Industrial–Residential (2.37) | Pasture–River (1.86) |
| Fine-tuning parcial | Highway–River (5.72) | HerbaceousVegetation–PermanentCrop (3.93) | AnnualCrop–PermanentCrop (2.59) | HerbaceousVegetation–Pasture (1.66) | Industrial–Residential (1.58) |
| Fine-tuning completo | HerbaceousVegetation–PermanentCrop (4.19) | Highway–River (2.68) | AnnualCrop–PermanentCrop (2.36) | HerbaceousVegetation–Pasture (2.27) | Highway–Industrial (1.57) |
