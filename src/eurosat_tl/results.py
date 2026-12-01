"""Rutas, nombres y escritura de los resultados de EuroSAT, y la validación que exige el análisis.

results/eurosat/a/   inciso a) (sin aumento): búsqueda de LR (semilla 0) y semillas 1 y 2
results/eurosat/b/   inciso b) (un aumento a la vez)
runs/smoke/eurosat/  corridas --smoke (ignorado por git; el análisis nunca las lee)
checkpoints/         mejor época de cada corrida (ignorado por git)
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .repro import REPO_ROOT

SCHEMA_VERSION = 1
RESULTS_ROOT = REPO_ROOT / "results" / "eurosat"
SMOKE_ROOT = REPO_ROOT / "runs" / "smoke" / "eurosat"
CHECKPOINT_ROOT = REPO_ROOT / "checkpoints"
SMOKE_CHECKPOINT_ROOT = REPO_ROOT / "runs" / "smoke" / "checkpoints"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def phase_for(aug: str) -> str:
    return "a" if aug == "none" else "b"


def run_id(arm: str, lr: float, seed: int, aug: str) -> str:
    return f"{arm}__lr{lr:g}__s{seed}__{aug}"


def run_dir(phase: str, smoke: bool) -> Path:
    return (SMOKE_ROOT if smoke else RESULTS_ROOT) / phase


def run_path(arm, lr, seed, aug, smoke) -> Path:
    return run_dir(phase_for(aug), smoke) / f"{run_id(arm, lr, seed, aug)}.json"


def checkpoint_path(arm, lr, seed, aug, smoke) -> Path:
    root = SMOKE_CHECKPOINT_ROOT if smoke else CHECKPOINT_ROOT
    return root / phase_for(aug) / f"{run_id(arm, lr, seed, aug)}.pt"


def selection_path(arm: str, smoke: bool = False) -> Path:
    return run_dir("a", smoke) / f"lr_selection__{arm}.json"


def write_json(path: Path, obj) -> None:
    """Escritura atómica (archivo temporal + os.replace), UTF-8 y LF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def git_code_dirty(root: Path = REPO_ROOT) -> bool | None:
    """True si hay cambios sin commit FUERA de results/ (modificados, borrados o archivos nuevos no
    ignorados en src/, scripts/, configs/, tests/ o cualquier otro lugar). Los resultados que las
    propias corridas escriben en results/ no cuentan. None si git no está disponible."""
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all", "--", ".", ":(exclude)results/"],
            cwd=root, capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return bool(out.strip())


def final_run_problems(run: dict, splits_sha256: str) -> list[str]:
    """Por qué una corrida NO sirve para el análisis (lista vacía = sirve)."""
    problems = []
    if run.get("schema_version") != SCHEMA_VERSION:
        problems.append(f"schema_version {run.get('schema_version')}")
    if run.get("smoke"):
        problems.append("es smoke")
    if run.get("status") != "completed":
        problems.append(f"status {run.get('status')}")
    env = run.get("environment", {})
    if env.get("device") != "cuda":
        problems.append(f"dispositivo {env.get('device')}")
    # Corridas anteriores a git_code_dirty (las del brazo desde cero) solo tienen git_dirty, que es
    # más estricto; para ellas se usa ese campo.
    code_dirty = env.get("git_code_dirty", env.get("git_dirty"))
    if code_dirty is not False:
        problems.append("cambios sin commit fuera de results/ (o estado de git desconocido)")
    if run.get("data", {}).get("splits_sha256") != splits_sha256:
        problems.append("otro splits.json")
    return problems
