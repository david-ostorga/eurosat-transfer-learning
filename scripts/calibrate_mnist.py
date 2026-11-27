"""Fase 2: calibración en MNIST con la receta y el split de la Tarea 6 (especificación 4.a).

Corre las 9 celdas del grid dropout_p x weight_decay sobre small_data, guarda un JSON por celda
en results/calibration/ y una tabla contra las dos ejecuciones de referencia del notebook
(MPS y CUDA). Criterio de la especificación: la celda p=0.5, wd=1e-3 debe quedar a 0.5 puntos
o menos de 96.77%.

Uso:
  uv run python scripts/calibrate_mnist.py --device cuda          # las 9 celdas (árbol limpio)
  uv run python scripts/calibrate_mnist.py --device cuda --smoke  # 1 celda, 2 épocas, a runs/smoke/
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from datetime import datetime, timezone

import numpy as np
import yaml

from eurosat_tl import calibration as C
from eurosat_tl.repro import REPO_ROOT, environment_info, git_info, resolve_device, sha256_bytes, sha256_file

SCHEMA_VERSION = 1
CONFIG_PATH = REPO_ROOT / "configs" / "calibration_mnist.yaml"
OUT_DIR = REPO_ROOT / "results" / "calibration"
SMOKE_DIR = REPO_ROOT / "runs" / "smoke" / "calibration"
SMOKE_EPOCHS = 2
N_VAL = 6000


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slug(p: float, wd: float) -> str:
    return f"p{p}_wd{wd:g}"


def data_fingerprint(data) -> dict:
    raw = C.MNIST_ROOT / "MNIST" / "raw"
    files = sorted(f for f in raw.iterdir() if f.is_file())
    return {
        "root": str(C.MNIST_ROOT.relative_to(REPO_ROOT)).replace("\\", "/"),
        "raw_sha256": {f.name: sha256_file(f) for f in files},
        "n_train_full": len(data["train_full"]),
        "n_train_split": len(data["train_split"]),
        "n_val": len(data["val_split"]),
        "n_small": len(data["small_idx"]),
        "small_idx_sha256": sha256_bytes(np.asarray(data["small_idx"], dtype="<i8").tobytes()),
        "val_idx_sha256": sha256_bytes(np.asarray(data["val_split"].indices, dtype="<i8").tobytes()),
        "small_data_class_counts": C.small_data_class_counts(data),
    }


def preflight(cfg, data, smoke: bool, allow_dirty: bool) -> dict:
    """Todo lo que debe cumplirse antes de entrenar; si algo falla, no se corre nada."""
    problems = C.config_mismatches(cfg)
    fp = data_fingerprint(data)
    if fp["small_data_class_counts"] != cfg["recipe"]["small_data_class_counts"]:
        problems.append(f"clases en small_data {fp['small_data_class_counts']} != "
                        f"{cfg['recipe']['small_data_class_counts']} (el split cambió)")
    if (fp["n_train_split"], fp["n_val"], fp["n_small"]) != (54000, N_VAL, 2000):
        problems.append(f"tamaños {fp['n_train_split']}/{fp['n_val']}/{fp['n_small']} != 54000/6000/2000")
    n_params = C.count_params(C.SimpleCNN(dropout_p=0.0))
    if n_params != cfg["recipe"]["n_params"]:
        problems.append(f"parámetros {n_params} != {cfg['recipe']['n_params']}")
    git = git_info()
    if not smoke and git["git_dirty"] and not allow_dirty:
        problems.append("el árbol de git tiene cambios sin commit (usa --allow-dirty solo para pruebas)")
    if problems:
        raise SystemExit("No se corre la calibración:\n  - " + "\n  - ".join(problems))
    print(f"small_data: {fp['small_data_class_counts']}  (train/val/small = "
          f"{fp['n_train_split']}/{fp['n_val']}/{fp['n_small']}, params = {n_params})")
    return fp


def references_for(cfg, index: int) -> dict:
    return {name: ref["val_acc_final"][index] for name, ref in cfg["references"].items()}


def run_one(cfg, index, p, wd, data, fp, device, env, smoke, out_dir, overwrite) -> dict:
    run_id = f"calib_mnist_{slug(p, wd)}_{device.type}" + ("_smoke" if smoke else "")
    path = out_dir / f"{run_id}.json"
    if path.exists() and not overwrite:
        raise SystemExit(f"Ya existe {path}; no se sobreescribe (usa --overwrite si de verdad quieres repetirla).")
    epochs = SMOKE_EPOCHS if smoke else C.EPOCHS_SMALL
    record = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "phase": "calibration",
        "smoke": smoke,
        "status": "running",
        "started_at": now(),
        "config": {"recipe": C.recipe_dict(), "dropout_p": p, "weight_decay": wd, "epochs": epochs,
                   "config_file": "configs/calibration_mnist.yaml",
                   "config_sha256": sha256_file(CONFIG_PATH)},
        "data": fp,
        "environment": env,
    }
    try:
        h = C.run_cell(p, wd, data["small_loader"], data["val_loader"], device, epochs=epochs)
    except BaseException as exc:  # interrupción o error: se documenta, no se omite (spec 6.f)
        record.update(status="failed", finished_at=now(),
                      failure={"type": type(exc).__name__, "message": str(exc),
                               "traceback": traceback.format_exc()})
        write_json(path, record)
        raise
    finite = all(math.isfinite(v) for k in ("train_loss", "val_loss") for v in h[k])
    row = C.grid_row(p, wd, h)
    refs = references_for(cfg, index)
    record.update(
        status="completed" if finite else "diverged",
        finished_at=now(),
        history=h,
        summary=row,
        val_correct_final=round(h["val_acc"][-1] * N_VAL),
        references_val_acc_final=refs,
        delta_vs_references_pp={k: row["val_acc_final"] - v for k, v in refs.items()},
    )
    write_json(path, record)
    return record


def write_json(path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def summary_table(cfg, records, device_type) -> tuple[str, dict]:
    chk = cfg["check"]
    lines = [
        f"| dropout_p | weight_decay | {device_type} (esta corrida) | MPS 48d8d78 | Δ vs MPS | "
        f"CUDA fff3206 | Δ vs CUDA |",
        "|---|---|---|---|---|---|---|",
    ]
    check = None
    for rec in records:
        s, refs = rec["summary"], rec["references_val_acc_final"]
        p, wd = s["dropout_p"], s["weight_decay"]
        ours = s["val_acc_final"]
        mark = " **(criterio)**" if (p, wd) == (chk["dropout_p"], chk["weight_decay"]) else ""
        lines.append(f"| {p} | {wd:g} | {ours:.3f}{mark} | {refs['mps']:.3f} | {ours - refs['mps']:+.3f} | "
                     f"{refs['cuda']:.3f} | {ours - refs['cuda']:+.3f} |")
        if mark:
            diff = ours - chk["expected_val_acc"]
            check = {"cell": {"dropout_p": p, "weight_decay": wd}, "val_acc_final": ours,
                     "expected": chk["expected_val_acc"], "diff_pp": diff,
                     "tolerance_pp": chk["tolerance_pp"], "passed": abs(diff) <= chk["tolerance_pp"]}
    return "\n".join(lines), check


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--device", required=True, choices=["cuda", "mps", "cpu"])
    ap.add_argument("--smoke", action="store_true", help="1 celda (p=0.5, wd=1e-3), 2 épocas, salida en runs/smoke/")
    ap.add_argument("--allow-dirty", action="store_true", help="permite correr con cambios sin commit (solo pruebas)")
    ap.add_argument("--overwrite", action="store_true", help="permite reemplazar JSON existentes")
    args = ap.parse_args()

    device = resolve_device(args.device)
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    data = C.build_small_data(download=True)
    fp = preflight(cfg, data, args.smoke, args.allow_dirty)
    env = environment_info(device)
    print(f"device={device.type} torch={env['torch']} gpu={env['gpu_name']} commit={env['git_commit']} "
          f"dirty={env['git_dirty']}\nbanderas: {env['backend_flags']}")

    out_dir = SMOKE_DIR if args.smoke else OUT_DIR
    cells = list(enumerate(C.grid_cells()))
    if args.smoke:
        cells = [(i, c) for i, c in cells if c == (cfg["check"]["dropout_p"], cfg["check"]["weight_decay"])]

    records = [run_one(cfg, i, p, wd, data, fp, device, env, args.smoke, out_dir, args.overwrite)
               for i, (p, wd) in cells]

    table, check = summary_table(cfg, records, device.type)
    print("\n" + table)
    if args.smoke:
        print(f"\n(smoke: {SMOKE_EPOCHS} épocas; los números no son comparables con las referencias)")
        return 0

    summary = {
        "schema_version": SCHEMA_VERSION,
        "phase": "calibration",
        "device": device.type,
        "environment": env,
        "data": fp,
        "runs": [r["run_id"] for r in records],
        "statuses": {r["run_id"]: r["status"] for r in records},
        "rows": [r["summary"] for r in records],
        "references": cfg["references"],
        "check": check,
        "total_time_s": sum(r["history"]["total_time"] for r in records),
    }
    write_json(out_dir / f"summary_{device.type}.json", summary)
    md = (f"# Calibración en MNIST ({device.type})\n\n"
          f"val_acc final (%) en la época 40, validación de {N_VAL} imágenes. Commit {env['git_commit']}, "
          f"torch {env['torch']}, {env['gpu_name']}.\n\n{table}\n\n"
          f"Criterio: |{check['val_acc_final']:.3f} − {check['expected']}| = {abs(check['diff_pp']):.3f} pp "
          f"{'≤' if check['passed'] else '>'} {check['tolerance_pp']} → "
          f"{'PASA' if check['passed'] else 'NO PASA'}\n")
    with open(out_dir / f"summary_{device.type}.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    print(f"\nCriterio: {check['val_acc_final']:.3f} vs {check['expected']} → Δ = {check['diff_pp']:+.3f} pp "
          f"({'PASA' if check['passed'] else 'NO PASA'})")
    return 0 if check["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
