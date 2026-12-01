
✻ Conversation compacted (ctrl+o for history)


● Las dos figuras ya están, y la plantilla tiene una sección para la figura D4.
  No hice commit.

  - results/figures/aug_grid.png: el título de cada celda muestra el parámetro
    que salió en el sorteo:
    - Flips y rotación: la simetría que resulta y los sorteos que la producen,
      por ejemplo "D4: rot. 90° antih. (H sí, V sí, rot 270°)".
    - Intercambio R/B: "sí" o "no".
    - Tono: el desplazamiento y su equivalente en grados del círculo de color;
      ±0.5 corresponde a ±180°.
    - Recorte: el porcentaje del área, el tamaño en píxeles y la posición de la
      caja.

    Los sorteos son los mismos que en la versión anterior; por ejemplo, Highway
    A y B siguen en "identidad". Coinciden con lo que yo había reconstruido por
    separado.
  - results/figures/aug_grid_d4.png: es nueva. Muestra 20 filas (A y B de cada
    clase) por 8 columnas: las 8 simetrías del cuadrado, sin sorteo y cada una
    con su nombre. Cada simetría se aplica a 64×64 y después se redimensiona a
    224, igual que en el entrenamiento.
  - Corrección de forma: en ambas figuras el título general se encimaba con la
    primera fila. Lo arreglé reservando espacio arriba.

  Un cambio en el código de entrenamiento

  Para obtener los parámetros sorteados sin reimplementar el sorteo aparte,
  augment.py ahora tiene un solo camino, apply_with_params. El entrenamiento usa
  ese mismo camino y descarta los parámetros. Los flips + rotación dejaron de
  ser un Compose de v2 y ahora son un módulo explícito, RandomFlipRot90.

  Tres pruebas nuevas verifican que esto no cambia nada:
  - RandomFlipRot90 consume el RNG exactamente igual que RandomHorizontalFlip +
    RandomVerticalFlip + randint(4) de v2, y da la misma imagen.
  - Con la misma semilla, el camino con parámetros da exactamente la misma
    salida que __call__ en los 4 aumentos.
  - Las 8 simetrías son distintas entre sí, y las 16 combinaciones posibles de
    sorteos cubren cada una exactamente 2 veces. Es decir, el aumento produce
    cada simetría con probabilidad 1/8.

  Pasan las 45 pruebas.

  Archivos cambiados

  Archivo: src/eurosat_tl/augment.py
  Resumen: Agrega apply_with_params (devuelve los parámetros sorteados por
    imagen) y la lista D4_ELEMENTS con d4_name; los flips + rotación pasan a
    RandomFlipRot90, con el mismo consumo de RNG que v2.
  ────────────────────────────────────────
  Archivo: scripts/aug_grid.py
  Resumen: Pone el parámetro sorteado en el título de cada celda, genera la
    nueva aug_grid_d4.png y deja espacio para el título general.
  ────────────────────────────────────────
  Archivo: tests/test_preprocess.py
  Resumen: 7 pruebas nuevas: camino con parámetros igual al de entrenamiento,
    RNG igual al de v2, simetrías D4 distintas y uniformes, y parámetros que
    describen la salida real.
  ────────────────────────────────────────
  Archivo: results/figures/aug_grid.png
  Resumen: Regenerada con los parámetros sorteados en el título de cada celda.
  ────────────────────────────────────────
  Archivo: results/figures/aug_grid_d4.png
  Resumen: Nueva: las 8 simetrías deterministas de las mismas imágenes A y B.
  ────────────────────────────────────────
  Archivo: verification/aug_grid_clasificacion.md
  Resumen: Regenerada (seguía vacía) con dos secciones: los aumentos sorteados
    y las simetrías del cuadrado, más un renglón de conclusión sobre flips +
    rotaciones.

  Todos siguen sin rastrear en git, así que la lista completa de la fase 1 es la
  misma de antes más aug_grid_d4.png.

> Hice commit de la fase 1. Recuerda la regla: si necesitas modificar código ya
  revisado o de otra fase, pregúntame antes. Empieza la fase 2: la calibración
  en MNIST con la receta y el split de la Tarea 6, sin cambios, y los datos en
  data/mnist/. Antes de correr las 9 celdas, muéstrame el código de
  calibration.py para revisarlo contra el notebook. Al terminar, dame la tabla
  de las 9 celdas contra las dos referencias (MPS 96.77% y CUDA 96.62%), dime
  qué archivos creaste y no hagas commit.
  ⎿  Read scripts\aug_grid.py (206 lines)
  ⎿  Read tests\test_preprocess.py (232 lines)
  ⎿  Read src\eurosat_tl\augment.py (149 lines)
  ⎿  Read verification\aug_grid_clasificacion.md (48 lines)
  ⎿  Read .gitignore (14 lines)

● Compacted using a summary written while you were away · turn off with
  "idleCompaction": false in settings.json

  Searched for 4 patterns, read 4 files (ctrl+o to expand)

● Estoy preparando la fase 2: ya releí el notebook de la Tarea 6 y la sección
  4.a de la especificación, y ahora compruebo que el código de ambas ejecuciones
  sea idéntico antes de escribir calibration.py. · summary

● PowerShell($py = @'
            import json, sys…)
  ⎿  celdas de código: 14 14
     idénticas: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
     distintas: []
     … +18 lines (ctrl+o to expand)

● PowerShell(git ls-files notebooks | Select-Object -First 20; "---ignored?";
            git check-ignore -v notebooks/data/MNIST/raw 2>&1; "---";
            Get-ChildItem -Recurse notebooks/data…)
  ⎿  Error: Exit code 1
     notebooks/data/MNIST/raw/t10k-images-idx3-ubyte
     notebooks/data/MNIST/raw/t10k-images-idx3-ubyte.gz
     notebooks/data/MNIST/raw/t10k-labels-idx1-ubyte
     notebooks/data/MNIST/raw/t10k-labels-idx1-ubyte.gz
     notebooks/data/MNIST/raw/train-images-idx3-ubyte
     notebooks/data/MNIST/raw/train-images-idx3-ubyte.gz
     notebooks/data/MNIST/raw/train-labels-idx1-ubyte
     notebooks/data/MNIST/raw/train-labels-idx1-ubyte.gz
     ---ignored?
     … +14 lines (ctrl+o to expand)

  Read 2 files (ctrl+o to expand)

● PowerShell(git log --oneline -- reference/Tarea6_Solucion.ipynb; git show
            --stat --oneline 48d8d78 | Select-Object -First 15)
  ⎿  fff3206 Ejecución notebook 6 CNN y Tarea
     48d8d78 Creación de estructura del proyecto final y carga de pdf y Not
     ebooks de referencia
     … +14 lines (ctrl+o to expand)

● Ahora escribo calibration.py como copia literal de las celdas [2], [3], [4],
  [6] y [13] del notebook.

● Write(src\eurosat_tl\calibration.py)
  ⎿  Wrote 293 lines to src\eurosat_tl\calibration.py
      1 """Calibración en MNIST (sección 4.a de la especificación): recet
        a y split de la Tarea 6 sin cambios.
      2
      3 Copia literal de reference/Tarea6_Solucion.ipynb. El código de es
        as celdas es idéntico en la
      4 ejecución MPS (commit 48d8d78) y en la CUDA (commit fff3206):
      5 - celda [2]: set_seed, sync, SEED
      6 - celda [3]: count_params, SimpleCNN
      7 - celda [4]: train_one_epoch, evaluate, run_experiment
      8 - celda [6]: normalización, split 54,000/6,000 y small_data (buil
     … +286 lines (~11 KB) (ctrl+o to expand)

● Ahora el config, el script y las pruebas, para que la revisión cubra todo lo
  que va a correr.

● Write(configs\calibration_mnist.yaml)
  ⎿  Wrote 44 lines to configs\calibration_mnist.yaml
       1 # Calibración en MNIST (especificación, sección 4.a): receta y s
         plit de la Tarea 6, sin cambios.
       2 # Los valores de la receta viven en src/eurosat_tl/calibration.p
         y (copia literal del notebook);
       3 # scripts/calibrate_mnist.py y tests/test_calibration.py verific
         an que este archivo coincida.
       4
       5 recipe:
       6   seed: 1234
       7   optimizer: SGD_mom          # torch.optim.SGD con momentum
     … +37 lines (ctrl+o to expand)

● Update(src\eurosat_tl\calibration.py)
  ⎿  Added 32 lines
      291  def grid_cells():
      292      """Orden de la celda [13]: dropout por fuera, weight decay
            por dentro."""
      293      return [(p, wd) for p in DROPOUTS for wd in WDS]
      294 +                                                              
      295 +                                                              
      296 +def recipe_dict():                                            
      297 +    """La receta tal como está en este módulo, para compararla
          + con configs/calibration_mnist.yaml."""                       
      298 +    return {                                                  
      299 +        "seed": SEED,                                         
      300 +        "optimizer": OPTIMIZER_NAME,                          
      301 +        "lr": LR,                                             
      302 +        "momentum": MOMENTUM,                                 
      303 +        "batch_size": BATCH_SMALL,                            
      304 +        "epochs": EPOCHS_SMALL,                               
      305 +        "early_stopping": False,                              
      306 +        "val_batch_size": VAL_BATCH,                          
      307 +        "val_fraction": 0.1,                                  
      308 +        "n_small": N_SMALL,                                   
      309 +        "normalize_mean": MEAN,                               
      310 +        "normalize_std": STD,                                 
      311 +        "num_workers": 0,                                     
      312 +    }                                                         
      313 +                                                              
      314 +                                                              
      315 +def config_mismatches(cfg):                                   
      316 +    """Diferencias entre el YAML y este módulo (lista vacía = 
          +coinciden)."""                                                
      317 +    out = []                                                  
      318 +    for key, value in recipe_dict().items():                  
      319 +        if cfg["recipe"].get(key) != value:                   
      320 +            out.append(f"recipe.{key}: yaml={cfg['recipe'].get
          +(key)!r} módulo={value!r}")                                   
      321 +    if list(cfg["grid"]["dropout_p"]) != DROPOUTS:            
      322 +        out.append(f"grid.dropout_p: yaml={cfg['grid']['dropou
          +t_p']} módulo={DROPOUTS}")                                    
      323 +    if list(cfg["grid"]["weight_decay"]) != WDS:              
      324 +        out.append(f"grid.weight_decay: yaml={cfg['grid']['wei
          +ght_decay']} módulo={WDS}")                                   
      325 +    return out                                                

● Write(scripts\calibrate_mnist.py)
  ⎿  Wrote 216 lines to scripts\calibrate_mnist.py
       1 """Fase 2: calibración en MNIST con la receta y el split de la T
         area 6 (especificación 4.a).
       2
       3 Corre las 9 celdas del grid dropout_p x weight_decay sobre small
         _data, guarda un JSON por celda
       4 en results/calibration/ y una tabla contra las dos ejecuciones d
         e referencia del notebook
       5 (MPS y CUDA). Criterio de la especificación: la celda p=0.5, wd=
         1e-3 debe quedar a 0.5 puntos
       6 o menos de 96.77%.
     … +210 lines (ctrl+o to expand)

  Read 1 file (ctrl+o to expand)

● Write(tests\test_calibration.py)
  ⎿  Wrote 131 lines to tests\test_calibration.py
       1 """Calibración en MNIST: el código es copia literal del notebook
          de la Tarea 6 y el split es el mismo."""
       2 import ast
       3 import json
       4
       5 import pytest
       6 import torch
       7 import yaml
       8 from torch.utils.data import DataLoader, TensorDataset
       9
     … +122 lines (ctrl+o to expand)

● Descargo MNIST a data/mnist/ y corro las pruebas (sin entrenar todavía).

● PowerShell(uv run python -c "from eurosat_tl import calibration as C; d =
            C.build_small_data(download=True);
            print(C.small_data_class_counts(d))" 2>&1 | Select-Object -Las…)
  ⎿  100%|██████████| 1.65M/1.65M [00:00<00:00, 3.81MB/s]

       0%|          | 0.00/4.54k [00:00<?, ?B/s]
     … +16 lines (ctrl+o to expand)
  ⎿  (timeout 10m)

● Las 62 pruebas pasan y el conteo de clases de small_data coincide con el
  notebook. Ahora hago una corrida smoke de una celda y 2 épocas, con salida en
  runs/, para verificar el script sin lanzar el grid. · summary

● PowerShell(uv run python scripts/calibrate_mnist.py --device cuda --smoke 2>&1
            | Select-Object -Last 20; git status --short)
  ⎿  small_data: [205, 222, 214, 195, 201, 179, 206, 191, 187, 200]  (train
     /val/small = 54000/6000/2000, params = 421642)
     device=cuda torch=2.11.0+cu128 gpu=NVIDIA GeForce RTX 5070 commit=2b82
     … +15 lines (ctrl+o to expand)
  ⎿  (timeout 5m)

● La época 1 del smoke coincide exactamente con la ejecución CUDA del notebook,
  y ahora guardo en memoria la regla de pedir permiso antes de tocar código ya
  revisado. · summary
  Searched for 1 pattern, recalled 1 memory, wrote 2 memories (ctrl+o to expand)

● calibration.py está listo para que lo revises: src/eurosat_tl/calibration.py.
  Todavía no corrí las 9 celdas, y no modifiqué ningún archivo de la fase 1.

  Correspondencia con el notebook

  El código de estas celdas es idéntico en las dos ejecuciones (MPS en 48d8d78 y
  CUDA en fff3206); lo comparé celda por celda.

  Notebook: Celda [2]: set_seed, sync, SEED
  calibration.py: líneas 41–58 (src/eurosat_tl/calibration.py#L41-L58)
  Copia: Literal
  ────────────────────────────────────────
  Notebook: Celda [3]: count_params, SimpleCNN
  calibration.py: líneas 64–95 (src/eurosat_tl/calibration.py#L64-L95)
  Copia: Literal
  ────────────────────────────────────────
  Notebook: Celda [4]: train_one_epoch, evaluate
  calibration.py: líneas 101–132 (src/eurosat_tl/calibration.py#L101-L132)
  Copia: Literal
  ────────────────────────────────────────
  Notebook: Celda [4]: run_experiment
  calibration.py: líneas 135–193 (src/eurosat_tl/calibration.py#L135-L193)
  Copia: Literal, salvo el dispositivo (abajo)
  ────────────────────────────────────────
  Notebook: Celda [6]: transformaciones, división 54,000/6,000, small_idx y
    loaders
  calibration.py: build_small_data, línea 208
    (src/eurosat_tl/calibration.py#L208)
  Copia: Mismas líneas, dentro de una función
  ────────────────────────────────────────
  Notebook: Celda [13]: argumentos de cada celda, orden del grid y fila de
    resumen
  calibration.py: run_cell, grid_cells, grid_row
    (src/eurosat_tl/calibration.py#L261-L293)
  Copia: Mismos valores

  Lo único que no es literal:

  1. Ruta de los datos: MNIST_ROOT = data/mnist, por la corrección B.
  2. Dispositivo explícito: en el notebook, run_experiment tomaba por defecto el
     dispositivo que detectaba solo. Aquí el valor por defecto es device=None,
     y la función falla si no recibe un dispositivo (línea 155
     (src/eurosat_tl/calibration.py#L155)).
  3. Partes de la celda [6] que no construyo: el conjunto de test de MNIST y el
     loader de los 54,000. El grid no los usa, y crearlos no gasta números
     aleatorios: la división usa su propio generador y cada corrida empieza con
     set_seed.

  Cómo verifiqué que es copia literal

  - Prueba contra el notebook: tests/test_calibration.py compara la estructura
    del código (el árbol sintáctico) contra el notebook. Seis funciones son
    idénticas, incluidos los docstrings. run_experiment difiere solo en la línea
    que exige el dispositivo y en su valor por defecto.
  - Split y modelo: el conteo de clases de small_data es [205 222 214 195 201
    179 206 191 187 200], los tamaños son 54,000/6,000/2,000 y el modelo tiene
    421,642 parámetros.
  - Smoke de 2 épocas en CUDA: la época 1 es idéntica a la de la ejecución CUDA
    del notebook (tr_loss=1.8605 tr_acc=39.15% val_loss=0.8420 val_acc=74.20%).
    Esa salida quedó en runs/, que git ignora.
  - Pruebas: pasan las 62 (45 de antes y 17 nuevas).

  Dos cosas para que decidas

  - MNIST está en git: notebooks/data/MNIST/raw/ está rastreado en el
    repositorio (unos 68 MB). Tú lo subiste en un commit anterior. Mi código no
    lo usa: descargué una copia nueva a data/mnist/, que sí está ignorada.
    Puedes dejarlo como está o quitarlo del índice con git rm --cached; tú
    decides.
  - Necesito un commit antes de correr: el script se niega a correr las 9 celdas
    si hay cambios sin commit, porque estos resultados se van a reportar.
    Cuando apruebes el código y hagas commit, corro uv run python
    scripts/calibrate_mnist.py --device cuda. Tarda unos 5 minutos y te entrego
    la tabla de las 9 celdas contra MPS (96.77%) y CUDA (96.62%).

  Archivos nuevos hasta ahora, todos sin rastrear:

  ┌────────────────────────────────┬─────────────────────────────────────────┐
  │            Archivo             │                 Resumen                 │
  ├────────────────────────────────┼─────────────────────────────────────────┤
  │                                │ Copia literal de la receta y el split   │
  │ src/eurosat_tl/calibration.py  │ de la Tarea 6, con el dispositivo       │
  │                                │ explícito y los datos en data/mnist/.   │
  ├────────────────────────────────┼─────────────────────────────────────────┤
  │                                │ Revisa todo antes de entrenar, corre el │
  │ scripts/calibrate_mnist.py     │  grid y guarda un JSON por celda y un   │
  │                                │ resumen contra las dos referencias;     │
  │                                │ tiene un modo --smoke.                  │
  ├────────────────────────────────┼─────────────────────────────────────────┤
  │                                │ La receta, el criterio (96.77 ± 0.5) y  │
  │ configs/calibration_mnist.yaml │ los 9 valores de cada referencia; se    │
  │                                │ verifica que coincida con el módulo.    │
  ├────────────────────────────────┼─────────────────────────────────────────┤
  │                                │ 17 pruebas: copia literal contra el     │
  │ tests/test_calibration.py      │ notebook, receta, parámetros,           │
  │                                │ reproducibilidad, tamaños y conteo de   │
  │                                │ clases del split.                       │
  └────────────────────────────────┴─────────────────────────────────────────┘

> Hice commit. Corre la calibración completa con --device cuda y dame la tabla
  de las 9 celdas contra las dos referencias, con la diferencia de la celda
  dropout 0.5 y weight decay 1e-3 respecto a 96.77%.

● PowerShell(git status --short; git log --oneline -1; uv run python
            scripts/calibrate_mnist.py --device cuda 2>&1 | Select-Object -Last
            25)
  ⎿  06e394b agente: fase 2, calibración en MNIST copiada literal de la Tar
     ea 6 (prueba de árbol sintáctico, smoke con época 1 idéntica), 17 prue
     bas nuevas
     … +24 lines (ctrl+o to expand)
  ⎿  (timeout 10m)

● PowerShell(git status --short; uv run python -c "import json; s=json.load(open
            ('results/calibration/summary_cuda.json',encoding='utf-8'));
            print(set(s['statuses'].values()…)
  ⎿  ?? results/calibration/
     {'completed'} 4.4 06e394b False

● La calibración pasa el criterio, pero por poco. En la celda dropout 0.5,
  weight decay 1e-3 obtuve 96.333%, que queda a −0.437 puntos de 96.77%; la
  tolerancia es 0.5.

  Las 9 corridas terminaron sin divergencias, en 4.4 minutos, desde el commit
  06e394b con el árbol limpio y --device cuda (RTX 5070, torch 2.11.0+cu128).

  Tabla de las 9 celdas

  Es el val_acc final en la época 40, sobre las 6,000 imágenes de validación;
  una imagen equivale a 0.017 puntos.

  ┌───────────┬──────────────┬─────────┬─────────┬────────┬─────────┬────────┐
  │           │              │  Esta   │  MPS    │ Δ vs   │  CUDA   │ Δ vs   │
  │ dropout_p │ weight_decay │ corrida │ 48d8d78 │  MPS   │ fff3206 │  CUDA  │
  │           │              │  (CUDA) │         │        │         │        │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.0       │ 0            │ 95.850  │ 95.800  │ +0.050 │ 95.850  │ +0.000 │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.0       │ 1e-4         │ 95.717  │ 95.717  │ +0.000 │ 95.750  │ −0.033 │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.0       │ 1e-3         │ 95.700  │ 95.783  │ −0.083 │ 95.750  │ −0.050 │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.2       │ 0            │ 96.200  │ 96.450  │ −0.250 │ 96.417  │ −0.217 │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.2       │ 1e-4         │ 96.300  │ 96.417  │ −0.117 │ 96.350  │ −0.050 │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.2       │ 1e-3         │ 96.450  │ 96.400  │ +0.050 │ 96.433  │ +0.017 │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.5       │ 0            │ 96.317  │ 96.567  │ −0.250 │ 96.683  │ −0.366 │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.5       │ 1e-4         │ 96.667  │ 96.500  │ +0.167 │ 96.650  │ +0.017 │
  ├───────────┼──────────────┼─────────┼─────────┼────────┼─────────┼────────┤
  │ 0.5       │ 1e-3         │ 96.333  │ 96.767  │ −0.434 │ 96.617  │ −0.284 │
  └───────────┴──────────────┴─────────┴─────────┴────────┴─────────┴────────┘

  El criterio dice 96.77%, pero la tabla del notebook da 96.767; por eso la
  diferencia contra el criterio es −0.437 y contra la columna MPS es −0.434.

  Lo que no coincide con lo esperado

  - La mejor celda cambia. La especificación espera como mejor celda dropout 0.5
    con weight decay 1e-3. Aquí ganó dropout 0.5 con weight decay 1e-4
    (96.667%), 0.33 puntos arriba. Las tres celdas de dropout 0.5 quedan dentro
    de 0.35 puntos entre sí. El error estándar binomial con 6,000 imágenes es de
    unos 0.24 puntos, así que no se distinguen; lo mismo pasaba en el notebook.
  - No reproduce exactamente la ejecución CUDA del notebook, aunque usa el mismo
    código, la misma GPU, la misma versión de torch y la misma semilla. La
    época 1 es idéntica, como en el smoke, y después las corridas se separan; la
    mayor diferencia es de 0.37 puntos. Mi hipótesis: las convoluciones y el
    max pooling de cuDNN no son deterministas con las banderas por defecto
    (cudnn.deterministic=False), y las diferencias pequeñas se acumulan en 40
    épocas. No lo he comprobado. Si es así, el ruido entre corridas idénticas es
    del mismo orden que la tolerancia de 0.5, y el margen de 0.06 que quedó no
    significa mucho.
  - La conclusión de fondo de la Tarea 6 sí se mantiene.
    - El dropout sube el promedio de forma monótona: 95.76% con p=0, 96.32% con
      p=0.2 y 96.44% con p=0.5.
    - El weight decay no mueve nada: 96.12%, 96.23% y 96.16%.

  Mi propuesta: para confirmar la hipótesis del no determinismo, puedo repetir
  la celda del criterio dos veces más con la misma semilla. Son unos 60
  segundos, y el script de diagnóstico y su salida irían en el scratchpad, sin
  escribir en results/. Si las dos repeticiones salen distintas, queda
  demostrado que la diferencia es ruido de la GPU y no un error de código. Tú
  decides si la hago y si este resultado basta para cerrar la fase 2.

  Archivos creados

  No hice commit.

  Archivo: results/calibration/calib_mnist_p{p}_wd{wd}_cuda.json (9 archivos)
  Resumen: Un JSON por celda con commit, entorno y banderas, huella de los
    datos, historia por época, resumen y diferencias contra las dos
    referencias.
  ────────────────────────────────────────
  Archivo: results/calibration/summary_cuda.json
  Resumen: Resumen de las 9 corridas y resultado del criterio (−0.437 puntos,
    pasa).
  ────────────────────────────────────────
  Archivo: results/calibration/summary_cuda.md
  Resumen: La tabla de arriba con la línea del criterio.

> Hice commit de los resultados. Sí, haz el diagnóstico de determinismo: repite
  la celda p=0.5, wd=1e-3 dos veces más con la misma semilla y en el mismo
  commit. No uses el scratchpad: guarda el script en scripts/ y el resultado en
  verification/calibracion_determinismo.md, con el val_acc final de cada
  repetición, la primera época en que difieren y las banderas de cuDNN. No
  escribas en results/ y no hagas commit.

● Write(scripts\check_calibration_determinism.py)
  ⎿  Wrote 174 lines to scripts\check_calibration_determinism.py
       1 """Diagnóstico de determinismo de la calibración (fase 2).
       2
       3 Repite N veces la celda p=0.5, wd=1e-3 con la misma semilla (123
         4), el mismo código y el mismo
       4 dispositivo que la corrida oficial de results/calibration/, y co
         mpara época por época, con
       5 igualdad exacta de floats, las cuatro métricas (train_loss, trai
         n_acc, val_loss, val_acc).
       6
       7 No escribe en results/: el informe va a verification/calibracion
     … +168 lines (~8 KB) (ctrl+o to expand)

● PowerShell(git log --oneline -2; uv run python
            scripts/check_calibration_determinism.py --device cuda 2>&1 |
            Select-Object -Last 60)
  ⎿  2445a07 agente: fase 2, calibración completa en CUDA (commit 06e394b):
      celda p=0.5, wd=1e-3 en 96.333%, -0.437 vs 96.77%, pasa
     06e394b agente: fase 2, calibración en MNIST copiada literal de la Tar
     … +59 lines (ctrl+o to expand)
  ⎿  (timeout 10m)

● PowerShell(uv run pytest -q 2>&1 | Select-Object -Last 3; git status --short)
  ⎿  ..............................................................
        [100%]
     62 passed in 2.65s
     … +2 lines (ctrl+o to expand)
  ⎿  (timeout 5m)

● El diagnóstico confirma que las corridas no son deterministas. Con el mismo
  código, la misma semilla y la misma GPU, las tres corridas de la celda p=0.5,
  wd=1e-3 son distintas desde la época 1, y al final quedan separadas por 0.40
  puntos.

  ┌──────────────────────────────┬─────────────┬────────────────┬───────────┐
  │           Corrida            │  val_acc    │  Aciertos de   │   Δ vs    │
  │                              │    final    │     6,000      │  96.77%   │
  ├──────────────────────────────┼─────────────┼────────────────┼───────────┤
  │ Oficial (en results/, commit │ 96.333%     │ 5780           │ −0.437    │
  │  06e394b)                    │             │                │           │
  ├──────────────────────────────┼─────────────┼────────────────┼───────────┤
  │ Repetición 1                 │ 96.583%     │ 5795           │ −0.187    │
  ├──────────────────────────────┼─────────────┼────────────────┼───────────┤
  │ Repetición 2                 │ 96.733%     │ 5804           │ −0.037    │
  └──────────────────────────────┴─────────────┴────────────────┴───────────┘

  - Primera diferencia: aparece en la época 1, en train_loss y val_loss, en los
    tres pares de corridas. Al principio el tamaño es de redondeo de float32,
    entre 2e-9 y 3e-8 en train_loss. Por eso el val_acc de la época 1 sale igual
    (74.200%) en las tres. val_acc empieza a diferir en la época 2 y train_acc
    en la 3; para la época 40 la diferencia creció hasta 0.40 puntos.
  - Banderas de cuDNN: son las mismas que en la corrida oficial:
    cudnn_deterministic=False, cudnn_benchmark=False,
    deterministic_algorithms=False y convoluciones en TF32
    (cudnn_conv_fp32_precision=tf32). cuDNN es la versión 91900.
  - Mismas condiciones: comprobé que no hay ninguna diferencia en src/, configs/
    ni en scripts/calibrate_mnist.py entre 06e394b y el árbol actual. HEAD es
    2445a07, el commit de los resultados, que no cambió el código. Los índices
    de small_data y de validación son los mismos que en la corrida oficial,
    verificados con SHA-256. El único archivo sin rastrear al correr era el
    script nuevo.

  Qué significa

  - Para la calibración: la diferencia contra las referencias se explica por
    ruido de la GPU, no por un error de código. Las tres corridas promedian
    96.55% con desviación estándar de 0.20; la referencia (96.77) queda a 1.1
    desviaciones, y la ejecución CUDA del notebook (96.62) cae dentro del rango
    que medí. Lo que sí queda en evidencia es que el 96.333% "oficial" fue la
    corrida más baja de las tres. El margen de 0.06 que dejó contra la
    tolerancia de 0.5 depende del ruido; no es una medida de precisión de la
    reproducción.
  - Para la fase 3 (tú decides): con las banderas por defecto, que pide la
    especificación, las corridas de EuroSAT tampoco serán reproducibles bit a
    bit. Esto afecta dos cosas:
    - La búsqueda de learning rate con la semilla 0 lleva este ruido incluido.
    - La desviación entre semillas de la especificación mide la semilla y el
      ruido de la GPU juntos.

    Una alternativa sería activar cudnn.deterministic=True, pero eso contradice
    la decisión 2 (banderas por defecto). Mi recomendación es no cambiar las
    banderas y anotar esto como limitación en el reporte.

  Archivos creados

  No hice commit y no escribí en results/. Pasan las 62 pruebas.

  Archivo: scripts/check_calibration_determinism.py
  Resumen: Repite 2 veces la celda p=0.5, wd=1e-3 con la misma semilla. Antes
    de correr verifica que el código y los índices sean los de la corrida
    oficial, y después compara las 4 métricas época por época con igualdad
    exacta.
  ────────────────────────────────────────
  Archivo: verification/calibracion_determinismo.md
  Resumen: Informe con el entorno, las banderas de cuDNN, el val_acc final de
    cada corrida, la primera época de diferencia por par y por métrica, y el
    val_acc por época.