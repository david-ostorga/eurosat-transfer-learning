# Clasificación de los aumentos antes de entrenar

Generado con `scripts/aug_grid.py` (semilla 0). Dos imágenes de train por clase, elegidas con
`np.random.default_rng(0)` sin reemplazo:

| Clase | Imagen A (índice del dataset) | Imagen B (índice del dataset) |
|---|---|---|
| AnnualCrop | 1779 | 2344 |
| Forest | 3765 | 3943 |
| HerbaceousVegetation | 6066 | 6276 |
| Highway | 10571 | 10993 |
| Industrial | 12698 | 13000 |
| Pasture | 15180 | 15383 |
| PermanentCrop | 17409 | 18303 |
| Residential | 20407 | 20929 |
| River | 22514 | 23632 |
| SeaLake | 24160 | 26105 |

Fecha de la anotación: 26 de noviembre de 2026

## 1. Aumentos sorteados (`results/figures/aug_grid.png`)

Cada imagen con su original y una realización de cada aumento (por muestra). El título de cada
celda indica el parámetro sorteado.

| Aumento | ¿Preserva o rompe la etiqueta? | Observaciones (clases afectadas) |
|---|---|---|
| flips + rot. 90° | Preserva | En las 18 celdas donde sí se aplicó una simetría, todas se siguen reconociendo como su clase: los campos siguen siendo campos, el río sigue siendo río y las zonas urbanas siguen siendo urbanas. Highway A y B salieron en identidad, así que esas las juzgo en la sección 2. |
| intercambio R/B (p=0.5) | Rompe en clases que se distinguen por color | Revisé solo las 13 celdas con "R/B: sí". La estructura no cambia, pero el color sí: Forest A se ve café, como suelo; el agua de River B y el estanque de Pasture B se vuelven naranja o rojizos; los techos rojos de Residential A se ven azules y el suelo naranja de PermanentCrop A se ve azul. La vegetación verde queda amarillenta u oliva. SeaLake no salió intercambiado en ninguna de sus dos imágenes, así que no lo pude juzgar aquí. |
| tono (hue=0.5) | Rompe cuando el desplazamiento es grande | Con desplazamientos chicos casi no cambia (AnnualCrop B con +7°, Pasture B con -19°). Con desplazamientos grandes el color deja de corresponder a la clase: Highway A con -180° se ve rojo, Forest B con +87° morado, River B con +152° y SeaLake B con +148° rojizos, PermanentCrop A con -174° azul claro. En imágenes casi grises casi no se nota, como HerbaceousVegetation A con -93°, así que el efecto depende de qué tan saturado es el color original. |
| recorte 5-15% | Rompe en clases que se definen por estructura | Highway A, Industrial A y B, Residential A y B y River A quedan como manchas borrosas, sin la carretera, los edificios o la forma del río. En Forest, SeaLake y HerbaceousVegetation A el recorte se ve casi igual a la original porque son texturas uniformes. Además, un recorte puede parecer de otra clase: River B queda solo azul, como SeaLake, y AnnualCrop A queda como un campo verde liso, parecido a Pasture. |

## 2. Simetrías del cuadrado (`results/figures/aug_grid_d4.png`)

Las 8 simetrías de forma determinista (sin depender del sorteo). El aumento de flips + rotación
produce cada una con probabilidad 1/8.

| Simetría | ¿Preserva la etiqueta? | Observaciones (clases donde la orientación parece importar) |
|---|---|---|
| rot. 90° antihorario | Sí | Cambia la dirección de carreteras, ríos y surcos (Highway, River, AnnualCrop), pero siguen siendo reconocibles. Las sombras de los edificios de Industrial A cambian de dirección. |
| rot. 180° | Sí | Igual que la anterior. Es la que más invierte la dirección de las sombras (Industrial A, el objeto blanco de Pasture A), pero visualmente la clase no cambia. |
| rot. 270° antihorario | Sí | Igual que rot. 90°: cambia la dirección, no la clase. |
| flip H (espejo izq.-der.) | Sí | Las formas quedan en espejo (por ejemplo, el entronque de Highway B), pero siguen siendo plausibles para su clase. |
| flip V (espejo arriba-abajo) | Sí | Igual que flip H. Las sombras quedan del lado contrario. |
| transpuesta (diagonal principal) | Sí | Ninguna clase cambia visualmente. |
| antitranspuesta (diagonal secundaria) | Sí | Ninguna clase cambia visualmente. |

Conclusión sobre flips + rotaciones: A simple vista, las 8 simetrías preservan la etiqueta en las 20 imágenes; carreteras, ríos, cultivos y zonas urbanas se reconocen en cualquier orientación. La única pista de orientación que encontré es la dirección de las sombras (Industrial A, Pasture A), que es lo que la profesora señaló. Mi hipótesis es que flips y rotaciones preservan la etiqueta, pero no lo doy por hecho: el inciso b) lo va a poner a prueba con el modelo, y si bajan el accuracy, sería evidencia de que la orientación sí importa.
