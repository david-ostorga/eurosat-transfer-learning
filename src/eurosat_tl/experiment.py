"""Corrida de EuroSAT de punta a punta, evaluación de test y búsqueda de learning rate.

Lo usan scripts/train_run.py, scripts/lr_search.py y scripts/evaluate_test.py, para que haya una
sola implementación de cada paso.

Reglas que hace cumplir:
- el test nunca se evalúa durante el entrenamiento; evaluate_test() lo hace una sola vez por corrida,
  y en corridas no smoke solo si su LR es la elegida por la búsqueda (decisión 5);
- los fine-tunings cargan la fc del brazo congelado con la LR elegida y la misma semilla;
- una corrida fallida o interrumpida se conserva con otro nombre y se repite (especificación 6.f);
- si la LR elegida cae en un extremo, la búsqueda se detiene en "pending_extension" y solo se
  extiende un paso con aprobación explícita (--extend); si sigue en el extremo, queda como
  limitación (decisión 6).
"""
from __future__ import annotations

import math
import sys
import time
import traceback
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch
import yaml

from . import augment as AUG
from . import models as M
from . import results as R
from . import train as T
from .data import load_eurosat
from .metrics import classification_metrics, terciles_for
from .preprocess import IMAGE_SIZE
from .repro import REPO_ROOT, environment_info, sha256_file, sync
from .splits import load_splits

CONFIG_PATH = REPO_ROOT / "configs" / "eurosat.yaml"
B_ARMS = ("scratch", "full")  # brazos del inciso b) (especificación 4.h)
STOP_MARGIN = 0.01            # regla de alto: val_acc > train_acc_eval por más de 1 punto


class StopRuleTriggered(RuntimeError):
    """Regla de alto de la especificación: val_acc > train_acc_eval en la mejor época o por más de
    1 punto. La corrida queda guardada, pero nada sigue (ni test ni otras corridas) hasta revisarla."""


# ---------- configuración ----------

def config_mismatches(cfg: dict) -> list[str]:
    """Diferencias entre configs/eurosat.yaml y el código (models.ARMS, train.py, augment.py)."""
    out = []
    base = {"optimizer": "AdamW", "weight_decay": T.WEIGHT_DECAY, "loss": "cross_entropy",
            "batch_size": T.BATCH_SIZE, "drop_last": False, "lr_schedule": "constant",
            "max_epochs": T.MAX_EPOCHS, "patience": T.PATIENCE, "eval_batch_size": T.EVAL_BATCH_SIZE,
            "image_size": IMAGE_SIZE, "lr_search_seed": 0, "seeds": [0, 1, 2]}
    for k, v in base.items():
        if cfg["base"].get(k) != v:
            out.append(f"base.{k}: yaml={cfg['base'].get(k)!r} código={v!r}")
    if set(cfg["arms"]) != set(M.ARMS):
        out.append(f"arms: yaml={sorted(cfg['arms'])} código={sorted(M.ARMS)}")
    for name, spec in M.ARMS.items():
        c = cfg["arms"].get(name, {})
        expected = {"model": spec.model, "pretrained": spec.pretrained, "norm": spec.norm,
                    "trainable": "all" if spec.trainable is None else list(spec.trainable),
                    "head_lr_mult": spec.head_lr_mult, "head_init_from": spec.head_init_from,
                    "lr_grid": list(spec.lr_grid)}
        for k, v in expected.items():
            if c.get(k) != v:
                out.append(f"arms.{name}.{k}: yaml={c.get(k)!r} código={v!r}")
    a = cfg["augmentations"]
    pairs = [("flip_rot.flip_p", a["flip_rot"]["flip_p"], AUG.FLIP_P),
             ("channel_swap.p", a["channel_swap"]["p"], AUG.CHANNEL_SWAP_P),
             ("hue.hue", a["hue"]["hue"], AUG.HUE),
             ("crop.scale", a["crop"]["scale"], list(AUG.CROP_SCALE)),
             ("crop.ratio", a["crop"]["ratio"], list(AUG.CROP_RATIO))]
    for key, got, want in pairs:
        if not np.allclose(got, want, rtol=0, atol=1e-12):
            out.append(f"augmentations.{key}: yaml={got!r} código={want!r}")
    if list(a["arms"]) != list(B_ARMS):
        out.append(f"augmentations.arms: yaml={a['arms']} código={list(B_ARMS)}")
    return out


# ---------- contexto: datos en la GPU ----------

@dataclass
class Context:
    device: torch.device
    images: np.ndarray
    labels: np.ndarray
    splits_sha256: str
    labels_sha256: str
    train_idx: np.ndarray
    val_idx: np.ndarray
    test_idx: np.ndarray
    train_xy: tuple
    val_xy: tuple
    env: dict
    config_sha256: str
    subset_per_class: int | None


def _subset(idx: np.ndarray, labels: np.ndarray, k: int) -> np.ndarray:
    """Las primeras k de cada clase (en orden de índice). Solo para smoke."""
    idx = np.sort(idx)
    return np.sort(np.concatenate([idx[labels[idx] == c][:k] for c in np.unique(labels[idx])]))


def load_context(device: torch.device, subset_per_class: int | None = None) -> Context:
    cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    mism = config_mismatches(cfg)
    if mism:
        raise SystemExit("configs/eurosat.yaml no coincide con el código:\n  - " + "\n  - ".join(mism))
    images, labels, _, meta = load_eurosat(build_if_missing=False)
    splits, splits_sha = load_splits(labels=labels)
    tr, va, te = (np.asarray(splits["indices"][k]) for k in ("train", "val", "test"))
    if subset_per_class:
        tr, va, te = (_subset(i, labels, subset_per_class) for i in (tr, va, te))
    env = environment_info(device)  # el estado de git se captura una vez, al inicio del script
    env["git_code_dirty"] = R.git_code_dirty()  # cambios fuera de results/ (lo que bloquea)
    return Context(device, images, labels, splits_sha, meta["labels_sha256"], tr, va, te,
                   T.to_device(images, labels, tr, device), T.to_device(images, labels, va, device),
                   env, sha256_file(CONFIG_PATH), subset_per_class)


def preflight_final(ctx: Context, allow_dirty: bool = False) -> None:
    """Corridas que se reportan: --device cuda y sin cambios de código sin commit.
    Solo se ignora results/ (lo que escriben las corridas); cualquier otro cambio bloquea."""
    if ctx.device.type != "cuda":
        raise SystemExit("Los resultados finales salen solo de --device cuda (especificación 6.a).")
    if ctx.subset_per_class:
        raise SystemExit("--subset solo se permite con --smoke.")
    if ctx.env["git_code_dirty"] is not False and not allow_dirty:
        raise SystemExit("Hay cambios sin commit fuera de results/ (o git no responde); "
                         "haz commit antes de las corridas finales.")


# ---------- pesos preentrenados y cabeza inicial ----------

def pretrained_info() -> dict:
    path = Path(torch.hub.get_dir()) / "checkpoints" / Path(M.PRETRAINED_WEIGHTS.url).name
    return {"name": f"ResNet18_Weights.{M.PRETRAINED_WEIGHTS.name}", "url": M.PRETRAINED_WEIGHTS.url,
            "file": path.name, "sha256": sha256_file(path) if path.exists() else None}


def _load_checkpoint(run: dict) -> dict:
    path = REPO_ROOT / run["checkpoint"]["path"]
    if sha256_file(path) != run["checkpoint"]["sha256"]:
        raise RuntimeError(f"El checkpoint {path} no coincide con el SHA-256 registrado en {run['run_id']}")
    return torch.load(path, map_location="cpu", weights_only=True)


def frozen_head_source(seed: int, smoke: bool) -> tuple[dict, dict]:
    """fc del brazo congelado con la LR elegida y la misma semilla (Kumar et al., 2022).
    En smoke, si no hay selección, usa la única corrida smoke del congelado con esa semilla."""
    sel_path = R.selection_path("frozen", smoke)
    if sel_path.exists() and R.read_json(sel_path)["status"] == "final":
        lr = R.read_json(sel_path)["chosen_lr"]
        path = R.run_path("frozen", lr, seed, "none", smoke)
    elif smoke:
        found = sorted(R.run_dir("a", True).glob(f"frozen__lr*__s{seed}__none.json"))
        if len(found) != 1:
            raise SystemExit(f"Smoke: se necesita exactamente una corrida smoke del congelado con semilla {seed}.")
        path = found[0]
    else:
        raise SystemExit("Falta la selección final de LR del brazo congelado (corre lr_search.py --arm frozen).")
    if not path.exists():
        raise SystemExit(f"Falta la corrida del congelado {path.name} (semilla {seed}).")
    run = R.read_json(path)
    if run["status"] != "completed":
        raise SystemExit(f"La corrida del congelado {run['run_id']} no está completa.")
    state = _load_checkpoint(run)
    head = {k[len("fc."):]: v for k, v in state.items() if k.startswith("fc.")}
    return head, {"run_id": run["run_id"], "lr": run["config"]["lr"], "checkpoint_sha256": run["checkpoint"]["sha256"]}


# ---------- regla de alto ----------

def stop_rule_epochs(history: dict, best_epoch: int) -> list[dict]:
    """Épocas con val_acc > train_acc_eval que ameritan detenerse: la mejor época, o una brecha de
    más de 1 punto. (Todas las épocas con val > train quedan además en summary["flags"].)"""
    out = []
    for e, (va, tr) in enumerate(zip(history["val_acc"], history["train_acc_eval"]), start=1):
        # 1e-9: una brecha de exactamente 1 punto (p. ej. 2400/3000 - 1580/2000) no es "más de 1 punto"
        if va > tr and (e == best_epoch or va - tr > STOP_MARGIN + 1e-9):
            out.append({"epoch": e, "val_acc": va, "train_acc_eval": tr, "gap_pp": 100 * (va - tr),
                        "is_best_epoch": e == best_epoch})
    return out


def enforce_stop_rule(path: Path, acknowledged: tuple[str, ...] = ()) -> None:
    """Falla si la corrida disparó la regla de alto y no fue revisada. --ack-stop-rule RUN_ID (después
    de revisarla contigo) la marca como revisada en su JSON."""
    run = R.read_json(path)
    rule = run.get("stop_rule") or {}
    if not rule.get("triggered") or rule.get("acknowledged"):
        return
    if run["run_id"] in acknowledged:
        rule.update(acknowledged=True, acknowledged_at=R.now(), acknowledged_argv=sys.argv)
        run["stop_rule"] = rule
        R.write_json(path, run)
        return
    detail = "; ".join(f"época {t['epoch']}: val {100 * t['val_acc']:.2f}% > train(eval) "
                       f"{100 * t['train_acc_eval']:.2f}% ({t['gap_pp']:+.2f} pp"
                       f"{', mejor época' if t['is_best_epoch'] else ''})" for t in rule["triggered"])
    raise StopRuleTriggered(f"REGLA DE ALTO en {run['run_id']}: {detail}. Se detiene todo hasta revisarla "
                            f"(después: --ack-stop-rule {run['run_id']}).")


# ---------- una corrida ----------

def execute_run(ctx: Context, arm: str, lr: float, seed: int, aug: str = "none", smoke: bool = False,
                epochs: int | None = None, log=print) -> dict:
    spec = M.ARMS[arm]
    if aug != "none" and arm not in B_ARMS:
        raise SystemExit(f"El inciso b) solo usa {B_ARMS}; no {arm}.")
    path, ckpt = R.run_path(arm, lr, seed, aug, smoke), R.checkpoint_path(arm, lr, seed, aug, smoke)
    if path.exists():
        old = R.read_json(path)
        if old["status"] == "completed":
            raise SystemExit(f"Ya existe una corrida completa: {path.name}")
        # fallida o interrumpida: se conserva y se repite con la misma semilla (especificación 6.f)
        kept = path.with_name(f"{path.stem}.{old['status']}.{old['started_at'].replace(':', '')}.json")
        path.rename(kept)
        log(f"La corrida anterior ({old['status']}) quedó como {kept.name}; se repite con la misma semilla.")

    head_state, head_info = frozen_head_source(seed, smoke) if spec.head_init_from else (None, None)
    mean, std = T.arm_normalization(arm, ctx.images, ctx.train_idx)
    augmentation = None if aug == "none" else AUG.PerSampleAugment(aug)
    record = {
        "schema_version": R.SCHEMA_VERSION,
        "run_id": R.run_id(arm, lr, seed, aug),
        "phase": R.phase_for(aug),
        "smoke": smoke,
        "status": "running",
        "started_at": R.now(),
        "argv": sys.argv,
        "config": {
            "arm": arm, "arm_spec": asdict(spec), "lr": lr, "seed": seed, "aug": aug,
            "aug_repr": repr(augmentation) if augmentation else None,
            "optimizer": "AdamW", "weight_decay": T.WEIGHT_DECAY, "batch_size": T.BATCH_SIZE,
            "drop_last": False, "max_epochs": epochs or T.MAX_EPOCHS, "patience": T.PATIENCE,
            "image_size": IMAGE_SIZE, "norm": spec.norm, "norm_mean": mean, "norm_std": std,
            "head_init": head_info, "subset_per_class": ctx.subset_per_class,
            "config_file": "configs/eurosat.yaml", "config_sha256": ctx.config_sha256,
            "dtype": "float32", "amp": False,
        },
        "data": {"splits_sha256": ctx.splits_sha256, "labels_sha256": ctx.labels_sha256,
                 "dataset_size": int(len(ctx.labels)), "n_train": int(len(ctx.train_idx)),
                 "n_val": int(len(ctx.val_idx)), "n_test": int(len(ctx.test_idx))},
        "environment": ctx.env,
        "test": None,
    }
    R.write_json(path, record)  # constancia de que empezó
    try:
        out = T.fit(arm, lr, seed, ctx.train_xy, ctx.val_xy, mean, std, augmentation, head_state,
                    max_epochs=epochs or T.MAX_EPOCHS, log=log)
    except BaseException as exc:
        status = ("failed_nan" if isinstance(exc, T.DivergenceError)
                  else "interrupted" if isinstance(exc, KeyboardInterrupt) else "failed")
        record.update(status=status, finished_at=R.now(),
                      failure={"type": type(exc).__name__, "message": str(exc),
                               "epoch": getattr(exc, "epoch", None), "traceback": traceback.format_exc()})
        R.write_json(path, record)
        raise
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    torch.save({k: v.detach().cpu() for k, v in out["model"].state_dict().items()}, ckpt)
    summary = dict(out["summary"])
    # segundos por época reportados = mediana de (entrenamiento + validación); la primera época del
    # proceso puede incluir el calentamiento de CUDA. La pasada extra de train va aparte.
    summary["median_epoch_time_s"] = float(np.median(out["history"]["epoch_time_s"]))
    summary["median_train_eval_time_s"] = float(np.median(out["history"]["train_eval_time_s"]))
    record.update(
        status="completed",
        finished_at=R.now(),
        history=out["history"],
        summary=summary,
        stop_rule={"margin": STOP_MARGIN,
                   "triggered": stop_rule_epochs(out["history"], summary["best_epoch"]),
                   "acknowledged": False},
        lr_by_group=out["history"]["lr"][0],
        checkpoint={"path": ckpt.relative_to(REPO_ROOT).as_posix(), "sha256": sha256_file(ckpt)},
        pretrained_weights=pretrained_info() if spec.pretrained else None,
    )
    R.write_json(path, record)
    if not smoke:
        enforce_stop_rule(path)  # si se dispara, lanza StopRuleTriggered y el script se detiene
    elif record["stop_rule"]["triggered"]:
        log(f"(smoke) la regla de alto se habría disparado: {record['stop_rule']['triggered']}")
    return record


# ---------- test ----------

def _chosen_lr(arm: str, smoke: bool) -> float | None:
    p = R.selection_path(arm, smoke)
    if not p.exists():
        return None
    sel = R.read_json(p)
    return sel["chosen_lr"] if sel["status"] == "final" else None


def evaluate_test(ctx: Context, path: Path, log=print) -> dict:
    """Evalúa el test UNA vez sobre la mejor época guardada y lo escribe en el JSON de la corrida."""
    run = R.read_json(path)
    npz = path.with_name(f"{path.stem}__test_pred.npz")
    if run["smoke"]:
        raise SystemExit(f"{run['run_id']} es smoke: el smoke nunca evalúa test.")
    if run["status"] != "completed":
        raise SystemExit(f"{run['run_id']}: status {run['status']}, no se evalúa test.")
    if run["test"] is not None or npz.exists():
        raise SystemExit(f"{run['run_id']} ya tiene test (campo test o {npz.name}); se evalúa una sola vez.")
    problems = R.final_run_problems(run, ctx.splits_sha256)
    if problems:
        raise SystemExit(f"{run['run_id']} no es una corrida final válida: {problems}")
    if run["environment"]["device"] != ctx.device.type:
        raise SystemExit("El test se evalúa en el mismo dispositivo en que se entrenó.")
    chosen = _chosen_lr(run["config"]["arm"], smoke=False)
    if chosen is None or run["config"]["lr"] != chosen:
        raise SystemExit(f"{run['run_id']}: solo se evalúa test con la LR elegida por la búsqueda "
                         f"(elegida: {chosen}).")
    enforce_stop_rule(path)  # una corrida con la regla de alto sin revisar no llega al test
    arm = run["config"]["arm"]
    model = M.build_model(arm)
    model.load_state_dict(_load_checkpoint(run), strict=True)
    model = model.to(ctx.device)
    test_xy = T.to_device(ctx.images, ctx.labels, ctx.test_idx, ctx.device)
    sync(ctx.device); t0 = time.perf_counter()
    ev = T.evaluate(model, *test_xy, run["config"]["norm_mean"], run["config"]["norm_std"])
    sync(ctx.device); test_time = time.perf_counter() - t0
    idx = np.sort(ctx.test_idx)
    tercile, thresholds = terciles_for(ctx.images, ctx.labels, ctx.train_idx, idx)
    y = ctx.labels[idx]
    metrics = classification_metrics(y, ev["pred"], tercile)
    np.savez_compressed(npz, index=idx, y=y, pred=ev["pred"], tercile=tercile)
    run["test"] = {**metrics, "loss": ev["loss"], "test_time_s": test_time, "evaluated_at": R.now(),
                   "tercile_thresholds": {str(k): v for k, v in thresholds.items()},
                   "predictions_file": npz.relative_to(REPO_ROOT).as_posix(),
                   "predictions_sha256": sha256_file(npz),
                   "git_at_test": {"git_commit": ctx.env["git_commit"], "git_dirty": ctx.env["git_dirty"],
                                   "git_code_dirty": ctx.env["git_code_dirty"]}}
    R.write_json(path, run)
    log(f"[test] {run['run_id']}: acc={100 * metrics['acc']:.2f}%  F1 macro={metrics['macro_f1']:.4f}  "
        f"({test_time:.1f}s, n={metrics['n']})")
    return run


# ---------- búsqueda de learning rate ----------

def _step(v: float, direction: int) -> float:
    """Un paso en la escala log 1-3-10: 3e-5 -> 1e-5 (abajo), 3e-4 -> 1e-3 (arriba)."""
    e = math.floor(math.log10(v) + 1e-9)
    mant = round(v / 10 ** e)
    if direction < 0:
        return float(f"{1 if mant == 3 else 3}e{e if mant == 3 else e - 1}")
    return float(f"{3 if mant == 1 else 1}e{e if mant == 1 else e + 1}")


def extend_grid(grid, edge: str) -> float:
    return _step(min(grid), -1) if edge == "low" else _step(max(grid), +1)


def lr_search(ctx: Context, arm: str, extend: str | None = None, smoke: bool = False,
              epochs: int | None = None, log=print, acknowledged: tuple[str, ...] = ()) -> dict:
    """Corre (o reutiliza) las LR de la cuadrícula con la semilla 0, aplica la regla de selección y,
    si la elección es final (y no es smoke), evalúa el test SOLO de la corrida elegida."""
    sel_path = R.selection_path(arm, smoke)
    prior = R.read_json(sel_path) if sel_path.exists() else None
    original = list(M.ARMS[arm].lr_grid)
    grid = list(original)
    if prior and prior["status"] == "final":
        raise SystemExit(f"La búsqueda de {arm} ya es final (LR {prior['chosen_lr']:g}).")
    if extend:
        if not prior or prior["status"] != "pending_extension" or prior["edge"] != extend:
            raise SystemExit(f"--extend {extend} solo procede si la búsqueda quedó en el extremo '{extend}'.")
        grid = sorted(grid + [extend_grid(original, extend)])
    summaries, run_ids = {}, {}
    for lr in grid:
        p = R.run_path(arm, lr, 0, "none", smoke)
        run = R.read_json(p) if p.exists() else None
        if run and run["status"] == "completed":
            log(f"[{arm}] lr={lr:g}: se reutiliza {p.name}")
            if not smoke:
                enforce_stop_rule(p, acknowledged)
        else:
            run = execute_run(ctx, arm, lr, 0, "none", smoke, epochs, log)
        summaries[lr], run_ids[f"{lr:g}"] = run["summary"], run["run_id"]
    s = T.select_lr(summaries, tuple(grid))
    if s["at_edge"] and not extend:
        status, limitation = "pending_extension", None
    elif s["at_edge"]:
        status = "final"
        limitation = (f"Tras extender la cuadrícula un paso ({extend}), la LR elegida ({s['chosen_lr']:g}) "
                      f"sigue en el extremo '{s['edge']}'. Se reporta como limitación (decisión 6).")
    else:
        status, limitation = "final", None
    selection = {
        "arm": arm, "seed": 0, "smoke": smoke, "status": status, "chosen_lr": s["chosen_lr"],
        "at_edge": s["at_edge"], "edge": s["edge"], "original_grid": original, "grid": grid,
        "extended": extend, "limitation": limitation, "decided_at": R.now(),
        "rule": "mayor val_acc (aciertos) en la mejor época; empate: menor val_loss",
        "table": {f"{lr:g}": v for lr, v in s["table"].items()}, "runs": run_ids,
    }
    R.write_json(sel_path, selection)
    if status == "final" and not smoke:
        # La única llamada a evaluate_test de la búsqueda: la corrida de la LR elegida (semilla 0).
        evaluate_test(ctx, R.run_path(arm, s["chosen_lr"], 0, "none", smoke), log)
    return selection
