"""Entrenamiento de EuroSAT (base común, especificación 4.b y 4.g).

AdamW (weight decay 1e-4), cross entropy, batch de 64, learning rate constante, hasta 30 épocas,
early stopping con paciencia de 5 sobre val_loss (min_delta = 0) y restauración de la mejor época.

Datos: las imágenes uint8 de 64x64 viven en la GPU; cada lote se preprocesa allí
(preprocess.train_input / eval_input). Sin DataLoader ni workers.

Orden de consumo del RNG en fit(): set_seed(seed) -> construir el modelo (pesos aleatorios y fc
nueva) -> por época, la permutación de train (torch.randperm en CPU) y los sorteos de los aumentos
(CPU) -> el dropout de la SimpleCNN3 usa el RNG de CUDA, también sembrado por set_seed.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np
import torch
from torch import nn

from . import models as M
from .preprocess import IMAGENET_MEAN, IMAGENET_STD, channel_stats, eval_input, train_input
from .repro import set_seed, sync

WEIGHT_DECAY = 1e-4
BATCH_SIZE = 64
MAX_EPOCHS = 30
PATIENCE = 5
EVAL_BATCH_SIZE = 256


class DivergenceError(RuntimeError):
    """Pérdida no finita (NaN o inf): la corrida se documenta como fallida (especificación 6.f)."""

    def __init__(self, epoch: int, batch: int, value: float):
        super().__init__(f"pérdida no finita ({value}) en la época {epoch}, lote {batch}")
        self.epoch, self.batch, self.value = epoch, batch, value


# ---------- datos en la GPU ----------

def to_device(images_uint8, labels, indices, device) -> tuple[torch.Tensor, torch.Tensor]:
    """Sube las imágenes `indices` (uint8 [n,3,64,64]) y sus etiquetas al dispositivo, en orden de índice."""
    idx = np.sort(np.asarray(indices))
    x = torch.from_numpy(np.ascontiguousarray(images_uint8[idx])).to(device)
    y = torch.from_numpy(np.asarray(labels)[idx].astype(np.int64)).to(device)
    return x, y


def arm_normalization(arm: str, images_uint8, train_idx) -> tuple[list[float], list[float]]:
    """ImageNet para los cuatro brazos ResNet; para scratch, media y desviación por canal de las
    2,000 imágenes de train a 224x224 y sin aumento (preprocess.channel_stats, en CPU y float64)."""
    if M.ARMS[arm].norm == "imagenet":
        return list(IMAGENET_MEAN), list(IMAGENET_STD)
    return channel_stats(images_uint8, train_idx, device="cpu")


# ---------- una época y evaluación ----------

def _group_grad_norms(groups: list[dict]) -> dict[str, float]:
    out = {}
    for g in groups:
        norms = [p.grad.detach().norm(2) for p in g["params"] if p.grad is not None]
        out[g["name"]] = float(torch.linalg.vector_norm(torch.stack(norms))) if norms else 0.0
    return out


def train_one_epoch(model, arm, x, y, mean, std, optimizer, loss_fn, epoch, augmentation=None,
                    batch_size=BATCH_SIZE) -> dict:
    """Una pasada por train en orden aleatorio (sin drop_last, como el DataLoader de la Tarea 6)."""
    M.set_train_mode(model, arm)
    bn = M.check_batchnorm_modes(model, arm)
    device = x.device
    n = x.shape[0]
    perm = torch.randperm(n).to(device)
    running_loss, correct, data_time = 0.0, 0, 0.0
    grad_norms: dict[str, list[float]] = {g["name"]: [] for g in optimizer.param_groups}
    for b, start in enumerate(range(0, n, batch_size)):
        idx = perm[start:start + batch_size]
        sync(device); t0 = time.perf_counter()
        xb = train_input(x[idx], mean, std, augmentation)
        sync(device); data_time += time.perf_counter() - t0
        yb = y[idx]

        logits = model(xb)
        loss = loss_fn(logits, yb)
        if not torch.isfinite(loss):
            raise DivergenceError(epoch, b, float(loss))
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        for name, value in _group_grad_norms(optimizer.param_groups).items():
            grad_norms[name].append(value)
        optimizer.step()

        running_loss += loss.item() * xb.shape[0]
        correct += (logits.argmax(dim=1) == yb).sum().item()
    return {
        "train_loss": running_loss / n,
        "train_acc_running": correct / n,
        "grad_norm_mean": {k: float(np.mean(v)) for k, v in grad_norms.items()},
        "grad_norm_max": {k: float(np.max(v)) for k, v in grad_norms.items()},
        "data_time_s": data_time,
        "batchnorm": bn,
    }


@torch.no_grad()
def evaluate(model, x, y, mean, std, batch_size=EVAL_BATCH_SIZE) -> dict:
    """model.eval() + no_grad, todo el conjunto (sin drop_last), sin aumento. Devuelve también las
    predicciones en el orden de `x` (orden de índice del dataset)."""
    model.eval()
    loss_fn = nn.CrossEntropyLoss(reduction="sum")
    total_loss, preds = 0.0, []
    for start in range(0, x.shape[0], batch_size):
        logits = model(eval_input(x[start:start + batch_size], mean, std))
        total_loss += loss_fn(logits, y[start:start + batch_size]).item()
        preds.append(logits.argmax(dim=1))
    pred = torch.cat(preds)
    correct = int((pred == y).sum().item())
    n = int(y.shape[0])
    return {"loss": total_loss / n, "acc": correct / n, "correct": correct, "n": n, "pred": pred.cpu().numpy()}


# ---------- early stopping ----------

@dataclass
class EarlyStopping:
    """Paciencia sobre val_loss: se detiene tras `patience` épocas seguidas sin bajar el mínimo.
    Mejora = estrictamente menor (min_delta = 0); en empate se queda la época anterior."""
    patience: int = PATIENCE
    best_loss: float = math.inf
    best_epoch: int = 0
    bad_epochs: int = 0
    best_state: dict | None = field(default=None, repr=False)

    def step(self, epoch: int, val_loss: float, model: nn.Module) -> bool:
        if val_loss < self.best_loss:
            self.best_loss, self.best_epoch, self.bad_epochs = val_loss, epoch, 0
            self.best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            self.bad_epochs += 1
        return self.bad_epochs >= self.patience


# ---------- corrida completa ----------

def fit(arm: str, lr: float, seed: int, train_xy, val_xy, mean, std, augmentation=None,
        head_init: dict | None = None, max_epochs: int = MAX_EPOCHS, log=print) -> dict:
    """Entrena un brazo y restaura la mejor época. Devuelve el modelo, la historia y el resumen."""
    x_tr, y_tr = train_xy
    x_va, y_va = val_xy
    device = x_tr.device
    spec = M.ARMS[arm]
    if (head_init is None) != (spec.head_init_from is None):
        raise ValueError(f"[{arm}] head_init {'requerido' if spec.head_init_from else 'no aplica'}")

    set_seed(seed)
    model = M.build_model(arm)
    if head_init is not None:
        M.load_head(model, head_init)
    model = model.to(device)
    groups = M.param_groups(model, arm, lr)
    optimizer = torch.optim.AdamW(groups, weight_decay=WEIGHT_DECAY)
    loss_fn = nn.CrossEntropyLoss()

    stopper = EarlyStopping()
    keys = ("train_loss", "train_acc_running", "train_acc_eval", "val_loss", "val_acc", "val_correct",
            "grad_norm_mean", "grad_norm_max", "lr", "epoch_time_s", "train_eval_time_s", "data_time_s",
            "batchnorm")
    history = {k: [] for k in keys}
    stopped_early = False
    for epoch in range(1, max_epochs + 1):
        sync(device); t0 = time.perf_counter()
        tr = train_one_epoch(model, arm, x_tr, y_tr, mean, std, optimizer, loss_fn, epoch, augmentation)
        va = evaluate(model, x_va, y_va, mean, std)
        sync(device); dt = time.perf_counter() - t0
        # train en modo eval y sin aumento, para la regla de alto (val > train sin explicación)
        t1 = time.perf_counter()
        tr_eval = evaluate(model, x_tr, y_tr, mean, std)
        sync(device); dt_eval = time.perf_counter() - t1

        for k in ("train_loss", "train_acc_running", "grad_norm_mean", "grad_norm_max", "data_time_s", "batchnorm"):
            history[k].append(tr[k])
        history["train_acc_eval"].append(tr_eval["acc"])
        history["val_loss"].append(va["loss"])
        history["val_acc"].append(va["acc"])
        history["val_correct"].append(va["correct"])
        history["lr"].append({g["name"]: g["lr"] for g in optimizer.param_groups})
        history["epoch_time_s"].append(dt)
        history["train_eval_time_s"].append(dt_eval)
        log(f"  [{arm} lr={lr:g} s={seed}] ep {epoch:>2}  tr_loss={tr['train_loss']:.4f} "
            f"tr_acc={100 * tr['train_acc_running']:5.2f}% (eval {100 * tr_eval['acc']:5.2f}%)  "
            f"val_loss={va['loss']:.4f} val_acc={100 * va['acc']:5.2f}%  ({dt:.1f}s)")
        if stopper.step(epoch, va["loss"], model):
            stopped_early = True
            break

    model.load_state_dict(stopper.best_state)  # restaura la mejor época
    b = stopper.best_epoch - 1
    flags = [f"época {e + 1}: val_acc {100 * history['val_acc'][e]:.2f}% > train_acc_eval "
             f"{100 * history['train_acc_eval'][e]:.2f}%"
             for e in range(len(history["val_acc"])) if history["val_acc"][e] > history["train_acc_eval"][e]]
    summary = {
        "best_epoch": stopper.best_epoch,
        "epochs_run": len(history["val_loss"]),
        "stopped_early": stopped_early,
        "best_val_loss": history["val_loss"][b],
        "best_val_acc": history["val_acc"][b],
        "best_val_correct": history["val_correct"][b],
        "mean_epoch_time_s": float(np.mean(history["epoch_time_s"])),
        "total_time_s": float(np.sum(history["epoch_time_s"]) + np.sum(history["train_eval_time_s"])),
        "n_params_total": M.count_params(model),
        "n_params_trainable": M.count_params(model, trainable_only=True),
        "flags": flags,
    }
    return {"model": model, "history": history, "summary": summary}


# ---------- selección de learning rate ----------

def select_lr(results: dict[float, dict], grid: tuple[float, ...]) -> dict:
    """Regla de la especificación (4.g): mayor val_acc en la mejor época (la que restaura el early
    stopping); empate en aciertos -> menor val_loss. Compara aciertos enteros, no floats.
    `results[lr]` = summary de fit(). Indica si la elegida cae en un extremo de la cuadrícula."""
    missing = [lr for lr in grid if lr not in results]
    if missing:
        raise ValueError(f"faltan corridas para lr={missing}")
    chosen = min(grid, key=lambda lr: (-results[lr]["best_val_correct"], results[lr]["best_val_loss"]))
    ranked = sorted(grid)
    return {"chosen_lr": chosen,
            "at_edge": chosen in (ranked[0], ranked[-1]),
            "edge": "low" if chosen == ranked[0] else "high" if chosen == ranked[-1] else None,
            "table": {lr: {"best_val_acc": results[lr]["best_val_acc"],
                           "best_val_correct": results[lr]["best_val_correct"],
                           "best_val_loss": results[lr]["best_val_loss"],
                           "best_epoch": results[lr]["best_epoch"]} for lr in grid}}
