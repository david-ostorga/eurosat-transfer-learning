
> Vamos a trabajar el proyecto descrito en docs/proyecto_colaboracion_ia.pdf
  siguiendo mi especificación en docs/Especificación final Oscar David Ostorga
  Flores.pdf, que es la fuente de verdad. Léelas completas, y también
  reference/Tarea6_Solucion.ipynb, que es la referencia de la calibración.

  Antes de escribir código, dame un plan por fases (las cinco de la
  especificación) que incluya:
  1. Qué archivos vas a crear en src/eurosat_tl, scripts, configs y tests, y
  qué hace cada uno.
  2. Cómo cumples cada decisión de la especificación: splits 200/300/1,500 por
  clase guardados en splits.json, calibración con la receta y el split de MNIST
  de la Tarea 6 sin cambios, 224 x 224 en los cinco brazos, normalización y
  modo de BatchNorm por brazo, búsqueda de learning rate con la semilla 0,
  early stopping, fp32 y --device cuda explícito para resultados finales.
  3. Qué pruebas vas a escribir en tests/ para detectar fuga de datos y errores
  de BatchNorm o de evaluación.
  4. Qué campos tendrá el JSON que cada corrida guarda en results/.
  5. Cómo evitas que la carga de datos sea un cuello de botella en Windows.
  6. Cuántas corridas implica cada fase y cuánto tiempo estimas en una
  RTX 5070.

  Si algo de la especificación es ambiguo, contradictorio o te parece
  incorrecto, señálalo en vez de decidirlo. No escribas código hasta que
  apruebe el plan.

● Voy a leer los documentos y la referencia antes de proponer nada.

  Searched for 1 pattern (ctrl+o to expand)

● PowerShell(git ls-files; Get-ChildItem -Force | Select-Object Name;
            Get-ChildItem -Recurse -Directory -Exclude .venv,.git | Where-Object
            { $_.FullName -notmatch '\\\.venv\…)
  ⎿  .gitattributes
     .gitignore
     .python-version
     … +53 lines (ctrl+o to expand)

● Nota: docs/proyecto_colaboracion_ia.pdf no existe; el archivo es
  docs/ProyectoColaboracionIA.pdf. Leo ese.

  Read 2 files (ctrl+o to expand)

● Ahora el notebook de referencia. Extraigo celdas de código y salidas de texto
  para leerlo completo.

● PowerShell($s = @'
            import json, sys…)
  ⎿  Error: Exit code 1
     ===== [0] markdown =====
     ## Tarea 6: CNN � Soluciones


     Protocolo experimental: semilla fija (`SEED = 1234`), el mismo split 90/10,
     **un solo factor variado a la vez**, y para cada experimento curvas +
     tabla resumen + interpretaci�n con n�meros reales.

     ===== [1] markdown =====
     ### 0. Andamiaje reutilizado del notebook de clase


     … +201 lines (ctrl+o to expand)

● PowerShell($env:PYTHONIOENCODING="utf-8"; $d = Join-Path $env:TEMP "claude\ad1
            8c15cd23a43c5\9ca9618b-23df-40c2-ba65-9b00fe99afb7\scratchpad";
            .\.venv\Scripts\python.exe -I…)
  ⎿  Traceback (most recent call last):
       File "C:\Users\OSCARD~1\AppData\Local\Temp\claude\ad18c15cd23a43c5\9
     ca9618b-23df-40c2-ba65-9b00fe99afb7\scratchpad\dump_nb.py", line 11, i
     … +64 lines (ctrl+o to expand)

● PowerShell($d = Join-Path $env:TEMP "claude\ad18c15cd23a43c5\9ca9618b-23df-40c
            2-ba65-9b00fe99afb7\scratchpad"; $c = Get-Content "$d\dump_nb.py"
            -Raw; $c = "import sys; sys…)
  ⎿  Name              Length
     ----              ------
     dump_nb.py           741
     … +4 lines (ctrl+o to expand)

  Read 1 file (ctrl+o to expand)

● La versión actual del notebook (commit fff3206) dio otro resultado al
  ejecutarse en CUDA en esta máquina, distinto del 96.77% de la especificación.
  Ahora reviso el commit original (48d8d78) para ver de dónde sale esa cifra.
  · summary

  Searched for 1 pattern (ctrl+o to expand)

● La versión original (48d8d78) se ejecutó en MPS con torch 2.14.0 y es la que
  da 96.77%. Reviso la configuración del repo y el notebook de clase.

● PowerShell(Get-Content pyproject.toml, .gitignore, .gitattributes, README.md,
            .python-version; "--- verification:"; Get-ChildItem -Force
            verification; "--- nb cnn:"; $d =…)
  ⎿  [project]
     name = "eurosat-transfer-learning"
     version = "0.1.0"
     … +127 lines (ctrl+o to expand)

● Ya tengo todo lo necesario. Guardo una nota breve de cómo quieres trabajar en
  este proyecto y te entrego el plan.

  Searched memories, wrote 2 memories (ctrl+o to expand)

● Plan de trabajo: EuroSAT, desde cero vs. transfer learning

  Leí completos los dos PDF y el notebook reference/Tarea6_Solucion.ipynb, tanto
  la versión actual como la anterior en git. No he escrito código.

  0. Antes del plan: dos hallazgos

  a) Nombre del archivo. docs/proyecto_colaboracion_ia.pdf no existe. El
  documento del proyecto es docs/ProyectoColaboracionIA.pdf, y ese fue el que
  leí.

  b) El notebook actual ya no imprime 96.77%. Es el punto más importante. Hay
  dos ejecuciones distintas en git:

  ┌────────────────────┬───────────────────────┬─────────────┬─────────────┐
  │    Versión del     │                       │   Celda     │             │
  │      notebook      │  Dispositivo / torch  │   p=0.5,    │ Mejor celda │
  │                    │                       │   wd=1e-3   │             │
  ├────────────────────┼───────────────────────┼─────────────┼─────────────┤
  │ 48d8d78 (14 nov,   │ MPS, torch 2.14.0     │ 96.77%      │ p=0.5,      │
  │ original)          │                       │             │ wd=1e-3     │
  ├────────────────────┼───────────────────────┼─────────────┼─────────────┤
  │ fff3206 (17 nov,   │ CUDA (esta RTX 5070), │             │ p=0.5, wd=0 │
  │ la que está en     │  torch 2.11.0+cu128   │ 96.62%      │  → 96.68%   │
  │ HEAD)              │                       │             │             │
  └────────────────────┴───────────────────────┴─────────────┴─────────────┘

  El 96.77% de la especificación viene de la ejecución en MPS. El archivo que
  hoy está en reference/ ya es una corrida en CUDA. En esa corrida la mejor
  celda es otra, aunque las tres celdas con p=0.5 quedan a menos de 0.1 punto
  entre sí. Esto también afecta el plan B de la MacBook: la corrida en MPS usó
  otra versión de torch (2.14.0 contra 2.11.0), así que una diferencia no se
  puede atribuir solo al hardware. Te pido una decisión al respecto en la
  sección 7.

  ---

  1. Archivos por fase

  src/eurosat_tl/

  Archivo: repro.py
  Fase: 1
  Qué hace: set_seed igual al de la Tarea 6. Resuelve el dispositivo sin
    fallback: si pides cuda y no hay, falla. Captura el entorno (commit, si el
    árbol está sucio, torch, CUDA, cuDNN, GPU, banderas TF32/cuDNN) y los
    SHA-256.
  ────────────────────────────────────────
  Archivo: splits.py
  Fase: 1
  Qué hace: make_splits y verify_splits: disjuntos, 200/300/1,500 por clase,
    totales de 2,000/3,000/15,000, 7,000 sin usar, checksum de etiquetas.
    load_splits() es la única puerta de entrada a los splits.
  ────────────────────────────────────────
  Archivo: data.py
  Fase: 1
  Qué hace: Descarga EuroSAT con torchvision.datasets.EuroSAT y decodifica las
    27,000 imágenes una sola vez a un caché uint8 [27000,3,64,64] en data/
    (ignorado por git). Valida el caché contra el checksum de splits.json.
  ────────────────────────────────────────
  Archivo: preprocess.py
  Fase: 1
  Qué hace: Una sola función de entrada al modelo para los cinco brazos: uint8
    → [0,1], aumento opcional, resize a 224 bilineal y normalización del
    brazo. Incluye las estadísticas de train para el brazo desde cero y la
    luminancia para los terciles.
  ────────────────────────────────────────
  Archivo: augment.py
  Fase: 1
  Qué hace: Las cuatro condiciones del inciso b) con torchvision.transforms.v2
    y los parámetros exactos de la especificación. El intercambio R/B es una
    transformación propia.
  ────────────────────────────────────────
  Archivo: calibration.py
  Fase: 2
  Qué hace: Copia literal del código de la Tarea 6: SimpleCNN de 1 canal,
    train_one_epoch, evaluate, run_experiment, random_split con generador
    1234, small_idx[:2000] y num_workers=0. Los únicos cambios son quitar las
    gráficas, pedir --device explícito y guardar JSON.
  ────────────────────────────────────────
  Archivo: models.py
  Fase: 3
  Qué hace: SimpleCNN3: 3 canales + AdaptiveAvgPool2d(7), 422,218 parámetros.
    Constructores de ResNet-18 por brazo, apply_trainability(model, arm),
    set_train_mode(model, arm) (reemplaza a model.train()), grupos de
    parámetros con la cabeza a 10× y carga de la cabeza congelada.
  ────────────────────────────────────────
  Archivo: train.py
  Fase: 3
  Qué hace: Una época, evaluación (model.eval() + torch.no_grad()), early
    stopping que restaura la mejor época, normas de gradiente, tiempos con
    cuda.synchronize y detección de NaN.
  ────────────────────────────────────────
  Archivo: metrics.py
  Fase: 3
  Qué hace: Accuracy, F1 macro (sklearn), matriz de confusión, accuracy por
    clase y por tercil de brillo.
  ────────────────────────────────────────
  Archivo: results.py
  Fase: 3
  Qué hace: Esquema del JSON, escritura atómica con LF y carga para el
    análisis. El análisis rechaza corridas smoke, de un dispositivo distinto
    de cuda, con el árbol sucio o con otro hash de splits.
  ────────────────────────────────────────
  Archivo: plots.py
  Fase: 3–4
  Qué hace: Curvas train/val, matrices de confusión, cuadrícula de aumentos y
    filtros.

  scripts/

  Archivo: make_splits.py
  Fase: 1
  Qué hace: Crea splits/splits.json. Si el archivo ya existe, no lo
    sobreescribe: solo lo verifica e imprime el reporte.
  ────────────────────────────────────────
  Archivo: aug_grid.py
  Fase: 1
  Qué hace: Cuadrícula de 10 filas (una por clase) por 9 columnas: la original
    y 2 ejemplos de cada uno de los 4 aumentos, mostrados a 224 como los ve la
    red. Además deja una plantilla verification/aug_grid_clasificacion.md para
    que tú anotes antes de entrenar qué aumentos preservan la etiqueta y
    cuáles la rompen.
  ────────────────────────────────────────
  Archivo: calibrate_mnist.py
  Fase: 2
  Qué hace: Corre las 9 celdas y genera una tabla contra la referencia, según
    el criterio que elijas en la sección 7.
  ────────────────────────────────────────
  Archivo: train_run.py
  Fase: 3–4
  Qué hace: Una corrida: --arm --lr --seed --aug --device (obligatorio)
    [--smoke] [--defer-test].
  ────────────────────────────────────────
  Archivo: lr_search.py
  Fase: 3
  Qué hace: Corre las 3 LR de un brazo con la semilla 0 y aplica la regla de
    selección. Si la elegida cae en un extremo, se detiene y lo reporta; no
    extiende la cuadrícula por su cuenta.
  ────────────────────────────────────────
  Archivo: evaluate_test.py
  Fase: 3
  Qué hace: Evalúa el test una vez sobre el checkpoint elegido y se niega a
    hacerlo si ese checkpoint ya tiene test.
  ────────────────────────────────────────
  Archivo: run_phase.py
  Fase: 3–4
  Qué hace: Orquesta las fases en el orden correcto: el brazo congelado antes
    de los fine-tunings. Se puede reanudar: salta las corridas cuyo JSON ya
    existe con la misma configuración.
  ────────────────────────────────────────
  Archivo: analyze.py --part {a,b,c,d}
  Fase: 3–4
  Qué hace: Tablas de media ± desviación estándar, curvas, confusión,
    terciles, filtros y cambio de norma L2.
  ────────────────────────────────────────
  Archivo: audit_results.py
  Fase: 5
  Qué hace: Revisa que todos los JSON finales tengan cuda, no smoke, árbol
    limpio, el mismo SHA de splits y el commit esperado.

  configs/: eurosat.yaml (base común, los cinco brazos con su modo de BatchNorm,
  normalización y cuadrícula de LR, y los 4 aumentos) y calibration_mnist.yaml
  (receta de la Tarea 6; el código verifica que coincida y la trata como solo
  lectura).

  tests/: los detallo en la sección 3.

  ---

  2. Cómo cumplo cada decisión

  Decisión: Splits 200/300/1,500
  Implementación: Un solo np.random.default_rng(0). Recorro las clases en el
    orden de class_to_idx, permuto los índices de cada clase y corto [0:200],
    [200:500] y [500:2000]. splits.json guarda: dataset_size = 27000,
    class_to_idx, SHA-256 del vector de etiquetas int64 en el orden del
    dataset, índices ordenados, conteos, semilla, generador y versión de
    torchvision. Se escribe con LF. Si Pasture ≠ 2,000 o el total ≠ 27,000, el
    script se detiene.
  ────────────────────────────────────────
  Decisión: Nadie vuelve a dividir
  Implementación: Todo pasa por load_splits(), que verifica el checksum contra
    el dataset cargado. Una prueba busca random_split / train_test_split en
    src/ y scripts/ y solo los permite en calibration.py.
  ────────────────────────────────────────
  Decisión: Calibración sin cambios
  Implementación: Código copiado del notebook, con el mismo orden de llamadas,
    porque el orden de consumo del RNG importa: set_seed → construir el modelo
    → el DataLoader con shuffle=True y num_workers=0. MNIST se lee de
    notebooks/data/, la misma ruta que usó el notebook. Una prueba compara los
    conteos por clase de small_data con lo que imprimió el notebook: [205 222
    214 195 201 179 206 191 187 200].
  ────────────────────────────────────────
  Decisión: 224 × 224 en los cinco brazos
  Implementación: Una sola función de preprocesamiento. Aserción en tiempo de
    ejecución de que la entrada es (B,3,224,224). El resize va después del
    aumento. En el recorte, la propia RandomResizedCrop lleva el recorte de 64
    a 224, así que hay un solo remuestreo.
  ────────────────────────────────────────
  Decisión: Normalización por brazo
  Implementación: norm: imagenet para los tres brazos preentrenados y la
    ResNet aleatoria. norm: train_stats para la SimpleCNN, calculadas solo
    sobre los 2,000 índices de train y sin aumento (pendiente la decisión 4).
    Los valores usados quedan en el JSON.
  ────────────────────────────────────────
  Decisión: Modo de BatchNorm
  Implementación: set_train_mode llama a model.train() y después pone en
    .eval() lo congelado: en el brazo congelado, todo salvo fc; en el parcial,
    todo salvo layer4 y fc. requires_grad=False en lo congelado, y el
    optimizador solo recibe parámetros entrenables. Al inicio de cada época
    una aserción cuenta las BatchNorm en modo train contra lo esperado, y el
    conteo queda en el JSON.
  ────────────────────────────────────────
  Decisión: LR de la cabeza a 10×
  Implementación: Grupos de AdamW. Parcial: layer4 a lr y fc a 10·lr.
    Completo: backbone a lr y fc a 10·lr. Aleatoria y SimpleCNN: un solo lr.
    El weight decay de 1e-4 aplica a todos los parámetros, incluidos sesgos y
    BatchNorm, igual que en la Tarea 6.
  ────────────────────────────────────────
  Decisión: Cabeza inicial de los fine-tunings
  Implementación: El fine-tuning con semilla s carga la fc del checkpoint
    congelado (LR elegida, semilla s, mejor época). El JSON registra el run_id
    y el SHA-256 de esa fuente.
  ────────────────────────────────────────
  Decisión: Búsqueda de LR con semilla 0
  Implementación: Para cada LR, la mejor época es argmin val_loss (la primera
    si hay empate) y la puntuación es la val_acc en esa época. Gana la mayor
    puntuación; si empatan, la de menor val_loss. Las semillas 1 y 2 usan la
    LR elegida.
  ────────────────────────────────────────
  Decisión: Early stopping
  Implementación: Paciencia de 5 sobre val_loss con min_delta = 0 y máximo de
    30 épocas. El mejor state_dict se copia a CPU y se restaura antes de
    evaluar el test.
  ────────────────────────────────────────
  Decisión: El test nunca decide
  Implementación: Las corridas de búsqueda se lanzan con --defer-test. Después
    de elegir la LR, evaluate_test.py evalúa solo el checkpoint elegido
    (decisión 5). La función de evaluación no recibe ningún parámetro de
    aumento.
  ────────────────────────────────────────
  Decisión: fp32
  Implementación: Sin autocast ni GradScaler; una prueba busca esos símbolos
    en el código. Las banderas TF32/cuDNN se registran en cada corrida
    (decisión 2).
  ────────────────────────────────────────
  Decisión: --device cuda explícito
  Implementación: argparse con required=True y sin valor por defecto. Las
    corridas finales exigen el árbol de git limpio para que el hash del commit
    signifique algo. --allow-dirty existe solo para smoke y queda registrado.
  ────────────────────────────────────────
  Decisión: Regla de alto
  Implementación: Cada época registra train_acc_running (en modo train, como
    en la Tarea 6) y train_acc_eval (las 2,000 de train en modo eval, sin
    aumento). El dropout y el aumento explican que val > train_running, pero
    no que val > train_eval. Si pasa lo segundo, la corrida se marca con flags
    y la reporto antes de seguir.

  ---

  3. Pruebas (tests/)

  Corren en CPU con datos sintéticos y tardan segundos. Las que necesitan
  EuroSAT se saltan si el caché no existe.

  - test_splits.py: intersecciones vacías; conteos 200/300/1,500 por clase y
    totales 2,000/3,000/15,000; 7,000 sin usar; regenerar con semilla 0 da
    índices idénticos; el checksum coincide; splits.json no contiene bytes \r.
  - test_leakage.py:
    - Las estadísticas de normalización y los umbrales de brillo no cambian si
      modifico imágenes de val o test, y coinciden con un cálculo manual sobre
      train.
    - No hay duplicados por contenido de píxeles entre los splits. Hash de las
      20,000 imágenes usadas. Esto va más allá de la intersección de índices:
      EuroSAT podría traer archivos idénticos. Si aparece alguno, lo reporto y
      no lo corrijo en silencio.
    - El camino de evaluación es determinista: dos llamadas dan el mismo tensor,
      igual a resize + normalizar.
  - test_batchnorm.py: por brazo, con el loop real de train_one_epoch y no solo
    con el setter, después de un paso:
    - congelado: running_mean, running_var y num_batches_tracked sin cambio en
      todo el backbone, y el backbone sin cambio bit a bit; solo cambia fc;
    - parcial: el stem y layer1–layer3 intactos; layer4 y fc cambian;
    - completo y aleatoria: todas las BatchNorm en modo train.
  - test_evaluation.py:
    - evaluate deja la red en modo eval: con dropout, la salida es idéntica en
      dos llamadas; las estadísticas de BatchNorm no cambian; la salida no tiene
      requires_grad.
    - Recorre el set completo, sin drop_last (cuenta 3,000 y 15,000).
    - Alineación predicción–etiqueta: un modelo "oráculo" da 100% y uno
      permutado da alrededor de 10%.
    - Accuracy y F1 contra sklearn en un caso conocido.
    - La última capa es Linear, sin softmax, porque CrossEntropyLoss recibe
      logits.
  - test_preprocess.py: salida de 224×224 para los 5 brazos × (sin aumento + 4
    aumentos); el intercambio R/B intercambia de verdad; el recorte respeta la
    escala 0.05–0.15; ImageNet frente a estadísticas de train según el brazo.
  - test_models.py: 422,218 parámetros en la SimpleCNN y 11,181,642 en la
    ResNet-18; parámetros entrenables por brazo; la cabeza cargada es igual a la
    congelada; los grupos de LR están a 1× y 10×.
  - test_early_stopping.py: secuencias sintéticas de val_loss: se detiene a las
    5 épocas sin mejora, restaura la mejor época, y la regla de selección de LR
    aplica bien el desempate.
  - test_calibration.py: 54,000/6,000; conteos de small_data iguales a los del
    notebook; 421,642 parámetros; SGD con momentum 0.9, lr 1e-2, batch 64 y 40
    épocas.
  - test_results.py: el JSON tiene todos los campos, y el análisis rechaza
    corridas smoke, de otro dispositivo o con el árbol sucio.

  ---

  4. JSON por corrida (results/<fase>/<run_id>.json)

  - Identificación: schema_version, run_id, phase (calibration | a_lr_search | a
    | b), status (completed | failed_nan | interrupted), smoke, started_at,
    finished_at, argv.
  - Trazabilidad: git_commit, git_dirty, config (resuelta y completa),
    config_sha256, splits_sha256, label_checksum, dataset_size,
    pretrained_weights (id + SHA-256), head_init_source (run_id + SHA-256).
  - Entorno: device, gpu_name, python, torch, torchvision, cuda, cudnn,
    platform, backend_flags (cuDNN TF32, matmul TF32/fp32_precision,
    float32_matmul_precision, cudnn.benchmark, cudnn.deterministic), dtype:
    float32, amp: false.
  - Configuración: arm, seed, lr_backbone, lr_head, optimizer, weight_decay,
    batch_size, max_epochs, patience, aug, image_size, norm_mean, norm_std,
    bn_train_modules (esperado / observado), n_params_total, n_params_trainable.
  - Historia por época: train_loss, train_acc_running, train_acc_eval, val_loss,
    val_acc, grad_norm_mean, grad_norm_max (total y por grupo: backbone /
    cabeza), lr, epoch_time_s, data_time_s.
  - Early stopping: best_epoch, epochs_run, stopped_early (falso si llegó al
    tope de 30), best_val_loss, best_val_acc.
  - Test (null si se difirió): acc, macro_f1, per_class_acc, confusion_matrix
    10×10, acc_by_brightness_tercile (global y por clase × tercil), n_test,
    predictions_file + SHA-256 (un .npz con las 15,000 predicciones, para el
    inciso c) sin reentrenar).
  - Tiempos y fallas: mean_epoch_time_s, total_time_s, test_time_s, flags (regla
    de alto), failure (época del NaN y mensaje).
  - Calibración: además, las columnas de la tabla del notebook (val_acc_final,
    val_acc_ult5, val_acc_max, val_loss_final, val_loss_min, ep_val_loss_min,
    train_acc_final, gap_pp) y los valores de referencia.

  Los checkpoints van a checkpoints/, que ignoro en git (los *.pt ya están
  ignorados). Son unos 45 MB por ResNet, alrededor de 1.5 GB en total.

  ---

  5. Carga de datos en Windows

  El cuello de botella típico es un DataLoader con workers. En Windows los
  procesos se crean con spawn: cada worker vuelve a importar el código y recibe
  el dataset serializado. Además, decodificar el JPEG con PIL y redimensionar a
  224 en CPU, por muestra y en cada época, es lento. Lo evito así:

  1. Decodificar una sola vez. Las 27,000 imágenes van a un caché uint8 de unos
     332 MB.
  2. Todo en la GPU. Al iniciar cada corrida subo a la GPU solo las 20,000
     imágenes usadas, todavía a 64×64 uint8 (unos 245 MB de los 12 GB). Los
     lotes salen indexando en la GPU con una permutación sembrada con la semilla
     de la corrida. No hay workers, ni serialización, ni transferencias CPU→GPU
     por época.
  3. Preprocesar en la GPU por lote: float → aumento → resize a 224 →
     normalización. Nunca guardo copias a 224; una copia uint8 de 20,000
     imágenes a 224 ocuparía unos 3 GB.
  4. Aumento por muestra con las clases de torchvision.transforms.v2 sobre
     tensores en la GPU. Así son literalmente las transformaciones de la
     especificación, y sus parámetros salen del RNG global sembrado, de modo que
     la semilla controla los aumentos.
  5. Medirlo. Registro data_time_s frente al tiempo de cómputo por época, así el
     JSON muestra si la carga pesa o no.
  6. La calibración no cambia. Mantiene el DataLoader con num_workers=0 de la
     Tarea 6, porque la receta no se toca y MNIST es pequeño.

  ---

  6. Corridas y tiempo estimado en la RTX 5070

  Los tiempos son una estimación de orden de magnitud. El único dato medido en
  esta GPU es la calibración (0.73–0.82 s por época en el notebook ejecutado en
  CUDA). Para EuroSAT calculo de 2 a 4 s por época en el fine-tuning completo a
  224 (2,000 imágenes de train, más 2,000 de train en modo eval y 3,000 de
  validación). La primera corrida de la fase 3 sirve para medirlo, y te lo
  reporto antes de lanzar el resto.

  ┌─────────────────┬────────────────────────────────────────┬──────────────┐
  │      Fase       │                Corridas                │  Tiempo de   │
  │                 │                                        │ GPU estimado │
  ├─────────────────┼────────────────────────────────────────┼──────────────┤
  │ 1. Splits,      │ 0 entrenamientos (descarga de unos 90  │ menos de 5   │
  │ pruebas,        │ MB y decodificación)                   │ min          │
  │ cuadrícula      │                                        │              │
  ├─────────────────┼────────────────────────────────────────┼──────────────┤
  │ 2. Calibración  │                                        │ unos 5 min   │
  │ MNIST           │ 9 (3×3 × 40 épocas)                    │ (medido: 4.7 │
  │                 │                                        │  min)        │
  ├─────────────────┼────────────────────────────────────────┼──────────────┤
  │                 │ 15 de búsqueda (5 brazos × 3 LR,       │              │
  │ 3. Inciso a)    │ semilla 0) + 10 (5 brazos × semillas 1 │ 0.5–1.5 h    │
  │                 │  y 2) = 25; hasta +5 si alguna         │              │
  │                 │ cuadrícula se extiende                 │              │
  ├─────────────────┼────────────────────────────────────────┼──────────────┤
  │                 │ 4 aumentos × 2 brazos × 3 semillas =   │              │
  │ 4. Inciso b)    │ 24 (la línea base es la de a), no se   │ 0.5–1.5 h    │
  │                 │ repite)                                │              │
  ├─────────────────┼────────────────────────────────────────┼──────────────┤
  │ 4. Incisos c) y │ 0 (salen de las predicciones y         │ minutos      │
  │  d)             │ checkpoints guardados)                 │              │
  ├─────────────────┼────────────────────────────────────────┼──────────────┤
  │ 5. Revisión     │ 0                                      │ —            │
  ├─────────────────┼────────────────────────────────────────┼──────────────┤
  │ Total           │ 58 corridas (hasta 63)                 │ unas 1.5–3 h │
  └─────────────────┴────────────────────────────────────────┴──────────────┘

  Orden dentro de la fase 3: SimpleCNN y ResNet aleatoria; luego el brazo
  congelado (búsqueda y semillas 1 y 2); al final el parcial y el completo, que
  necesitan la cabeza congelada de su misma semilla.

  ---

  7. Ambigüedades y puntos para que decidas

  1. Valor y criterio de la calibración. Opciones:
     - (a) Comparar la misma celda (p=0.5, wd=1e-3) contra 96.77% con tolerancia
       de ±0.5.
     - (b) Comparar la mejor celda, sea cual sea, contra 96.77%.
     - (c) Exigir además que la mejor celda sea la misma.

     Recomiendo (a) y reportar las 9 celdas contra las dos ejecuciones (MPS y
     CUDA). No recomiendo (c): en las dos ejecuciones las tres celdas con p=0.5
     quedan dentro del ruido. También: ¿tomas el notebook en CUDA de HEAD como
     una segunda referencia, que ya da una diferencia de 0.15 en esa celda? ¿Y
     el plan B en la MacBook usaría torch 2.14.0, como en la corrida original?
  2. "fp32 en todo" frente a "banderas por defecto (TF32)". En PyTorch, por
     defecto las convoluciones de cuDNN usan TF32 en esta GPU, así que con los
     valores por defecto la afirmación "fp32 en todo" no es literalmente cierta.
     Recomiendo dejar los valores por defecto, como dice la especificación y
     como corrió la Tarea 6 en CUDA, registrarlos, y en el reporte decir "pesos
     y activaciones en fp32, convoluciones en TF32". La alternativa es
     desactivar TF32 para tener fp32 estricto, que es más lento.
  3. "Cambio relativo de la norma L2" en el inciso d). Puede ser ‖W_ft − W_pre‖
     / ‖W_pre‖ (cuánto se movieron los pesos) o (‖W_ft‖ − ‖W_pre‖) / ‖W_pre‖
     (cuánto cambió su tamaño). Dan cosas muy distintas: los pesos pueden rotar
     sin cambiar de norma. Tu predicción de que se vean "casi iguales"
     corresponde a la primera. Recomiendo la primera como métrica principal y
     reportar también la segunda.
  4. Estadísticas de normalización del brazo desde cero: ¿a 64×64 o después del
     resize a 224? El resize bilineal suaviza y baja un poco la desviación
     estándar. Recomiendo calcularlas a 224 y sin aumento, porque es lo que
     entra a la red.
  5. Corrida de semilla 0 y test. Propongo que la corrida de búsqueda con la LR
     elegida sea el resultado de semilla 0, sin repetirla, y que el test de esa
     corrida se evalúe solo después de elegir la LR. Las otras dos LR nunca
     tocan el test. ¿De acuerdo?
  6. Extensión de la cuadrícula. "Un paso" sería un factor de unos 3× en escala
     log: 1e-5 o 1e-3 en los fine-tunings, 1e-4 o 1e-2 desde cero, 3e-4 o 3e-2
     en el congelado. ¿Y si después de extender sigue en el extremo? Recomiendo
     extender una sola vez y documentarlo. Como es una corrección a la
     especificación, el script se detiene y espera tu aprobación.

  Riesgos para la interpretación (no los cambio, solo los instrumento):
  - El tope de 30 épocas puede subestimar el beneficio del aumento: en la Tarea
    6, el aumento geométrico tuvo su mínimo de val_loss en la época 27 de 40. El
    campo stopped_early dirá si alguna corrida llegó al tope.
  - En CUDA, la misma semilla no da números idénticos bit a bit. No puedo forzar
    el determinismo: AdaptiveAvgPool2d, que está en la SimpleCNN y en la
    ResNet, no tiene backward determinista en CUDA y
    use_deterministic_algorithms lanzaría error. Esto importa para la regla de
    "repetir con la misma semilla".
  - Al ampliar 64→224, cada filtro 3×3 de la SimpleCNN ve alrededor de 1 píxel
    original, y el pooling adaptativo 56→7 promedia bloques de 8×8. Es el costo
    aceptado en C2. El brazo desde cero podría quedar por debajo de lo que
    lograría a 64×64.
  - Detalle menor: el README menciona .docx y correcciones C1–C10, pero la
    especificación llega a C13.

  ---

  Qué necesito para empezar

  1. Que apruebes o corrijas este plan.
  2. Tus respuestas a los puntos 1–6.
  3. Permiso para hacer commits al cerrar cada fase. Las corridas finales exigen
     el árbol limpio para que el hash del commit en el JSON sea válido.

  Con eso empiezo la fase 1. Primero descargo EuroSAT desde la URL de
  torchvision, unos 90 MB.

> Apruebo el plan con estas correcciones y decisiones:

  Correcciones:
  A. Aumentos por muestra: transforms.v2 aplicado a un lote (B,3,H,W) usa los
  mismos parámetros para todo el lote. La especificación exige aumentos por
  muestra. Aplícalos por imagen (o con una solución equivalente) y agrega una
  prueba en test_preprocess.py que verifique que, dentro de un mismo lote, las
  muestras reciben flips, tonos y recortes distintos.
  B. MNIST va en data/mnist/, no en notebooks/data/, para que quede ignorado
  por git.
  C. Agrega /checkpoints/ al .gitignore.
  D. Usa docs/ProyectoColaboracionIA.pdf como nombre del documento del
  proyecto.

  Decisiones:
  1. Calibración: opción (a), misma celda contra 96.77% con tolerancia de 0.5,
  reportando las 9 celdas contra las dos ejecuciones (MPS y CUDA). El plan B en
  la MacBook usa el entorno de uv.lock; la diferencia de versión de torch se
  reporta como limitación.
  2. Banderas por defecto de PyTorch, registradas en cada corrida; en el
  reporte diré "pesos y activaciones en fp32, convoluciones en TF32".
  3. Métrica principal: ||W_ft - W_pre|| / ||W_pre||; reporta también (||W_ft||
  - ||W_pre||) / ||W_pre||.
  4. Estadísticas de normalización del brazo desde cero a 224 x 224 y sin
  aumento.
  5. De acuerdo: la corrida de búsqueda con la LR elegida es el resultado de
  semilla 0, y solo esa evalúa test.
  6. Extender una sola vez, un paso en escala log, deteniéndote a pedir mi
  aprobación. Si sigue en el extremo, se reporta como limitación sin extender
  más.

  Commits: no hagas commits ni push. Yo hago todos los commits. Al cerrar cada
  fase, dime qué archivos creaste o modificaste y un resumen de una línea por
  archivo, para que yo escriba el mensaje. Antes de lanzar corridas finales,
  avísame para que haga commit y el árbol quede limpio.

  Empieza la fase 1.

● Empiezo la fase 1. Primero reviso el entorno (uv, versiones de
  torch/torchvision y la implementación de EuroSAT en torchvision).

● PowerShell(uv --version; uv run python -c "import torch, torchvision, sklearn,
            numpy, yaml, PIL; print(torch.__version__, torchvision.__version__,
            numpy.__version__, sklea…)
  ⎿  uv 0.11.29 (901092ee1 2026-07-15 x86_64-pc-windows-msvc)
     2.11.0+cu128 0.26.0+cu128 2.5.4 1.9.1 13.0.0
     True NVIDIA GeForce RTX 5070
     … +72 lines (ctrl+o to expand)

● La descarga de torchvision verifica el MD5 del zip. Descargo EuroSAT a data/
  (ignorado por git).

● PowerShell(uv run python -c "from torchvision.datasets import EuroSAT; ds =
            EuroSAT('data', download=True); import collections; print(len(ds));
            print(ds.class_to_idx); pri…)
  ⎿   99%|█████████▊| 93.0M/94.3M [00:04<00:00, 29.1MB/s]
     100%|██████████| 94.3M/94.3M [00:04<00:00, 20.6MB/s]
     27000
     … +5 lines (ctrl+o to expand)
  ⎿  (timeout 10m)

● EuroSAT está confirmado con 27.000 imágenes, 2.000 de Pasture y el orden de
  clases esperado. Ahora escribo los módulos de la fase 1. · summary

● Write(src\eurosat_tl\repro.py)
  ⎿  Wrote 108 lines to src\eurosat_tl\repro.py
      1 """Reproducibilidad y trazabilidad: semillas, dispositivo explíci
        to, entorno y hashes."""
      2 from __future__ import annotations
      3
      4 import hashlib
      5 import platform
      6 import random
      7 import subprocess
      8 import sys
      9 from pathlib import Path
     … +99 lines (ctrl+o to expand)

● Write(src\eurosat_tl\splits.py)
  ⎿  Wrote 149 lines to src\eurosat_tl\splits.py
       1 """Splits estratificados de EuroSAT: 200/300/1,500 por clase, se
         milla 0, guardados en splits.json.
       2
       3 splits.json se genera UNA vez (scripts/make_splits.py). Todo el
         código lee los splits
       4 con load_splits(); ningún otro módulo divide los datos.
       5 """
       6 from __future__ import annotations
       7
       8 import hashlib
     … +141 lines (ctrl+o to expand)

● Write(src\eurosat_tl\data.py)
  ⎿  Wrote 86 lines to src\eurosat_tl\data.py
       1 """EuroSAT RGB: descarga con torchvision y caché uint8 decodific
         ado una sola vez.
       2
       3 El caché (data/eurosat_cache/) guarda las 27,000 imágenes como u
         int8 [N,3,64,64]
       4 en el orden de torchvision.datasets.EuroSAT, más etiquetas y met
         adatos. Así ninguna
       5 corrida vuelve a decodificar JPEG ni usa workers de DataLoader (
         spawn en Windows).
       6 """
     … +80 lines (ctrl+o to expand)

● Write(src\eurosat_tl\preprocess.py)  ⎿  Wrote 104 lines to src\eurosat_tl\preprocess.py
       1 """Preprocesamiento común a los cinco brazos.
       2
       3 Camino de evaluación (val/test):  uint8 64x64 -> [0,1] -> resize
          224 bilineal -> normalizar.
       4 Camino de entrenamiento:           uint8 64x64 -> [0,1] -> aumen
         to POR MUESTRA (opcional)
       5                                    -> resize 224 bilineal -> nor
         malizar.
       6 El resize va siempre después del aumento. eval_input no acepta a
         umento por diseño.
     … +98 lines (ctrl+o to expand)

● Write(src\eurosat_tl\augment.py)
  ⎿  Wrote 85 lines to src\eurosat_tl\augment.py
       1 """Aumentos del inciso b), aplicados POR MUESTRA.
       2
       3 Las transformaciones de torchvision.transforms.v2 aplicadas a un
          tensor (B,3,H,W) usan los
       4 mismos parámetros aleatorios para todo el lote. Por eso PerSampl
         eAugment recorre el lote y
       5 aplica la transformación a cada imagen (3,H,W) por separado: cad
         a una recibe su propio
       6 flip, rotación, tono o recorte. Los parámetros salen del RNG glo
         bal de torch, que fija
     … +79 lines (ctrl+o to expand)

● Ahora los dos scripts de la fase 1.

● Write(scripts\make_splits.py)
  ⎿  Wrote 55 lines to scripts\make_splits.py
      1 """Genera splits/splits.json una sola vez; si ya existe, solo lo
        verifica.
      2
      3 Uso:  uv run python scripts/make_splits.py
      4 """
      5 from __future__ import annotations
      6
      7 import sys
      8
      9 import numpy as np
     … +46 lines (ctrl+o to expand)

● Write(scripts\aug_grid.py)
  ⎿  Wrote 97 lines to scripts\aug_grid.py
       1 """Cuadrícula visual de aumentos (sección 4.d de la especificaci
         ón).
       2
       3 Por clase (una fila): la imagen original y, para cada uno de los
          4 aumentos, dos
       4 realizaciones aleatorias de esa misma imagen, a 224x224 tal como
          las ve la red (antes de
       5 normalizar). Las imágenes son la primera imagen de train de cada
          clase.
       6
     … +91 lines (ctrl+o to expand)

● Ahora las pruebas: test_splits.py, test_leakage.py y test_preprocess.py, más
  un conftest.py con los fixtures que dependen de los datos reales.

● Write(tests\conftest.py)
  ⎿  Wrote 29 lines to tests\conftest.py
       1 import numpy as np
       2 import pytest
       3
       4 from eurosat_tl.data import cache_exists, load_eurosat
       5 from eurosat_tl.splits import SPLITS_PATH
       6
       7
       8 @pytest.fixture(scope="session")
       9 def eurosat():
      10     """Datos reales (caché uint8). Las pruebas que lo usan se sa
     … +20 lines (ctrl+o to expand)

● Write(tests\test_splits.py)
  ⎿  Wrote 87 lines to tests\test_splits.py
       1 """Splits: disjuntos, 200/300/1,500 por clase, deterministas y a
         tados al checksum de etiquetas."""
       2 import copy
       3 import json
       4
       5 import numpy as np
       6 import pytest
       7
       8 from conftest import synthetic_labels
       9 from eurosat_tl.splits import (PER_CLASS, SPLIT_NAMES, SPLITS_PA
     … +79 lines (~3 KB) (ctrl+o to expand)

● Write(tests\test_leakage.py)
  ⎿  Wrote 80 lines to tests\test_leakage.py
       1 """Fuga de datos: nada de val/test entra en las estadísticas, lo
         s umbrales o el camino de evaluación."""
       2 import re
       3
       4 import numpy as np
       5 import torch
       6
       7 from eurosat_tl.preprocess import (assign_tercile, channel_stats
         , eval_input, luminance,
       8                                    resize_to_model, tercile_thre
     … +73 lines (~3 KB) (ctrl+o to expand)

● Write(tests\test_preprocess.py)
  ⎿  Wrote 186 lines to tests\test_preprocess.py
       1 """Preprocesamiento y aumentos: 224x224, orden aumento -> resize
         , y aumentos POR MUESTRA."""
       2 import numpy as np
       3 import pytest
       4 import torch
       5 from torchvision.transforms import v2
       6
       7 from eurosat_tl import augment as A
       8 from eurosat_tl.augment import AUG_CONDITIONS, PerSampleAugment,
          RandomSwapRB, build_transform
     … +178 lines (ctrl+o to expand)

● Agrego /checkpoints/ al .gitignore (corrección C).

  Read 1 file (ctrl+o to expand)

● Update(.gitignore)
  ⎿  Added 1 line
       5  .pytest_cache/
       6  /data/
       7  /runs/
       8 +/checkpoints/                                                  
       9  *.pt
      10  *.pth
      11  *.ckpt

● PowerShell(uv run python -c "import eurosat_tl, sys;
            print(eurosat_tl.__file__)"; Measure-Command { uv run python
            scripts/make_splits.py | Out-Host } | Select-Object Total…)
  ⎿  C:\Users\Oscar David\Documents\Maestría_local\Cuarto_trimestre\Aprendi
     zaje_profundo\eurosat-transfer-learning\src\eurosat_tl\__init__.py
     Dataset: 27000 imágenes, 10 clases
     … +27 lines (ctrl+o to expand)
  ⎿  (timeout 10m)

● splits.json quedó generado y verificado, y no hay duplicados por contenido de
  píxeles. Corro las pruebas y la cuadrícula.

● PowerShell(uv run pytest -q 2>&1 | Select-Object -Last 25; uv run python
            scripts/aug_grid.py)
  ⎿  ......................................
        [100%]
     38 passed in 2.26s
     … +13 lines (ctrl+o to expand)
  ⎿  (timeout 10m)

● Pasan las 38 pruebas sin skips, incluidas las que usan los datos reales.
  Corrijo el aviso de arreglo no escribible (viene de leer el caché con memmap)
  y reviso la figura.

● Update(scripts\aug_grid.py)
  ⎿  Added 1 line, removed 1 line
      52      for c in range(len(class_to_idx)):
      53          i = int(train[labels[train] == c][0])
      54          chosen.append(i)
      55 -        x = to_float01(torch.from_numpy(np.ascontiguousarray(im
         -ages[i:i + 1])))                                               
      55 +        x = to_float01(torch.from_numpy(np.array(images[i:i + 1
         +])))  # copia: el caché es memmap de solo lectura              
      56          panels = [("original", resize_to_model(x)[0])]
      57          for cond in conditions:
      58              aug = PerSampleAugment(cond)

● PowerShell(uv run python scripts/aug_grid.py; git status --short)
  ⎿  Guardado C:\Users\Oscar David\Documents\Maestría_local\Cuarto_trimestr
     e\Aprendizaje_profundo\eurosat-transfer-learning\results\figures\aug_g
     rid.png
     … +18 lines (ctrl+o to expand)

  Read 1 file (ctrl+o to expand)

● La fase 1 está lista. splits.json quedó generado y verificado, pasan las 38
  pruebas y la cuadrícula de aumentos está en results/figures/aug_grid.png. No
  hice commits.

  Verificación

  - Dataset: 27,000 imágenes y 10 clases, con Pasture en exactamente 2,000. La
    descarga de torchvision verifica el MD5 del zip.
  - Splits: las intersecciones dan 0/0/0, cada clase tiene 200/300/1,500 y los
    totales son 2,000/3,000/15,000, con 7,000 imágenes sin usar.
    - Checksum de etiquetas: cc3cc058…65b4e7
    - SHA-256 de splits.json: 1bb91778…94de
  - Sin duplicados: no hay imágenes con píxeles idénticos ni entre splits ni
    dentro de un mismo split. Esto va más allá de revisar que los índices no se
    crucen.
  - Pruebas: pasan 38 de 38 y ninguna se saltó, así que las que usan los datos
    reales sí corrieron. Dos de ellas confirman puntos clave:
    - Corrección A, aumentos por muestra. Hay una prueba de control que muestra
      el problema que señalaste: v2.ColorJitter aplicado a un lote de 64
      imágenes idénticas da 64 salidas iguales. En cambio, PerSampleAugment
      aplica la transformación imagen por imagen. Con ese mismo lote, cada
      salida coincide con una de las 8 simetrías del cuadrado y aparecen al
      menos 6 distintas. En el intercambio R/B salen tanto imágenes
      intercambiadas como sin intercambiar, y el tono y el recorte dan 64
      salidas distintas.
    - El aumento va antes del resize. Una prueba aplica el cambio de tono a
      64×64 y luego redimensiona, y verifica que el resultado no es igual a
      hacerlo en el orden inverso.

  La cuadrícula, antes de que la anotes

  No clasifiqué los aumentos; eso te toca a ti. Elegí una interpretación de la
  especificación: cada fila usa una sola imagen original, y cada aumento aparece
  con dos realizaciones aleatorias de esa misma imagen. Si querías dos imágenes
  distintas por clase, lo cambio. Cuatro cosas se explican por cómo funcionan
  los aumentos y no son errores:

  - Highway, flips y rotaciones: las dos realizaciones se ven iguales a la
    original. Una diagonal no cambia con la rotación de 180° ni con el flip
    sobre esa diagonal, y la prueba de las 8 simetrías pasa.
  - SeaLake: los flips no se notan porque la imagen es casi uniforme.
  - Intercambio R/B con p=0.5: varias celdas muestran la imagen sin
    intercambiar, por ejemplo AnnualCrop #2 y Highway #1. Es lo esperado con esa
    probabilidad.
  - Recorte: se ve muy borroso. Un recorte de 5 a 15% del área mide unos 14 a 25
    píxeles de lado, y se amplía a 224.

  La plantilla verification/aug_grid_clasificacion.md ya tiene los índices de
  las imágenes. La especificación pide anotarla antes de entrenar, así que puede
  esperar al inicio de la fase 3; la fase 2 no entrena con EuroSAT.

  Archivos creados o modificados

  Archivo: .gitignore
  Resumen: Agrega /checkpoints/.
  ────────────────────────────────────────
  Archivo: src/eurosat_tl/repro.py
  Resumen: Semillas como en la Tarea 6, --device explícito sin fallback,
    registro de banderas TF32/cuDNN, commit de git y SHA-256.
  ────────────────────────────────────────
  Archivo: src/eurosat_tl/splits.py
  Resumen: Genera y verifica los splits 200/300/1,500, guarda splits.json con
    LF sin sobreescribirlo, load_splits como única entrada, y detecta
    duplicados por píxeles.
  ────────────────────────────────────────
  Archivo: src/eurosat_tl/data.py
  Resumen: Descarga EuroSAT con torchvision y guarda un caché uint8 de 64×64
    decodificado una sola vez en data/eurosat_cache/, que git ignora.
  ────────────────────────────────────────
  Archivo: src/eurosat_tl/preprocess.py
  Resumen: Entrada al modelo común a todos los brazos (aumento, luego resize a
    224 bilineal, luego normalización); estadísticas solo de train a 224;
    luminancia y terciles con umbrales de train.
  ────────────────────────────────────────
  Archivo: src/eurosat_tl/augment.py
  Resumen: Los 4 aumentos con los parámetros de la especificación, aplicados
    por muestra con PerSampleAugment.
  ────────────────────────────────────────
  Archivo: scripts/make_splits.py
  Resumen: Crea splits.json o, si ya existe, solo lo verifica e imprime el
    reporte de conteos, intersecciones, checksum y duplicados.
  ────────────────────────────────────────
  Archivo: scripts/aug_grid.py
  Resumen: Genera la cuadrícula de aumentos y la plantilla de anotación, sin
    sobreescribir la plantilla si ya existe.
  ────────────────────────────────────────
  Archivo: splits/splits.json
  Resumen: Splits de semilla 0, SHA-256
    1bb917782a8108f586c9f8e71bd636836f038eabcda8220c9143ce80eed594de.
  ────────────────────────────────────────
  Archivo: results/figures/aug_grid.png
  Resumen: Cuadrícula de 10 clases × (original + 4 aumentos × 2
    realizaciones), semilla 0.
  ────────────────────────────────────────
  Archivo: verification/aug_grid_clasificacion.md
  Resumen: Plantilla para que anotes qué aumentos preservan o rompen la
    etiqueta.
  ────────────────────────────────────────
  Archivo: tests/conftest.py
  Resumen: Fixtures de los datos reales, que se saltan si no existe el caché.
  ────────────────────────────────────────
  Archivo: tests/test_splits.py
  Resumen: Conteos, intersecciones, determinismo, detección de etiquetas
    reordenadas, sin sobreescritura y LF, y regeneración del splits.json real
    idéntica byte a byte.
  ────────────────────────────────────────
  Archivo: tests/test_leakage.py
  Resumen: Estadísticas y umbrales calculados solo con train, evaluación
    determinista y sin aumento, ninguna división de datos fuera de splits.py,
    y sin duplicados entre splits.
  ────────────────────────────────────────
  Archivo: tests/test_preprocess.py
  Resumen: 224×224 con cada aumento y cada normalización, aumento antes del
    resize, aumentos por muestra con su prueba de control, parámetros de la
    especificación y definición del brillo.

  Un cambio respecto al plan: configs/eurosat.yaml no se crea en esta fase. Los
  parámetros de los aumentos viven solo en augment.py, para tener una sola
  fuente. El archivo YAML con los brazos llega en la fase 3.

  Cuando hagas el commit y apruebes, empiezo la fase 2, la calibración en MNIST
  con los datos en data/mnist/.

> Revisé la fase 1. Antes de cerrarla, cambia la cuadrícula de aumentos: usa
  dos imágenes distintas por clase (elegidas de train con la semilla 0), cada
  una con su original y una realización de cada uno de los 4 aumentos. Con una
  sola imagen, casos como la diagonal de Highway no permiten juzgar si los
  aumentos preservan la etiqueta. Como aug_grid.py no sobreescribe la plantilla
  de anotación si ya existe, regenérala tú también con los índices de las
  imágenes nuevas (la plantilla actual todavía está vacía). Corre el script,
  dime qué archivos cambiaste y no hagas commit.

● Primero confirmo que la plantilla actual sigue vacía antes de reemplazarla.

  Read 1 file (ctrl+o to expand)

● La plantilla está vacía, así que la reemplazo. Voy a reescribir el script para
  tomar 2 imágenes de train por clase, con semilla fija, y aplicar a cada una
  su original y una variante de cada aumento. · summary

● Write(scripts\aug_grid.py)
  ⎿  Added 55 lines, removed 29 lines
       1  """Cuadrícula visual de aumentos (sección 4.d de la especificac
          ión).
       2 
       3 -Por clase (una fila): la imagen original y, para cada uno de lo
         -s 4 aumentos, dos                                              
       4 -realizaciones aleatorias de esa misma imagen, a 224x224 tal com
         -o las ve la red (antes de                                      
       5 -normalizar). Las imágenes son la primera imagen de train de cad
         -a clase.                                                       
       3 +Por clase (una fila): dos imágenes distintas de train, elegidas
         + con la semilla 0. Cada una                                    
       4 +aparece con su original y una realización de cada uno de los 4 
         +aumentos, a 224x224 tal                                        
       5 +como las ve la red (antes de normalizar). Columnas: A original,
         + A x 4 aumentos,                                               
       6 +B original, B x 4 aumentos.                                    
       7 
       8  Uso:  uv run python scripts/aug_grid.py
       9  Salida: results/figures/aug_grid.png y la plantilla verificatio
          n/aug_grid_clasificacion.md
       9 -(la plantilla no se sobreescribe si ya existe).                
      10 +(la plantilla no se sobreescribe si ya existe, para no borrar a
         +notaciones).                                                   
      11  """
      12  from __future__ import annotations
      13 
     ...
      27  from eurosat_tl.splits import load_splits
      28 
      29  SEED = 0
      29 -N_DRAWS = 2                                                    
      30 +N_IMAGES_PER_CLASS = 2                                         
      31  OUT_PNG = REPO_ROOT / "results" / "figures" / "aug_grid.png"
      32  TEMPLATE = REPO_ROOT / "verification" / "aug_grid_clasificacion
          .md"
      33 
     ...
       39  }
       40 
       41 
       42 +def choose_images(labels: np.ndarray, train: np.ndarray, n_cla
          +sses: int) -> dict[int, list[int]]:                           
       43 +    """Dos imágenes distintas de train por clase, sin reemplaz
          +o, con np.random.default_rng(0)."""                           
       44 +    rng = np.random.default_rng(SEED)                         
       45 +    chosen = {}                                               
       46 +    for c in range(n_classes):                                
       47 +        pool = np.sort(train[labels[train] == c])             
       48 +        chosen[c] = sorted(int(i) for i in rng.choice(pool, si
          +ze=N_IMAGES_PER_CLASS, replace=False))                        
       49 +    return chosen                                             
       50 +                                                              
       51 +                                                              
       52  def main() -> int:
       53      images, labels, class_to_idx, _ = load_eurosat()
       54      splits, _ = load_splits(labels=labels)
       55      train = np.asarray(splits["indices"]["train"])
       56      idx_to_class = {v: k for k, v in class_to_idx.items()}
       57 +    n_classes = len(class_to_idx)                             
       58      conditions = [c for c in AUG_CONDITIONS if c != "none"]
       59 +    chosen = choose_images(labels, train, n_classes)          
       60 
       61      set_seed(SEED)
       49 -    n_cols = 1 + N_DRAWS * len(conditions)                    
       50 -    fig, axes = plt.subplots(len(class_to_idx), n_cols, figsiz
          -e=(1.6 * n_cols, 1.7 * len(class_to_idx)))                    
       51 -    chosen = []                                               
       52 -    for c in range(len(class_to_idx)):                        
       53 -        i = int(train[labels[train] == c][0])                 
       54 -        chosen.append(i)                                      
       55 -        x = to_float01(torch.from_numpy(np.array(images[i:i + 
          -1])))  # copia: el caché es memmap de solo lectura            
       56 -        panels = [("original", resize_to_model(x)[0])]        
       62 +    per_image = 1 + len(conditions)                           
       63 +    n_cols = N_IMAGES_PER_CLASS * per_image                   
       64 +    fig, axes = plt.subplots(n_classes, n_cols, figsize=(1.6 *
          + n_cols, 1.75 * n_classes))                                   
       65 +    for c in range(n_classes):                                
       66 +        ids = chosen[c]                                       
       67 +        # copia: el caché es memmap de solo lectura           
       68 +        x = to_float01(torch.from_numpy(np.array(images[ids]))
          +)  # (2,3,64,64)                                              
       69 +        # Cada aumento se aplica al lote de las dos imágenes; 
          +cada muestra recibe sus propios parámetros.                   
       70 +        columns = {"original": resize_to_model(x)}            
       71          for cond in conditions:
       58 -            aug = PerSampleAugment(cond)                      
       59 -            # Las dos realizaciones van en un mismo lote: cada
          - muestra recibe sus propios parámetros.                       
       60 -            out = aug(x.repeat(N_DRAWS, 1, 1, 1))             
       61 -            panels += [(f"{LABELS_ES[cond]} #{k + 1}", out[k])
          - for k in range(N_DRAWS)]                                     
       62 -        for j, (title, img) in enumerate(panels):             
       63 -            ax = axes[c, j]                                   
       64 -            ax.imshow(img.permute(1, 2, 0).clamp(0, 1).numpy()
          -)                                                             
       65 -            ax.set_xticks([]); ax.set_yticks([])              
       66 -            if c == 0:                                        
       67 -                ax.set_title(title, fontsize=7)               
       68 -            if j == 0:                                        
       69 -                ax.set_ylabel(f"{idx_to_class[c]}\n(idx {i})",
          - fontsize=7)                                                  
       70 -    fig.suptitle("Cuadrícula de aumentos (por muestra, semilla
          - 0) — primera imagen de train por clase", fontsize=10)        
       72 +            columns[cond] = PerSampleAugment(cond)(x)         
       73 +        for k, img_idx in enumerate(ids):                     
       74 +            tag = "AB"[k]                                     
       75 +            for j, (name, batch) in enumerate(columns.items())
          +:                                                             
       76 +                ax = axes[c, k * per_image + j]               
       77 +                ax.imshow(batch[k].permute(1, 2, 0).clamp(0, 1
          +).numpy())                                                    
       78 +                ax.set_xticks([]); ax.set_yticks([])          
       79 +                if j == 0:                                    
       80 +                    for side in ax.spines.values():           
       81 +                        side.set_edgecolor("crimson"); side.se
          +t_linewidth(1.5)                                              
       82 +                if c == 0:                                    
       83 +                    label = "original" if name == "original" e
          +lse LABELS_ES[name]                                           
       84 +                    ax.set_title(f"{tag}: {label}", fontsize=7
          +)                                                             
       85 +                if j == 0 and k == 0:                         
       86 +                    ax.set_ylabel(f"{idx_to_class[c]}\nA={ids[
          +0]}  B={ids[1]}", fontsize=7)                                 
       87 +    fig.suptitle("Cuadrícula de aumentos (por muestra, semilla
          + 0) — dos imágenes de train por clase "                       
       88 +                 "(A y B), cada una con su original y una real
          +ización de cada aumento", fontsize=10)                        
       89      fig.tight_layout()
       90      OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
       91      fig.savefig(OUT_PNG, dpi=130)
       92      print(f"Guardado {OUT_PNG}")
       93 +    for c in range(n_classes):                                
       94 +        print(f"  {idx_to_class[c]:<22} A={chosen[c][0]:>5}  B
          +={chosen[c][1]:>5}")                                          
       95 
       96      if not TEMPLATE.exists():
       97          TEMPLATE.parent.mkdir(parents=True, exist_ok=True)
       78 -        rows = "\n".join(f"| {LABELS_ES[c]} | | |" for c in co
          -nditions)                                                     
       98 +        image_rows = "\n".join(f"| {idx_to_class[c]} | {chosen
          +[c][0]} | {chosen[c][1]} |"                                   
       99 +                               for c in range(n_classes))     
      100 +        aug_rows = "\n".join(f"| {LABELS_ES[c]} | | |" for c i
          +n conditions)                                                 
      101          text = (
      102              "# Clasificación de los aumentos antes de entrenar
           \n\n"
      103              "Figura: `results/figures/aug_grid.png` (generada 
           con `scripts/aug_grid.py`, semilla 0).\n"
       82 -            f"Imágenes (índice del dataset, primera de train p
          -or clase): {chosen}\n\n"                                      
      104 +            "Dos imágenes de train por clase, elegidas con `np
          +.random.default_rng(0)` sin reemplazo;\n"                     
      105 +            "cada una con su original y una realización de cad
          +a aumento (aplicado por muestra).\n\n"                        
      106 +            "| Clase | Imagen A (índice del dataset) | Imagen 
          +B (índice del dataset) |\n"                                   
      107 +            "|---|---|---|\n"                                 
      108 +            f"{image_rows}\n\n"                               
      109              "Fecha de la anotación: \n\n"
      110              "| Aumento | ¿Preserva o rompe la etiqueta? | Obse
           rvaciones (clases afectadas) |\n"
      111              "|---|---|---|\n"
       86 -            f"{rows}\n"                                       
      112 +            f"{aug_rows}\n"                                   
      113          )
      114          with open(TEMPLATE, "w", encoding="utf-8", newline="\n
           ") as f:
      115              f.write(text)

● PowerShell(Remove-Item verification\aug_grid_clasificacion.md -Confirm:$false;
            uv run python scripts/aug_grid.py; uv run pytest -q 2>&1 |
            Select-Object -Last 2; git status…)  ⎿  Guardado C:\Users\Oscar David\Documents\Maestría_local\Cuarto_trimestr
     e\Aprendizaje_profundo\eurosat-transfer-learning\results\figures\aug_g
     rid.png
     … +26 lines (ctrl+o to expand)
  ⎿  (timeout 5m)

  Read 1 file (ctrl+o to expand)

● Antes de entregar la figura, verifico numéricamente los parámetros de cada
  celda, porque Highway A y B parecen iguales a su original y algunas celdas del
  intercambio R/B no se ven cambiadas. Después reviso esas celdas. · summary

● PowerShell($s = @'
            import sys; sys.stdout.reconfigure(encoding="utf-8")…)
  ⎿  AnnualCrop             A  flip_rot=hflip+rot90  swapRB=True
     AnnualCrop             B  flip_rot=id+rot90     swapRB=False
     Forest                 A  flip_rot=hflip+rot90  swapRB=True
     … +17 lines (ctrl+o to expand)

● La cuadrícula ya usa dos imágenes distintas de train por clase, elegidas con
  la semilla 0, y la plantilla está regenerada con los índices nuevos. Pero en
  esta realización Highway todavía no sirve para juzgar los flips. No hice
  commit.

  Qué parámetro recibió cada celda

  Reconstruí los parámetros de cada celda con la misma semilla:

  - Las dos imágenes de Highway, A (10571) y B (10993), salieron sin flip ni
    rotación. Cada aumento elige 1 de 8 simetrías, así que esto pasa con
    probabilidad de 1/64. Por eso esas dos celdas se ven iguales a su original,
    y la razón no es la diagonal.
  - Las otras 18 celdas sí recibieron una simetría distinta de la original. Por
    ejemplo, River A tiene un flip horizontal e Industrial B una rotación de
    180° con flip.
  - En el intercambio R/B, 7 de las 20 celdas salieron sin intercambiar, como es
    esperable con p = 0.5: AnnualCrop B, Forest B, HerbaceousVegetation A,
    Highway A, Residential B y las dos de SeaLake. Esas 7 celdas no dicen nada
    sobre el aumento R/B.
  - El tono y el recorte salieron distintos en las 20 celdas.

  Pasan las 38 pruebas.

  Para juzgar Highway

  Hay dos opciones; dime si quieres alguna:

  1. Poner en el título de cada celda el parámetro sorteado, por ejemplo "rot.
     90° + flip H" o "R/B: no". La figura sigue siendo honesta y anotas sabiendo
     qué se aplicó. Esto lo recomiendo en cualquier caso.
  2. Cambiar la semilla solo de la figura. No lo hice porque pediste la
     semilla 0. Forzar que no salga la identidad tampoco lo hice, porque la
     figura ya no mostraría la distribución real del aumento.

  Archivos que cambiaron

  Archivo: scripts/aug_grid.py
  Resumen: Dos imágenes de train por clase (sin reemplazo, default_rng(0)),
    cada una con su original y una realización de cada aumento; los aumentos
    se aplican por muestra al lote de las dos.
  ────────────────────────────────────────
  Archivo: results/figures/aug_grid.png
  Resumen: Regenerada: 10 filas × 10 columnas, con A (original + 4 aumentos) y
    B (original + 4 aumentos).
  ────────────────────────────────────────
  Archivo: verification/aug_grid_clasificacion.md
  Resumen: Regenerada con la tabla de índices A y B por clase; la anterior
    estaba vacía.

  Los índices nuevos (A / B):

  ┌──────────────────────┬───────┬───────┐
  │        Clase         │   A   │   B   │
  ├──────────────────────┼───────┼───────┤
  │ AnnualCrop           │ 1779  │ 2344  │
  ├──────────────────────┼───────┼───────┤
  │ Forest               │ 3765  │ 3943  │
  ├──────────────────────┼───────┼───────┤
  │ HerbaceousVegetation │ 6066  │ 6276  │
  ├──────────────────────┼───────┼───────┤
  │ Highway              │ 10571 │ 10993 │
  ├──────────────────────┼───────┼───────┤
  │ Industrial           │ 12698 │ 13000 │
  ├──────────────────────┼───────┼───────┤
  │ Pasture              │ 15180 │ 15383 │
  ├──────────────────────┼───────┼───────┤
  │ PermanentCrop        │ 17409 │ 18303 │
  ├──────────────────────┼───────┼───────┤
  │ Residential          │ 20407 │ 20929 │
  ├──────────────────────┼───────┼───────┤
  │ River                │ 22514 │ 23632 │
  ├──────────────────────┼───────┼───────┤
  │ SeaLake              │ 24160 │ 26105 │
  └──────────────────────┴───────┴───────┘

  Los tres archivos siguen sin rastrear en git, así que la lista completa de la
  fase 1 que te pasé antes no cambia; solo se modificó el contenido de estos
  tres.

> Bien hecho al no cambiar la semilla. Haz dos cosas:
  1. En aug_grid.png, pon en el título de cada celda el parámetro sorteado (por
  ejemplo "rot. 90° + flip H", "R/B: sí/no", el desplazamiento de tono y el
  área del recorte).
  2. Crea una figura aparte, results/figures/aug_grid_d4.png: para las mismas
  dos imágenes por clase (A y B), las 8 simetrías del cuadrado de forma
  determinista, cada una con su nombre. Es para juzgar si flips y rotaciones
  preservan la etiqueta sin depender del sorteo.
     Agrega en la plantilla de anotación una sección para esa figura. No hagas
  commit; dime qué archivos cambiaste.

● Primero confirmo en el código de torchvision 0.26 cómo sortean sus parámetros
  ColorJitter, RandomResizedCrop y los flips. Quiero que la figura registre
  exactamente lo que hace el camino de entrenamiento, sin reimplementar el
  sorteo aparte.

● PowerShell(uv run python -c "import inspect; from torchvision.transforms.v2
            import _transform as t, _geometry as g, _color as c;
            print(inspect.getsource(t.Transform.forwar…)
  ⎿      def forward(self, *inputs: Any) -> Any:
             """Do not override this! Use ``transform()`` instead."""
             flat_inputs, spec = tree_flatten(inputs if len(inputs) > 1 els
     … +76 lines (ctrl+o to expand)

● El forward es equivalente a make_params más transform, y rot90 con k=1 rota en
  sentido antihorario. Voy a exponer un único camino, apply_with_params, y
  definir las 8 simetrías con nombre en el módulo de flips y rotación. · summary

● Write(src\eurosat_tl\augment.py)
  ⎿  Added 75 lines, removed 11 lines
       8 
       9  Todo se aplica sobre la imagen 64x64 en [0,1]; el resize a 224
          va después (el recorte
      10  hace su propio reescalado a 224, como RandomResizedCrop de la e
          specificación).
      11 +                                                               
      12 +apply_with_params() devuelve además los parámetros sorteados po
         +r imagen; __call__ (el que                                     
      13 +usa el entrenamiento) es exactamente el mismo camino descartand
         +o los parámetros.                                              
      14  """
      15  from __future__ import annotations
      16 
      17 +from typing import Callable                                    
      18 +                                                               
      19  import torch
      20  from torch import nn
      21  from torchvision.transforms import InterpolationMode
     ...
      32  CROP_SCALE = (0.05, 0.15)
      33  CROP_RATIO = (3 / 4, 4 / 3)
      34 
      35 +# Las 8 simetrías del cuadrado (grupo diédrico D4) sobre tensor
         +es (..., H, W).                                                
      36 +# torch.rot90 con k=1 y dims=(-2,-1) gira en sentido antihorari
         +o.                                                             
      37 +D4_ELEMENTS: list[tuple[str, Callable[[torch.Tensor], torch.Ten
         +sor]]] = [                                                     
      38 +    ("identidad", lambda x: x),                                
      39 +    ("rot. 90° antihorario", lambda x: torch.rot90(x, 1, dims=(
         +-2, -1))),                                                     
      40 +    ("rot. 180°", lambda x: torch.rot90(x, 2, dims=(-2, -1))), 
      41 +    ("rot. 270° antihorario", lambda x: torch.rot90(x, 3, dims=
         +(-2, -1))),                                                    
      42 +    ("flip H (espejo izq.-der.)", lambda x: torch.flip(x, dims=
         +(-1,))),                                                       
      43 +    ("flip V (espejo arriba-abajo)", lambda x: torch.flip(x, di
         +ms=(-2,))),                                                    
      44 +    ("transpuesta (diagonal principal)", lambda x: x.transpose(
         +-2, -1)),                                                      
      45 +    ("antitranspuesta (diagonal secundaria)", lambda x: torch.f
         +lip(x.transpose(-2, -1), dims=(-2, -1))),                      
      46 +]                                                              
      47 
      31 -class RandomRot90(nn.Module):                                  
      32 -    """Rotación de 0, 90, 180 o 270 grados elegida al azar (exa
         -cta, sin interpolar)."""                                       
      48 
      34 -    def forward(self, x: torch.Tensor) -> torch.Tensor:        
      49 +def flip_rot(x: torch.Tensor, hflip: bool, vflip: bool, k: int)
         + -> torch.Tensor:                                              
      50 +    """Mismo orden que el aumento: flip H, después flip V, desp
         +ués rotación k*90° antihoraria."""                             
      51 +    if hflip:                                                  
      52 +        x = torch.flip(x, dims=(-1,))                          
      53 +    if vflip:                                                  
      54 +        x = torch.flip(x, dims=(-2,))                          
      55 +    return torch.rot90(x, k, dims=(-2, -1))                    
      56 +                                                               
      57 +                                                               
      58 +def d4_name(hflip: bool, vflip: bool, k: int) -> str:          
      59 +    """Simetría neta (uno de los 8 elementos de D4) que resulta
         + de componer los sorteos."""                                   
      60 +    probe = torch.arange(9).view(3, 3)                         
      61 +    target = flip_rot(probe, hflip, vflip, k)                  
      62 +    for name, fn in D4_ELEMENTS:                               
      63 +        if torch.equal(fn(probe), target):                     
      64 +            return name                                        
      65 +    raise AssertionError("La composición no es un elemento de D
         +4")                                                            
      66 +                                                               
      67 +                                                               
      68 +class RandomFlipRot90(nn.Module):                              
      69 +    """Flip horizontal (p), flip vertical (p) y rotación de 0/9
         +0/180/270° al azar.                                            
      70 +                                                               
      71 +    Consume el RNG igual que v2.RandomHorizontalFlip, v2.Random
         +VerticalFlip (un torch.rand(1)                                 
      72 +    cada uno; se aplica si es < p) y una rotación con torch.ran
         +dint(0, 4)."""                                                 
      73 +                                                               
      74 +    def __init__(self, p: float = FLIP_P):                     
      75 +        super().__init__()                                     
      76 +        self.p = p                                             
      77 +                                                               
      78 +    def sample_and_apply(self, x: torch.Tensor) -> tuple[torch.
         +Tensor, dict]:                                                 
      79 +        hflip = bool(torch.rand(1).item() < self.p)            
      80 +        vflip = bool(torch.rand(1).item() < self.p)            
      81          k = int(torch.randint(0, 4, (1,)).item())
      36 -        return torch.rot90(x, k, dims=(-2, -1))                
      82 +        return flip_rot(x, hflip, vflip, k), {"hflip": hflip, "
         +vflip": vflip, "rot90_k": k}                                   
      83 
      84 +    def forward(self, x: torch.Tensor) -> torch.Tensor:        
      85 +        return self.sample_and_apply(x)[0]                     
      86 
      87 +                                                               
      88  class RandomSwapRB(nn.Module):
      89      """Intercambia los canales R y B con probabilidad p."""
      90 
     ...
       92          super().__init__()
       93          self.p = p
       94 
       95 +    def sample_and_apply(self, x: torch.Tensor) -> tuple[torch
          +.Tensor, dict]:                                               
       96 +        swap = bool(torch.rand(1).item() < self.p)            
       97 +        return (x[[2, 1, 0]] if swap else x), {"swap_rb": swap
          +}                                                             
       98 +                                                              
       99      def forward(self, x: torch.Tensor) -> torch.Tensor:
       47 -        if torch.rand(1).item() < self.p:                     
       48 -            return x[[2, 1, 0]]                               
       49 -        return x                                              
      100 +        return self.sample_and_apply(x)[0]                    
      101 
      102 
      103  def build_transform(condition: str) -> nn.Module | None:
     ...
      105      if condition == "none":
      106          return None
      107      if condition == "flip_rot":
       57 -        return v2.Compose([v2.RandomHorizontalFlip(FLIP_P), v2
          -.RandomVerticalFlip(FLIP_P), RandomRot90()])                  
      108 +        return RandomFlipRot90(FLIP_P)                        
      109      if condition == "channel_swap":
      110          return RandomSwapRB(CHANNEL_SWAP_P)
      111      if condition == "hue":
     ...
      116      raise ValueError(f"Aumento desconocido: {condition!r}; opc
           iones: {AUG_CONDITIONS}")
      117 
      118 
      119 +def _apply_one(transform: nn.Module, img: torch.Tensor) -> tup
          +le[torch.Tensor, dict]:                                       
      120 +    """Aplica la transformación a una imagen y devuelve los pa
          +rámetros sorteados.                                           
      121 +    Para transformaciones v2, forward() es exactamente make_pa
          +rams() + transform()."""                                      
      122 +    if hasattr(transform, "sample_and_apply"):                
      123 +        return transform.sample_and_apply(img)                
      124 +    params = transform.make_params([img])                     
      125 +    return transform.transform(img, params), params           
      126 +                                                              
      127 +                                                              
      128  class PerSampleAugment:
      129      """Aplica la transformación imagen por imagen y devuelve e
           l lote a 224x224."""
      130 
     ...
      135          self.transform = build_transform(condition)
      136          self.resizes_itself = condition == "crop"
      137 
       78 -    def __call__(self, x: torch.Tensor) -> torch.Tensor:      
      138 +    def apply_with_params(self, x: torch.Tensor) -> tuple[torc
          +h.Tensor, list[dict]]:                                        
      139          if x.ndim != 4 or x.shape[1] != 3:
      140              raise AssertionError(f"Se esperaba un lote (B,3,H,
           W); llegó {tuple(x.shape)}")
       81 -        out = torch.stack([self.transform(x[i]) for i in range
          -(x.shape[0])])                                                
       82 -        return out if self.resizes_itself else resize_to_model
          -(out)                                                         
      141 +        outs, params = zip(*(_apply_one(self.transform, x[i]) 
          +for i in range(x.shape[0])))                                  
      142 +        out = torch.stack(outs)                               
      143 +        return (out if self.resizes_itself else resize_to_mode
          +l(out)), list(params)                                         
      144 
      145 +    def __call__(self, x: torch.Tensor) -> torch.Tensor:      
      146 +        return self.apply_with_params(x)[0]                   
      147 +                                                              
      148      def __repr__(self) -> str:
      149          return f"PerSampleAugment({self.condition}: {self.tran
           sform})"

● Ahora reescribo aug_grid.py. El mismo script genera las dos figuras con las
  mismas imágenes A y B, y la plantilla gana la sección D4.

● Write(scripts\aug_grid.py)
  ⎿  Added 140 lines, removed 62 lines
       1 -"""Cuadrícula visual de aumentos (sección 4.d de la especificac
         -ión).                                                          
       1 +"""Cuadrículas visuales de aumentos (sección 4.d de la especifi
         +cación).                                                       
       2 
       3 -Por clase (una fila): dos imágenes distintas de train, elegidas
         - con la semilla 0. Cada una                                    
       4 -aparece con su original y una realización de cada uno de los 4 
         -aumentos, a 224x224 tal                                        
       5 -como las ve la red (antes de normalizar). Columnas: A original,
         - A x 4 aumentos,                                               
       6 -B original, B x 4 aumentos.                                    
       3 +Imágenes: dos imágenes distintas de train por clase (A y B), el
         +egidas con la semilla 0.                                       
       4 
       5 +1) results/figures/aug_grid.png — por clase (una fila): A y B, 
         +cada una con su original y                                     
       6 +   una realización de cada uno de los 4 aumentos (por muestra, 
         +semilla 0). El título de                                       
       7 +   cada celda dice el parámetro sorteado: simetría resultante y
         + sorteos de flips/rotación,                                    
       8 +   R/B sí/no, desplazamiento de tono y área del recorte.       
       9 +2) results/figures/aug_grid_d4.png — para las mismas A y B, las
         + 8 simetrías del cuadrado                                      
      10 +   de forma determinista (sin sorteo), cada una con su nombre. 
      11 +                                                               
      12 +Todo a 224x224 tal como lo ve la red (antes de normalizar).    
      13 +                                                               
      14  Uso:  uv run python scripts/aug_grid.py
       9 -Salida: results/figures/aug_grid.png y la plantilla verificatio
         -n/aug_grid_clasificacion.md                                    
      10 -(la plantilla no se sobreescribe si ya existe, para no borrar a
         -notaciones).                                                   
      15 +También crea la plantilla verification/aug_grid_clasificacion.m
         +d si no existe                                                 
      16 +(no la sobreescribe, para no borrar anotaciones).              
      17  """
      18  from __future__ import annotations
      19 
     ...
      26  import numpy as np
      27  import torch
      28 
      23 -from eurosat_tl.augment import AUG_CONDITIONS, PerSampleAugment
      29 +from eurosat_tl.augment import AUG_CONDITIONS, D4_ELEMENTS, Per
         +SampleAugment, d4_name                                         
      30  from eurosat_tl.data import load_eurosat
      31  from eurosat_tl.preprocess import resize_to_model, to_float01
      32  from eurosat_tl.repro import REPO_ROOT, set_seed
     ...
      34 
      35  SEED = 0
      36  N_IMAGES_PER_CLASS = 2
      31 -OUT_PNG = REPO_ROOT / "results" / "figures" / "aug_grid.png"   
      37 +FIG_DIR = REPO_ROOT / "results" / "figures"                    
      38 +OUT_PNG = FIG_DIR / "aug_grid.png"                             
      39 +OUT_D4 = FIG_DIR / "aug_grid_d4.png"                           
      40  TEMPLATE = REPO_ROOT / "verification" / "aug_grid_clasificacion
          .md"
      41 
      42  LABELS_ES = {
     ...
      45      "hue": "tono (hue=0.5)",
      46      "crop": "recorte 5-15%",
      47  }
      48 +D4_SHORT = {                                                   
      49 +    "identidad": "identidad",                                  
      50 +    "rot. 90° antihorario": "rot. 90° antih.",                 
      51 +    "rot. 180°": "rot. 180°",                                  
      52 +    "rot. 270° antihorario": "rot. 270° antih.",               
      53 +    "flip H (espejo izq.-der.)": "flip H",                     
      54 +    "flip V (espejo arriba-abajo)": "flip V",                  
      55 +    "transpuesta (diagonal principal)": "transpuesta",         
      56 +    "antitranspuesta (diagonal secundaria)": "antitranspuesta",
      57 +}                                                              
      58 
      59 
      60  def choose_images(labels: np.ndarray, train: np.ndarray, n_clas
          ses: int) -> dict[int, list[int]]:
     ...
       67      return chosen
       68 
       69 
       52 -def main() -> int:                                            
       53 -    images, labels, class_to_idx, _ = load_eurosat()          
       54 -    splits, _ = load_splits(labels=labels)                    
       55 -    train = np.asarray(splits["indices"]["train"])            
       56 -    idx_to_class = {v: k for k, v in class_to_idx.items()}    
       57 -    n_classes = len(class_to_idx)                             
       58 -    conditions = [c for c in AUG_CONDITIONS if c != "none"]   
       59 -    chosen = choose_images(labels, train, n_classes)          
       70 +def describe(condition: str, p: dict) -> str:                 
       71 +    """Texto del parámetro sorteado para el título de la celda
          +."""                                                          
       72 +    if condition == "flip_rot":                               
       73 +        net = D4_SHORT[d4_name(p["hflip"], p["vflip"], p["rot9
          +0_k"])]                                                       
       74 +        draw = (f"H {'sí' if p['hflip'] else 'no'}, V {'sí' if
          + p['vflip'] else 'no'}, "                                     
       75 +                f"rot {90 * p['rot90_k']}°")                  
       76 +        return f"D4: {net}\n({draw})"                         
       77 +    if condition == "channel_swap":                           
       78 +        return f"R/B: {'sí' if p['swap_rb'] else 'no'}"       
       79 +    if condition == "hue":                                    
       80 +        h = float(p["hue_factor"])                            
       81 +        return f"tono: {h:+.3f}\n({h * 360:+.0f}° del círculo)
          +"                                                             
       82 +    if condition == "crop":                                   
       83 +        area = p["height"] * p["width"] / (64 * 64)           
       84 +        return f"recorte: {100 * area:.1f}% área\n{p['height']
          +}x{p['width']} px en ({p['top']},{p['left']})"                
       85 +    raise ValueError(condition)                               
       86 
       87 +                                                              
       88 +def show(ax, img: torch.Tensor, title: str, highlight: bool = 
          +False) -> None:                                               
       89 +    ax.imshow(img.permute(1, 2, 0).clamp(0, 1).numpy())       
       90 +    ax.set_xticks([]); ax.set_yticks([])                      
       91 +    ax.set_title(title, fontsize=6.5)                         
       92 +    if highlight:                                             
       93 +        for side in ax.spines.values():                       
       94 +            side.set_edgecolor("crimson"); side.set_linewidth(
          +1.5)                                                          
       95 +                                                              
       96 +                                                              
       97 +def sampled_grid(images, chosen, idx_to_class, conditions) -> 
          +None:                                                         
       98      set_seed(SEED)
       99 +    n_classes = len(chosen)                                   
      100      per_image = 1 + len(conditions)
      101      n_cols = N_IMAGES_PER_CLASS * per_image
       64 -    fig, axes = plt.subplots(n_classes, n_cols, figsize=(1.6 *
          - n_cols, 1.75 * n_classes))                                   
      102 +    fig, axes = plt.subplots(n_classes, n_cols, figsize=(1.75 
          +* n_cols, 2.0 * n_classes))                                   
      103      for c in range(n_classes):
      104          ids = chosen[c]
       67 -        # copia: el caché es memmap de solo lectura           
       68 -        x = to_float01(torch.from_numpy(np.array(images[ids]))
          -)  # (2,3,64,64)                                              
      105 +        x = to_float01(torch.from_numpy(np.array(images[ids]))
          +)  # copia: el caché es memmap de solo lectura                
      106          # Cada aumento se aplica al lote de las dos imágenes; 
           cada muestra recibe sus propios parámetros.
       70 -        columns = {"original": resize_to_model(x)}            
      107 +        cols = [("original", resize_to_model(x), [None] * len(
          +ids))]                                                        
      108          for cond in conditions:
       72 -            columns[cond] = PerSampleAugment(cond)(x)         
      109 +            out, params = PerSampleAugment(cond).apply_with_pa
          +rams(x)                                                       
      110 +            cols.append((cond, out, params))                  
      111          for k, img_idx in enumerate(ids):
      112              tag = "AB"[k]
       75 -            for j, (name, batch) in enumerate(columns.items())
          -:                                                             
       76 -                ax = axes[c, k * per_image + j]               
       77 -                ax.imshow(batch[k].permute(1, 2, 0).clamp(0, 1
          -).numpy())                                                    
       78 -                ax.set_xticks([]); ax.set_yticks([])          
       79 -                if j == 0:                                    
       80 -                    for side in ax.spines.values():           
       81 -                        side.set_edgecolor("crimson"); side.se
          -t_linewidth(1.5)                                              
       82 -                if c == 0:                                    
       83 -                    label = "original" if name == "original" e
          -lse LABELS_ES[name]                                           
       84 -                    ax.set_title(f"{tag}: {label}", fontsize=7
          -)                                                             
       85 -                if j == 0 and k == 0:                         
       86 -                    ax.set_ylabel(f"{idx_to_class[c]}\nA={ids[
          -0]}  B={ids[1]}", fontsize=7)                                 
       87 -    fig.suptitle("Cuadrícula de aumentos (por muestra, semilla
          - 0) — dos imágenes de train por clase "                       
       88 -                 "(A y B), cada una con su original y una real
          -ización de cada aumento", fontsize=10)                        
      113 +            for j, (cond, batch, params) in enumerate(cols):  
      114 +                title = f"{tag}: original ({img_idx})" if cond
          + == "original" else f"{tag} · {describe(cond, params[k])}"    
      115 +                show(axes[c, k * per_image + j], batch[k], tit
          +le, highlight=(cond == "original"))                           
      116 +        axes[c, 0].set_ylabel(idx_to_class[c], fontsize=8)    
      117 +    order = " | ".join(["original"] + [LABELS_ES[c] for c in c
          +onditions])                                                   
      118 +    fig.suptitle("Aumentos por muestra (semilla 0) — dos imáge
          +nes de train por clase (A y B); "                             
      119 +                 f"columnas por imagen: {order}", fontsize=10)
      120      fig.tight_layout()
       90 -    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)         
       91 -    fig.savefig(OUT_PNG, dpi=130)                             
      121 +    fig.savefig(OUT_PNG, dpi=120)                             
      122 +    plt.close(fig)                                            
      123      print(f"Guardado {OUT_PNG}")
       93 -    for c in range(n_classes):                                
       94 -        print(f"  {idx_to_class[c]:<22} A={chosen[c][0]:>5}  B
          -={chosen[c][1]:>5}")                                          
      124 
       96 -    if not TEMPLATE.exists():                                 
       97 -        TEMPLATE.parent.mkdir(parents=True, exist_ok=True)    
       98 -        image_rows = "\n".join(f"| {idx_to_class[c]} | {chosen
          -[c][0]} | {chosen[c][1]} |"                                   
       99 -                               for c in range(n_classes))     
      100 -        aug_rows = "\n".join(f"| {LABELS_ES[c]} | | |" for c i
          -n conditions)                                                 
      101 -        text = (                                              
      102 -            "# Clasificación de los aumentos antes de entrenar
          -\n\n"                                                         
      103 -            "Figura: `results/figures/aug_grid.png` (generada 
          -con `scripts/aug_grid.py`, semilla 0).\n"                     
      104 -            "Dos imágenes de train por clase, elegidas con `np
          -.random.default_rng(0)` sin reemplazo;\n"                     
      105 -            "cada una con su original y una realización de cad
          -a aumento (aplicado por muestra).\n\n"                        
      106 -            "| Clase | Imagen A (índice del dataset) | Imagen 
          -B (índice del dataset) |\n"                                   
      107 -            "|---|---|---|\n"                                 
      108 -            f"{image_rows}\n\n"                               
      109 -            "Fecha de la anotación: \n\n"                     
      110 -            "| Aumento | ¿Preserva o rompe la etiqueta? | Obse
          -rvaciones (clases afectadas) |\n"                             
      111 -            "|---|---|---|\n"                                 
      112 -            f"{aug_rows}\n"                                   
      113 -        )                                                     
      114 -        with open(TEMPLATE, "w", encoding="utf-8", newline="\n
          -") as f:                                                      
      115 -            f.write(text)                                     
      116 -        print(f"Plantilla creada: {TEMPLATE}")                
      117 -    else:                                                     
      125 +                                                              
      126 +def d4_grid(images, chosen, idx_to_class) -> None:            
      127 +    """Las 8 simetrías, deterministas, para A y B de cada clas
          +e (una fila por imagen)."""                                   
      128 +    rows = [(c, k, idx) for c in range(len(chosen)) for k, idx
          + in enumerate(chosen[c])]                                     
      129 +    n_cols = len(D4_ELEMENTS)                                 
      130 +    fig, axes = plt.subplots(len(rows), n_cols, figsize=(1.55 
          +* n_cols, 1.75 * len(rows)))                                  
      131 +    for r, (c, k, idx) in enumerate(rows):                    
      132 +        x = to_float01(torch.from_numpy(np.array(images[idx]))
          +)  # (3,64,64)                                                
      133 +        for j, (name, fn) in enumerate(D4_ELEMENTS):          
      134 +            img = resize_to_model(fn(x).unsqueeze(0))[0]  # si
          +metría en 64x64, después resize                               
      135 +            show(axes[r, j], img, D4_SHORT[name], highlight=(j
          + == 0))                                                       
      136 +        axes[r, 0].set_ylabel(f"{idx_to_class[c]} {'AB'[k]}\n(
          +{idx})", fontsize=7)                                          
      137 +    fig.suptitle("Las 8 simetrías del cuadrado (deterministas)
          + — mismas imágenes A y B de aug_grid.png\n"                   
      138 +                 "rotaciones en sentido antihorario; transpues
          +ta = espejo sobre la diagonal principal "                     
      139 +                 "(sup. izq.-inf. der.); antitranspuesta = esp
          +ejo sobre la diagonal secundaria",                            
      140 +                 fontsize=10)                                 
      141 +    fig.tight_layout()                                        
      142 +    fig.savefig(OUT_D4, dpi=110)                              
      143 +    plt.close(fig)                                            
      144 +    print(f"Guardado {OUT_D4}")                               
      145 +                                                              
      146 +                                                              
      147 +def write_template(chosen, idx_to_class, conditions) -> None: 
      148 +    if TEMPLATE.exists():                                     
      149          print(f"La plantilla ya existe, no se toca: {TEMPLATE}
           ")
      150 +        return                                                
      151 +    TEMPLATE.parent.mkdir(parents=True, exist_ok=True)        
      152 +    n_classes = len(chosen)                                   
      153 +    image_rows = "\n".join(f"| {idx_to_class[c]} | {chosen[c][
          +0]} | {chosen[c][1]} |" for c in range(n_classes))            
      154 +    aug_rows = "\n".join(f"| {LABELS_ES[c]} | | |" for c in co
          +nditions)                                                     
      155 +    d4_rows = "\n".join(f"| {name} | | |" for name, _ in D4_EL
          +EMENTS[1:])                                                   
      156 +    text = (                                                  
      157 +        "# Clasificación de los aumentos antes de entrenar\n\n
          +"                                                             
      158 +        "Generado con `scripts/aug_grid.py` (semilla 0). Dos i
          +mágenes de train por clase, elegidas con\n"                   
      159 +        "`np.random.default_rng(0)` sin reemplazo:\n\n"       
      160 +        "| Clase | Imagen A (índice del dataset) | Imagen B (í
          +ndice del dataset) |\n"                                       
      161 +        "|---|---|---|\n"                                     
      162 +        f"{image_rows}\n\n"                                   
      163 +        "Fecha de la anotación: \n\n"                         
      164 +        "## 1. Aumentos sorteados (`results/figures/aug_grid.p
          +ng`)\n\n"                                                     
      165 +        "Cada imagen con su original y una realización de cada
          + aumento (por muestra). El título de cada\n"                  
      166 +        "celda indica el parámetro sorteado.\n\n"             
      167 +        "| Aumento | ¿Preserva o rompe la etiqueta? | Observac
          +iones (clases afectadas) |\n"                                 
      168 +        "|---|---|---|\n"                                     
      169 +        f"{aug_rows}\n\n"                                     
      170 +        "## 2. Simetrías del cuadrado (`results/figures/aug_gr
          +id_d4.png`)\n\n"                                              
      171 +        "Las 8 simetrías de forma determinista (sin depender d
          +el sorteo). El aumento de flips + rotación\n"                 
      172 +        "produce cada una con probabilidad 1/8.\n\n"          
      173 +        "| Simetría | ¿Preserva la etiqueta? | Observaciones (
          +clases donde la orientación parece importar) |\n"             
      174 +        "|---|---|---|\n"                                     
      175 +        f"{d4_rows}\n\n"                                      
      176 +        "Conclusión sobre flips + rotaciones: \n"             
      177 +    )                                                         
      178 +    with open(TEMPLATE, "w", encoding="utf-8", newline="\n") a
          +s f:                                                          
      179 +        f.write(text)                                         
      180 +    print(f"Plantilla creada: {TEMPLATE}")                    
      181 +                                                              
      182 +                                                              
      183 +def main() -> int:                                            
      184 +    images, labels, class_to_idx, _ = load_eurosat()          
      185 +    splits, _ = load_splits(labels=labels)                    
      186 +    train = np.asarray(splits["indices"]["train"])            
      187 +    idx_to_class = {v: k for k, v in class_to_idx.items()}    
      188 +    conditions = [c for c in AUG_CONDITIONS if c != "none"]   
      189 +    chosen = choose_images(labels, train, len(class_to_idx))  
      190 +    for c in range(len(class_to_idx)):                        
      191 +        print(f"  {idx_to_class[c]:<22} A={chosen[c][0]:>5}  B
          +={chosen[c][1]:>5}")                                          
      192 +                                                              
      193 +    FIG_DIR.mkdir(parents=True, exist_ok=True)                
      194 +    sampled_grid(images, chosen, idx_to_class, conditions)    
      195 +    d4_grid(images, chosen, idx_to_class)                     
      196 +    write_template(chosen, idx_to_class, conditions)          
      197      return 0
      198 
      199 

● Ajusto las pruebas: la de parámetros de flips cambia de forma, y agrego
  pruebas de que el camino con parámetros es idéntico al de entrenamiento y de
  que las 8 simetrías están bien nombradas.

● Update(tests\test_preprocess.py)
  ⎿  Added 1 line, removed 2 lines
      144      assert np.allclose(crop.ratio, (3 / 4, 4 / 3))
      145      hue = build_transform("hue")
      146      assert tuple(hue.hue) == (-0.5, 0.5) and hue.brightness is
            None and hue.saturation is None
      147 -    fr = build_transform("flip_rot")                          
      148 -    assert [t.p for t in fr.transforms[:2]] == [0.5, 0.5]     
      147 +    assert build_transform("flip_rot").p == 0.5               
      148      assert A.CHANNEL_SWAP_P == 0.5
      149      with pytest.raises(ValueError):
      150          PerSampleAugment("none")

● Update(tests\test_preprocess.py)
  ⎿  Added 50 lines
      150          PerSampleAugment("none")
      151 
      152 
      153 +@pytest.mark.parametrize("cond", [c for c in AUG_CONDITIONS if
          + c != "none"])                                                
      154 +def test_params_path_equals_training_path(cond):              
      155 +    """La figura usa apply_with_params; el entrenamiento usa _
          +_call__. Deben ser idénticos."""                              
      156 +    x = _same_batch()[:8]                                     
      157 +    set_seed(11); a = PerSampleAugment(cond)(x)               
      158 +    set_seed(11); b, params = PerSampleAugment(cond).apply_wit
          +h_params(x)                                                   
      159 +    assert torch.equal(a, b) and len(params) == 8             
      160 +                                                              
      161 +                                                              
      162 +def test_flip_rot_matches_v2_rng_consumption():               
      163 +    """RandomFlipRot90 consume el RNG igual que v2 HFlip + VFl
          +ip + randint(4)."""                                           
      164 +    x = to_float01(_img())[0]                                 
      165 +    ref = v2.Compose([v2.RandomHorizontalFlip(0.5), v2.RandomV
          +erticalFlip(0.5), A.RandomRot90()]) \                         
      166 +        if hasattr(A, "RandomRot90") else None                
      167 +    for s in range(20):                                       
      168 +        set_seed(s)                                           
      169 +        out, p = build_transform("flip_rot").sample_and_apply(
          +x)                                                            
      170 +        set_seed(s)                                           
      171 +        h = torch.rand(1).item() < 0.5                        
      172 +        v = torch.rand(1).item() < 0.5                        
      173 +        k = int(torch.randint(0, 4, (1,)).item())             
      174 +        assert (p["hflip"], p["vflip"], p["rot90_k"]) == (h, v
          +, k)                                                          
      175 +        set_seed(s)                                           
      176 +        manual = torch.rot90(v2.RandomVerticalFlip(0.5)(v2.Ran
          +domHorizontalFlip(0.5)(x)),                                   
      177 +                             int(torch.randint(0, 4, (1,)).ite
          +m()), dims=(-2, -1))                                          
      178 +        assert torch.equal(out, manual)                       
      179 +    assert ref is None                                        
      180 +                                                              
      181 +                                                              
      182 +def test_d4_elements_distinct_and_named():                    
      183 +    probe = torch.arange(9).view(3, 3)                        
      184 +    outs = [fn(probe) for _, fn in A.D4_ELEMENTS]             
      185 +    assert len({tuple(o.flatten().tolist()) for o in outs}) ==
          + 8                                                            
      186 +    # 16 combinaciones de sorteos cubren las 8 simetrías, 2 ve
          +ces cada una (distribución uniforme).                         
      187 +    names = [A.d4_name(h, v, k) for h in (False, True) for v i
          +n (False, True) for k in range(4)]                            
      188 +    assert sorted(names.count(n) for n, _ in A.D4_ELEMENTS) ==
          + [2] * 8                                                      
      189 +    assert A.d4_name(False, False, 1) == "rot. 90° antihorario
          +"                                                             
      190 +    assert A.d4_name(True, False, 0) == "flip H (espejo izq.-d
          +er.)"                                                         
      191 +                                                              
      192 +                                                              
      193 +def test_flip_rot_params_describe_output():                   
      194 +    x = _same_batch()                                         
      195 +    set_seed(0)                                               
      196 +    out, params = PerSampleAugment("flip_rot").apply_with_para
          +ms(x)                                                         
      197 +    d4 = dict(A.D4_ELEMENTS)                                  
      198 +    for o, p in zip(out, params):                             
      199 +        expected = resize_to_model(d4[A.d4_name(p["hflip"], p[
          +"vflip"], p["rot90_k"])](x[0]).unsqueeze(0))[0]               
      200 +        assert torch.allclose(o, expected, atol=1e-6)         
      201 +                                                              
      202 +                                                              
      203  def test_swap_rb_exact():
      204      x = torch.rand(3, 8, 8)
      205      assert torch.equal(RandomSwapRB(p=1.0)(x), x[[2, 1, 0]])

● Dejé código muerto en una de las pruebas (la referencia a RandomRot90, que ya
  no existe). La limpio.

● Update(tests\test_preprocess.py)
  ⎿  Removed 2 lines
      162  def test_flip_rot_matches_v2_rng_consumption():
      163      """RandomFlipRot90 consume el RNG igual que v2 HFlip + VFl
           ip + randint(4)."""
      164      x = to_float01(_img())[0]
      165 -    ref = v2.Compose([v2.RandomHorizontalFlip(0.5), v2.RandomV
          -erticalFlip(0.5), A.RandomRot90()]) \                         
      166 -        if hasattr(A, "RandomRot90") else None                
      165      for s in range(20):
      166          set_seed(s)
      167          out, p = build_transform("flip_rot").sample_and_apply(
           x)

● Update(tests\test_preprocess.py)
  ⎿  Removed 1 line
      174          manual = torch.rot90(v2.RandomVerticalFlip(0.5)(v2.Ran
           domHorizontalFlip(0.5)(x)),
      175                               int(torch.randint(0, 4, (1,)).ite
           m()), dims=(-2, -1))
      176          assert torch.equal(out, manual)
      177 -    assert ref is None                                        
      177 
      178 
      179  def test_d4_elements_distinct_and_named():

  Read 1 file (ctrl+o to expand)

● La plantilla sigue vacía. La regenero con la sección nueva para que el archivo
  y el script coincidan, y corro todo.

● PowerShell(Remove-Item verification\aug_grid_clasificacion.md -Confirm:$false;
            uv run python scripts/aug_grid.py; uv run pytest -q 2>&1 |
            Select-Object -Last 3; uv run pyt…)
  ⎿    AnnualCrop             A= 1779  B= 2344
       Forest                 A= 3765  B= 3943
       HerbaceousVegetation   A= 6066  B= 6276
     … +20 lines (ctrl+o to expand)
  ⎿  (timeout 5m)

● Pasan las 45 pruebas, y los sorteos son idénticos a los de la figura anterior:
  reescribir los flips no cambió el consumo del RNG. Reviso las dos figuras.

  Read 2 files (ctrl+o to expand)

● Ambas figuras tienen el título general encima de los de la primera fila,
  porque tight_layout no tiene en cuenta suptitle. Voy a fijar un margen
  superior para separarlos. · summary

● Update(scripts\aug_grid.py)
  ⎿  Added 2 lines, removed 2 lines
      115                  show(axes[c, k * per_image + j], batch[k], tit
           le, highlight=(cond == "original"))
      116          axes[c, 0].set_ylabel(idx_to_class[c], fontsize=8)
      117      order = " | ".join(["original"] + [LABELS_ES[c] for c in c
           onditions])
      118 -    fig.suptitle("Aumentos por muestra (semilla 0) — dos imáge
          -nes de train por clase (A y B); "                             
      118 +    fig.suptitle("Aumentos por muestra (semilla 0) — dos imáge
          +nes de train por clase (A y B)\n"                             
      119                   f"columnas por imagen: {order}", fontsize=10)
      120 -    fig.tight_layout()                                        
      120 +    fig.tight_layout(rect=_top_margin(fig, 0.7))              
      121      fig.savefig(OUT_PNG, dpi=120)
      122      plt.close(fig)
      123      print(f"Guardado {OUT_PNG}")

● Update(scripts\aug_grid.py)
  ⎿  Added 1 line, removed 1 line
      138                   "rotaciones en sentido antihorario; transpues
           ta = espejo sobre la diagonal principal "
      139                   "(sup. izq.-inf. der.); antitranspuesta = esp
           ejo sobre la diagonal secundaria",
      140                   fontsize=10)
      141 -    fig.tight_layout()                                        
      141 +    fig.tight_layout(rect=_top_margin(fig, 0.7))              
      142      fig.savefig(OUT_D4, dpi=110)
      143      plt.close(fig)
      144      print(f"Guardado {OUT_D4}")

● Update(scripts\aug_grid.py)
  ⎿  Added 5 lines
      85      raise ValueError(condition)
      86 
      87 
      88 +def _top_margin(fig, inches: float) -> tuple[float, float, floa
         +t, float]:                                                     
      89 +    """rect para tight_layout que reserva `inches` arriba para 
         +el suptitle."""                                                
      90 +    return (0.0, 0.0, 1.0, 1.0 - inches / fig.get_figheight()) 
      91 +                                                               
      92 +                                                               
      93  def show(ax, img: torch.Tensor, title: str, highlight: bool = F
          alse) -> None:
      94      ax.imshow(img.permute(1, 2, 0).clamp(0, 1).numpy())
      95      ax.set_xticks([]); ax.set_yticks([])

● PowerShell(uv run python scripts/aug_grid.py | Select-Object -Last 3; uv run
            pytest -q 2>&1 | Select-Object -Last 1; git status --short)  ⎿  Guardado C:\Users\Oscar David\Documents\Maestría_local\Cuarto_trimestr
     e\Aprendizaje_profundo\eurosat-transfer-learning\results\figures\aug_g
     rid.png
     … +21 lines (ctrl+o to expand)
  ⎿  (timeout 5m)

  Read 2 files (ctrl+o to expand)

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