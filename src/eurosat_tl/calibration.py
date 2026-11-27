"""Calibración en MNIST (sección 4.a de la especificación): receta y split de la Tarea 6 sin cambios.

Copia literal de reference/Tarea6_Solucion.ipynb. El código de esas celdas es idéntico en la
ejecución MPS (commit 48d8d78) y en la CUDA (commit fff3206):
- celda [2]: set_seed, sync, SEED
- celda [3]: count_params, SimpleCNN
- celda [4]: train_one_epoch, evaluate, run_experiment
- celda [6]: normalización, split 54,000/6,000 y small_data (build_small_data)
- celda [13]: el grid 3x3 y la fila de resumen de cada celda (run_grid, grid_row)

Adaptaciones, todas de infraestructura (ninguna toca la receta):
1. Datos en data/mnist/ (corrección B) en lugar de ../notebooks/data.
2. Dispositivo explícito: run_experiment ya no toma DEVICE = find_device() por defecto; si no
   recibe device, falla. find_device() no existe aquí.
3. Nada se ejecuta al importar: lo que la celda [6] hace a nivel de módulo lo hace
   build_small_data() cuando se llama.
4. De la celda [6] solo se construye lo que usa el grid (small_loader y val_loader). El test de
   MNIST y el loader de los 54,000 no se crean: el grid no los usa, y crearlos no consume el RNG
   global (random_split usa su propio generador y cada corrida empieza con set_seed).
5. Sin gráficas ni pandas: las tablas las arma scripts/calibrate_mnist.py.
"""
from __future__ import annotations

import random
import time

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms

from .repro import REPO_ROOT

MNIST_ROOT = REPO_ROOT / "data" / "mnist"  # adaptación 1


# ---------------------------
# Celda [2]: reproducibilidad (copia literal)
# ---------------------------
def set_seed(seed=1234):
    """Fija semillas para reproducibilidad (random, numpy, torch)."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def sync(device):
    """Sincroniza el dispositivo antes de leer el reloj (GPU = ejecucion asincrona)."""
    if device.type == "cuda":
        torch.cuda.synchronize()
    elif device.type == "mps" and hasattr(torch, "mps"):
        torch.mps.synchronize()


SEED = 1234


# ---------------------------
# Celda [3]: modelo (copia literal)
# ---------------------------
def count_params(model):
    """Cuenta parámetros entrenables."""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


class SimpleCNN(nn.Module):
    """CNN pequeña para MNIST: 2 bloques conv + cabeza densa.

    dropout_p controla el nn.Dropout entre la capa densa de 128 y la salida.
    Es el único hiperparámetro de arquitectura que variamos (ejercicio 2).
    """
    def __init__(self, num_classes=10, dropout_p=0.0):
        super().__init__()
        self.conv_layers = nn.Sequential(
            nn.Conv2d(1, 32, kernel_size=3, padding=1),   # -> 32x28x28
            nn.ReLU(),
            nn.MaxPool2d(2),                              # -> 32x14x14
            nn.Conv2d(32, 64, kernel_size=3, padding=1),  # -> 64x14x14
            nn.ReLU(),
            nn.MaxPool2d(2),                              # -> 64x7x7
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),                                 # -> 3136
            nn.Linear(64 * 7 * 7, 128),
            nn.ReLU(),
            nn.Dropout(dropout_p),
            nn.Linear(128, num_classes),
        )

    def forward(self, x):
        return self.classifier(self.conv_layers(x))


# ---------------------------
# Celda [4]: entrenamiento / evaluación / experimento
# (copia literal salvo el device explícito de run_experiment, adaptación 2)
# ---------------------------
def train_one_epoch(model, loader, optimizer, loss_fn, device):
    """Una pasada completa por el conjunto de entrenamiento."""
    model.train()
    running_loss, correct, total = 0.0, 0, 0
    for xb, yb in loader:
        xb, yb = xb.to(device), yb.to(device)
        logits = model(xb)
        loss = loss_fn(logits, yb)

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

        running_loss += loss.item() * xb.size(0)
        correct += (logits.argmax(dim=1) == yb).sum().item()
        total += xb.size(0)
    return running_loss / total, correct / total


def evaluate(model, loader, loss_fn, device):
    """Pérdida media y accuracy sobre un loader, sin gradientes."""
    model.eval()
    running_loss, correct, total = 0.0, 0, 0
    with torch.no_grad():
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            logits = model(xb)
            loss = loss_fn(logits, yb)
            running_loss += loss.item() * xb.size(0)
            correct += (logits.argmax(dim=1) == yb).sum().item()
            total += xb.size(0)
    return running_loss / total, correct / total


def run_experiment(model_class,
                   model_kwargs,
                   train_loader,
                   val_loader,
                   optimizer_name="SGD_mom",
                   lr=1e-2,
                   weight_decay=0.0,
                   momentum=0.9,
                   epochs=30,
                   device=None,
                   seed=SEED,
                   label="",
                   log_every=10):
    """Entrena un modelo y devuelve (modelo, history).

    history incluye train/val loss y accuracy por época y 'epoch_time'
    (segundos por época: entrenamiento + evaluación, con el device sincronizado).
    set_seed(seed) antes de instanciar garantiza la MISMA inicialización y el
    MISMO orden de shuffling en todas las configuraciones comparadas.
    """
    if device is None:  # adaptación 2: el notebook usaba device=DEVICE (find_device())
        raise ValueError("run_experiment necesita un device explícito (cuda, mps o cpu).")
    set_seed(seed)
    model = model_class(**model_kwargs).to(device)
    loss_fn = nn.CrossEntropyLoss()

    if optimizer_name == "SGD":
        optimizer = torch.optim.SGD(model.parameters(), lr=lr, momentum=0.0, weight_decay=weight_decay)
    elif optimizer_name == "SGD_mom":
        optimizer = torch.optim.SGD(model.parameters(), lr=lr, momentum=momentum, weight_decay=weight_decay)
    elif optimizer_name == "Adam":
        optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    else:
        raise ValueError("optimizer_name desconocido")

    print(f"[{label}] {model.__class__.__name__} params={count_params(model)} "
          f"opt={optimizer_name} lr={lr} wd={weight_decay} epochs={epochs}")

    history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": [], "epoch_time": []}
    for ep in range(1, epochs + 1):
        sync(device)
        t0 = time.perf_counter()
        tr_loss, tr_acc = train_one_epoch(model, train_loader, optimizer, loss_fn, device)
        va_loss, va_acc = evaluate(model, val_loader, loss_fn, device)
        sync(device)
        dt = time.perf_counter() - t0

        history["train_loss"].append(tr_loss)
        history["train_acc"].append(tr_acc)
        history["val_loss"].append(va_loss)
        history["val_acc"].append(va_acc)
        history["epoch_time"].append(dt)

        if ep == 1 or ep % log_every == 0 or ep == epochs:
            print(f"  ep {ep:>3}/{epochs}  tr_loss={tr_loss:.4f} tr_acc={100*tr_acc:5.2f}%  "
                  f"val_loss={va_loss:.4f} val_acc={100*va_acc:5.2f}%  ({dt:.2f}s)")

    history["mean_epoch_time"] = float(np.mean(history["epoch_time"]))
    history["total_time"] = float(np.sum(history["epoch_time"]))
    print(f"[{label}] tiempo medio/época = {history['mean_epoch_time']:.2f}s  "
          f"total = {history['total_time']:.1f}s  val_acc final = {100*history['val_acc'][-1]:.2f}%")
    return model, history


# ---------------------------
# Celda [6]: datos, splits y loaders (mismas líneas, dentro de una función: adaptación 3)
# ---------------------------
MEAN, STD = 0.1307, 0.3081
BATCH_SMALL, EPOCHS_SMALL = 64, 40
N_SMALL = 2000
VAL_BATCH = 256  # batch_size=256 del val_loader de la celda [6]


def build_small_data(data_root=MNIST_ROOT, download=True):
    """Split 90/10 con random_split y semilla 1234, small_data = primeros 2,000 índices del train.

    Devuelve un dict con train_full, train_split, val_split, small_idx, small_loader y val_loader.
    """
    tfms_plain = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize((MEAN,), (STD,)),
    ])

    train_full = datasets.MNIST(root=str(data_root), train=True, download=download, transform=tfms_plain)

    n_total = len(train_full)
    n_val = int(0.1 * n_total)
    n_tr = n_total - n_val
    train_split, val_split = torch.utils.data.random_split(
        train_full, [n_tr, n_val], generator=torch.Generator().manual_seed(SEED)
    )

    # num_workers=0: evita que el arranque de procesos hijo distorsione los tiempos por época
    val_loader = DataLoader(val_split, batch_size=VAL_BATCH, shuffle=False, num_workers=0)

    # small_data: los primeros N_SMALL índices del split de train (ya barajados)
    small_idx = list(train_split.indices[:N_SMALL])
    small_ds = Subset(train_full, small_idx)
    small_loader = DataLoader(small_ds, batch_size=BATCH_SMALL, shuffle=True, num_workers=0)

    return {
        "train_full": train_full,
        "train_split": train_split,
        "val_split": val_split,
        "small_idx": small_idx,
        "small_loader": small_loader,
        "val_loader": val_loader,
    }


def small_data_class_counts(data) -> list[int]:
    """La línea de verificación de la celda [6]: np.bincount de las etiquetas de small_data."""
    train_full, small_idx = data["train_full"], data["small_idx"]
    return np.bincount([train_full.targets[i].item() for i in small_idx]).tolist()


# ---------------------------
# Celda [13]: grid dropout_p x weight_decay sobre small_data
# ---------------------------
DROPOUTS = [0.0, 0.2, 0.5]
WDS = [0.0, 1e-4, 1e-3]
LR = 1e-2
MOMENTUM = 0.9
OPTIMIZER_NAME = "SGD_mom"


def cell_key(p, wd):
    return f"p={p}, wd={wd:g}"


def grid_row(p, wd, h):
    """Misma fila de resumen que la celda [13]."""
    return {
        "dropout_p": p,
        "weight_decay": wd,
        "val_acc_final": 100 * h["val_acc"][-1],
        "val_acc_ult5": 100 * float(np.mean(h["val_acc"][-5:])),
        "val_acc_max": 100 * max(h["val_acc"]),
        "val_loss_final": h["val_loss"][-1],
        "val_loss_min": min(h["val_loss"]),
        "ep_val_loss_min": int(np.argmin(h["val_loss"])) + 1,
        "train_acc_final": 100 * h["train_acc"][-1],
        "gap_pp": 100 * (h["train_acc"][-1] - h["val_acc"][-1]),
    }


def run_cell(p, wd, small_loader, val_loader, device, epochs=EPOCHS_SMALL):
    """Una celda del grid, con los mismos argumentos que la celda [13]."""
    _, h = run_experiment(
        SimpleCNN, {"dropout_p": p}, small_loader, val_loader,
        optimizer_name=OPTIMIZER_NAME, lr=LR, momentum=MOMENTUM, weight_decay=wd,
        epochs=epochs, device=device, seed=SEED, label=cell_key(p, wd), log_every=20,
    )
    return h


def grid_cells():
    """Orden de la celda [13]: dropout por fuera, weight decay por dentro."""
    return [(p, wd) for p in DROPOUTS for wd in WDS]


def recipe_dict():
    """La receta tal como está en este módulo, para compararla con configs/calibration_mnist.yaml."""
    return {
        "seed": SEED,
        "optimizer": OPTIMIZER_NAME,
        "lr": LR,
        "momentum": MOMENTUM,
        "batch_size": BATCH_SMALL,
        "epochs": EPOCHS_SMALL,
        "early_stopping": False,
        "val_batch_size": VAL_BATCH,
        "val_fraction": 0.1,
        "n_small": N_SMALL,
        "normalize_mean": MEAN,
        "normalize_std": STD,
        "num_workers": 0,
    }


def config_mismatches(cfg):
    """Diferencias entre el YAML y este módulo (lista vacía = coinciden)."""
    out = []
    for key, value in recipe_dict().items():
        if cfg["recipe"].get(key) != value:
            out.append(f"recipe.{key}: yaml={cfg['recipe'].get(key)!r} módulo={value!r}")
    if list(cfg["grid"]["dropout_p"]) != DROPOUTS:
        out.append(f"grid.dropout_p: yaml={cfg['grid']['dropout_p']} módulo={DROPOUTS}")
    if list(cfg["grid"]["weight_decay"]) != WDS:
        out.append(f"grid.weight_decay: yaml={cfg['grid']['weight_decay']} módulo={WDS}")
    return out
