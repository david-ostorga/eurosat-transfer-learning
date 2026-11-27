"""Diagnóstico de determinismo de la calibración (fase 2).

Repite N veces la celda p=0.5, wd=1e-3 con la misma semilla (1234), el mismo código y el mismo
dispositivo que la corrida oficial de results/calibration/, y compara época por época, con
igualdad exacta de floats, las cuatro métricas (train_loss, train_acc, val_loss, val_acc).

No escribe en results/: el informe va a verification/calibracion_determinismo.md.

Uso:  uv run python scripts/check_calibration_determinism.py --device cuda
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone

from eurosat_tl import calibration as C
from eurosat_tl.repro import REPO_ROOT, environment_info, resolve_device, sha256_bytes

import numpy as np

P, WD = 0.5, 1e-3
N_REPEATS = 2
N_VAL = 6000
OFFICIAL = REPO_ROOT / "results" / "calibration" / "calib_mnist_p0.5_wd0.001_cuda.json"
OUT = REPO_ROOT / "verification" / "calibracion_determinismo.md"
METRICS = ("train_loss", "train_acc", "val_loss", "val_acc")
CODE_PATHS = ("src", "configs", "scripts/calibrate_mnist.py")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout.strip()


def first_difference(a: dict, b: dict) -> dict:
    """Primera época (1-indexada) en que cada métrica difiere exactamente; None si nunca."""
    out = {}
    for m in METRICS:
        out[m] = next((i + 1 for i, (x, y) in enumerate(zip(a[m], b[m])) if x != y), None)
    eps = [e for e in out.values() if e is not None]
    out["any"] = min(eps) if eps else None
    return out


def data_checks(official: dict, data) -> list[str]:
    fp = official["data"]
    now_small = sha256_bytes(np.asarray(data["small_idx"], dtype="<i8").tobytes())
    now_val = sha256_bytes(np.asarray(data["val_split"].indices, dtype="<i8").tobytes())
    problems = []
    if now_small != fp["small_idx_sha256"]:
        problems.append("small_idx distinto al de la corrida oficial")
    if now_val != fp["val_idx_sha256"]:
        problems.append("índices de validación distintos a los de la corrida oficial")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--device", required=True, choices=["cuda", "mps", "cpu"])
    ap.add_argument("--overwrite", action="store_true", help="reemplaza el informe si ya existe")
    args = ap.parse_args()
    if OUT.exists() and not args.overwrite:
        raise SystemExit(f"Ya existe {OUT}; no se sobreescribe (usa --overwrite).")

    device = resolve_device(args.device)
    official = json.loads(OFFICIAL.read_text(encoding="utf-8"))
    if official["environment"]["device"] != device.type:
        raise SystemExit(f"La corrida oficial es de {official['environment']['device']}, no de {device.type}.")

    # Mismo código que la corrida oficial: sin diferencias en src/, configs/ ni el script de calibración
    # entre el commit oficial y el árbol de trabajo actual.
    official_commit = official["environment"]["git_commit"]
    code_diff = git("diff", "--stat", official_commit, "--", *CODE_PATHS)
    if code_diff:
        raise SystemExit(f"El código cambió desde {official_commit[:7]}:\n{code_diff}")

    data = C.build_small_data(download=False)
    problems = data_checks(official, data)
    if problems:
        raise SystemExit("Datos distintos a la corrida oficial: " + "; ".join(problems))

    env = environment_info(device)
    runs = [("oficial", f"results/calibration/{OFFICIAL.name}", official["history"])]
    for r in range(1, N_REPEATS + 1):
        print(f"\n=== Repetición {r} de {N_REPEATS} ===")
        runs.append((f"repetición {r}", "este script", C.run_cell(P, WD, data["small_loader"], data["val_loader"], device)))

    md = report(official, official_commit, env, runs)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    print("\n" + md)
    print(f"Informe guardado en {OUT}")
    return 0


def report(official, official_commit, env, runs) -> str:
    flags = env["backend_flags"]
    status = git("status", "--porcelain") or "(limpio)"
    lines = [
        "# Diagnóstico de determinismo de la calibración",
        "",
        f"Generado por `scripts/check_calibration_determinism.py` el "
        f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}.",
        "",
        f"Celda: dropout_p = {P}, weight_decay = {WD:g}, semilla {C.SEED}, 40 épocas, la misma receta de "
        f"`src/eurosat_tl/calibration.py`. La corrida oficial se compara con {len(runs) - 1} repeticiones "
        "hechas en el mismo proceso, una después de otra. Las métricas se comparan con igualdad exacta de floats.",
        "",
        "## Entorno",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Commit de la corrida oficial | `{official_commit[:7]}` |",
        f"| Commit de las repeticiones (HEAD) | `{env['git_commit'][:7]}` |",
        f"| Diferencias de código (`{' '.join(CODE_PATHS)}`) entre ambos | ninguna |",
        f"| `git status --porcelain` al correr | `{status}` |",
        f"| Dispositivo | {env['device']}, {env['gpu_name']} |",
        f"| torch / CUDA / cuDNN | {env['torch']} / {env['cuda']} / {env['cudnn']} |",
        f"| Mismos índices de small_data y validación que la oficial | sí (SHA-256) |",
        "",
        "Banderas de cuDNN y precisión (las de la corrida oficial eran las mismas: "
        f"{'sí' if official['environment']['backend_flags'] == flags else 'NO'}):",
        "",
        "| Bandera | Valor |",
        "|---|---|",
        *[f"| `{k}` | `{v}` |" for k, v in flags.items()],
        "",
        "## val_acc final",
        "",
        "| Corrida | Origen | val_acc final (%) | Aciertos de 6,000 | val_loss final |",
        "|---|---|---|---|---|",
    ]
    for name, origin, h in runs:
        lines.append(f"| {name} | {origin} | {100 * h['val_acc'][-1]:.3f} | {round(h['val_acc'][-1] * N_VAL)} | "
                     f"{h['val_loss'][-1]:.6f} |")

    lines += ["", "## Primera época en que difieren", "",
              "| Par | Primera época con alguna diferencia | train_loss | train_acc | val_loss | val_acc | "
              "|Δ train_loss| en esa época |",
              "|---|---|---|---|---|---|---|"]
    first_eps = []
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            (na, _, a), (nb, _, b) = runs[i], runs[j]
            d = first_difference(a, b)
            first_eps.append(d["any"])
            fmt = lambda e: "—" if e is None else str(e)
            mag = "—" if d["any"] is None else f"{abs(a['train_loss'][d['any'] - 1] - b['train_loss'][d['any'] - 1]):.3e}"
            lines.append(f"| {na} vs {nb} | {fmt(d['any'])} | {fmt(d['train_loss'])} | {fmt(d['train_acc'])} | "
                         f"{fmt(d['val_loss'])} | {fmt(d['val_acc'])} | {mag} |")
    lines += ["", "Cada columna de métrica indica la primera época en que esa métrica difiere; — = idéntica en las 40.", ""]

    shown = sorted({1, 2, 3, 5, 10, 15, 20, 25, 30, 35, 40} | {e for e in first_eps if e})
    lines += ["## val_acc por época (%)", "", "| Época | " + " | ".join(n for n, _, _ in runs) + " |",
              "|---" * (len(runs) + 1) + "|"]
    for e in shown:
        lines.append(f"| {e} | " + " | ".join(f"{100 * h['val_acc'][e - 1]:.3f}" for _, _, h in runs) + " |")

    finals = [100 * h["val_acc"][-1] for _, _, h in runs]
    if all(e is None for e in first_eps):
        verdict = "Las tres corridas son idénticas en las cuatro métricas y en las 40 épocas."
    else:
        verdict = (f"Las corridas no son idénticas: la primera diferencia aparece en la época "
                   f"{min(e for e in first_eps if e)}. El val_acc final va de {min(finals):.3f}% a "
                   f"{max(finals):.3f}% (rango de {max(finals) - min(finals):.3f} puntos).")
    lines += ["", "## Resultado", "", verdict, ""]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
