# EuroSAT: CNN desde cero o transfer learning con 2,000 imágenes

Proyecto de colaboración con IA (opción 2, base Tarea 6). Autor: Oscar David Ostorga Flores, A01551528.

## Documentos
- docs/Especificación final Oscar David Ostorga Flores.pdf: especificación con las correcciones C1 a C13 marcadas (la versión congelada original, sin correcciones, no está en este repositorio).
- docs/ProyectoColaboracionIA.pdf: el enunciado del proyecto.
- docs/Entrega 1 Oscar David Ostorga Flores.pdf: propuesta de proyecto inicial. 
- docs/registro_correcciones.md: correcciones C14 en adelante, hechas durante el trabajo con el agente.
- transcripts/: conversaciones con el agente, sin editar. A partir de la segunda, cada transcripción contiene la anterior (exportación acumulativa). 
- verification/: anotación de la cuadrícula de aumentos y diagnóstico de determinismo de la calibración. 
- Reporte de verificación, interpretación y reflexión: en docs/Proyecto final Oscar David Ostorga Flores.pdf (el mismo que se entregó en Canvas).

## Requisitos
- uv (https://docs.astral.sh/uv/)
- Windows con NVIDIA RTX 5070 (resultados finales) o macOS con Apple Silicon (desarrollo).

## Instalación
Windows (PowerShell):
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    uv sync
macOS:
    curl -LsSf https://astral.sh/uv/install.sh | sh
    uv sync

## Verificar el entorno
Windows (debe verse +cu128, True y sm_120):
    uv run python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_arch_list())"
macOS (deben salir True y True):
    uv run python -c "import torch; print(torch.__version__, torch.backends.mps.is_built(), torch.backends.mps.is_available())"

## Reglas de reproducibilidad
- Resultados finales: solo en la RTX 5070, con --device cuda explícito.
- La Mac sirve para desarrollo y pruebas (--smoke).
- Pesos y activaciones en fp32, convoluciones en TF32; semillas 0, 1, 2 (1234 para calibración).
- splits/splits.json se genera una sola vez y no se modifica.

## Cómo correr
En el orden en que se corrieron. Las corridas finales exigen --device cuda y no tener cambios sin
commit fuera de results/.

1. Splits, cuadrículas de aumentos y pruebas (descarga EuroSAT la primera vez):
    uv run python scripts/make_splits.py
    uv run python scripts/aug_grid.py
    uv run pytest
2. Calibración en MNIST y diagnóstico de determinismo (descarga MNIST a data/mnist/):
    uv run python scripts/calibrate_mnist.py --device cuda
    uv run python scripts/check_calibration_determinism.py --device cuda
3. Smoke de cada brazo, 2 épocas, salida en runs/ (descarga los pesos de ImageNet la primera vez; el smoke no evalúa test):
    uv run python scripts/train_run.py --arm <brazo> --seed 0 --lr <lr> --device cuda --smoke --epochs 2
   El smoke original se corrió con --test, antes de que el código lo prohibiera; es el error 3 de la tabla "Errores y decisiones cuestionables del agente" del reporte de verificación (docs/Proyecto final Oscar David Ostorga Flores.pdf).
4. Inciso a), búsqueda de LR con la semilla 0, en este orden (cada búsqueda evalúa el test solo de la LR elegida):
    uv run python scripts/lr_search.py --arm scratch --device cuda
    uv run python scripts/lr_search.py --arm resnet_random --device cuda
    uv run python scripts/lr_search.py --arm resnet_random --device cuda --extend low   # C20, aprobada
    uv run python scripts/lr_search.py --arm frozen --device cuda
    uv run python scripts/lr_search.py --arm partial --device cuda
    uv run python scripts/lr_search.py --arm full --device cuda
    uv run python scripts/lr_search.py --arm full --device cuda --extend high           # C21, aprobada
5. Inciso a), semillas 1 y 2 de cada brazo, en el orden scratch, resnet_random, frozen, partial, full:
    uv run python scripts/train_run.py --arm <brazo> --seed <1|2> --lr-from-selection --device cuda --test
6. Inciso b), brazos scratch y full; aumentos flip_rot, channel_swap, hue y crop; semillas 0, 1 y 2:
    uv run python scripts/train_run.py --arm <brazo> --seed <semilla> --aug <aumento> --lr-from-selection --device cuda --test
   Reconocimientos de la regla de alto (C22 y C23):
    uv run python scripts/train_run.py --arm full --seed 1 --aug crop --lr-from-selection --device cuda --test --ack-stop-rule full__lr0.0003__s1__crop
    uv run python scripts/train_run.py --arm full --seed 2 --aug crop --lr-from-selection --device cuda --test --ack-stop-rule full__lr0.0003__s2__crop
7. Análisis (salida en results/analysis/):
    uv run python scripts/analyze.py --part all
    uv run python scripts/analyze_c.py
    uv run python scripts/analyze_d.py