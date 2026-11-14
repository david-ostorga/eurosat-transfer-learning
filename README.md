# EuroSAT: CNN desde cero o transfer learning con 2,000 imágenes

Proyecto de colaboración con IA (opción 2, base Tarea 6). Autor: Oscar David Ostorga Flores, A01551528.

## Documentos
- docs/especificacion_original.docx: versión congelada.
- docs/especificacion_corregida.docx: con correcciones marcadas (C1 a C10).
- transcripts/: conversaciones con el agente, sin editar.
- verification/log.md: bitácora de verificación.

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
- fp32 en todo; semillas 0, 1, 2 (1234 para calibración).
- splits/splits.json se genera una sola vez y no se modifica.

## Cómo correr
(Se llena con los comandos que produzca el agente.)