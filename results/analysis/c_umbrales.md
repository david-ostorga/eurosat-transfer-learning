# Inciso c): umbrales de brillo por clase (train) y conteos de test por tercil

L = 0.299R + 0.587G + 0.114B sobre la imagen original de 64x64 del caché uint8, escala 0-255. Umbrales = cuantiles 1/3 y 2/3 de las 200 imágenes de train de cada clase. Tercil: oscuro si L <= q1, medio si q1 < L <= q2, brillante si L > q2.

| Clase | q1 | q2 | n oscuro | n medio | n brillante | L media oscuro | L media medio | L media brillante |
|---|---|---|---|---|---|---|---|---|
| AnnualCrop | 109.7 | 140.1 | 544 | 557 | 399 | 93.2 | 124.1 | 158.6 |
| Forest | 55.7 | 59.7 | 599 | 368 | 533 | 51.9 | 57.7 | 65.6 |
| HerbaceousVegetation | 83.5 | 100.2 | 455 | 452 | 593 | 73.9 | 91.0 | 125.0 |
| Highway | 81.4 | 98.9 | 518 | 500 | 482 | 72.1 | 89.3 | 124.2 |
| Industrial | 115.3 | 132.4 | 571 | 491 | 438 | 105.9 | 123.3 | 154.4 |
| Pasture | 75.3 | 83.4 | 599 | 414 | 487 | 71.3 | 78.7 | 95.4 |
| PermanentCrop | 102.9 | 120.7 | 502 | 368 | 630 | 89.0 | 111.9 | 144.0 |
| Residential | 89.0 | 105.2 | 455 | 517 | 528 | 83.4 | 95.8 | 128.2 |
| River | 73.9 | 87.6 | 429 | 610 | 461 | 66.4 | 80.4 | 99.1 |
| SeaLake | 49.8 | 72.0 | 459 | 559 | 482 | 42.9 | 59.2 | 98.5 |
