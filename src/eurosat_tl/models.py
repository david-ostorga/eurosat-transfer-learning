"""Los cinco brazos del inciso a) (especificación 4.c, 4.e, 4.f y 4.g).

Para cada brazo, este módulo define:
- el modelo (SimpleCNN3 o ResNet-18 con una capa lineal nueva de 10 clases);
- qué parámetros se entrenan (requires_grad);
- qué módulos BatchNorm van en modo train (set_train_mode reemplaza a model.train());
- los grupos de learning rate de AdamW (en los fine-tunings, la capa lineal a 10x);
- la normalización de entrada ("imagenet" o "train_stats").

| Brazo          | Modelo                  | Se entrena       | BatchNorm en modo train | LR capa lineal |
|----------------|-------------------------|------------------|-------------------------|----------------|
| scratch        | SimpleCNN3, dropout 0.5 | todo             | (no tiene BatchNorm)    | = lr           |
| resnet_random  | ResNet-18 sin preentrenar | todo           | todas                   | = lr           |
| frozen         | ResNet-18 ImageNet      | solo fc          | ninguna (backbone eval) | = lr           |
| partial        | ResNet-18 ImageNet      | layer4 + fc      | solo las de layer4      | 10 x lr        |
| full           | ResNet-18 ImageNet      | todo             | todas                   | 10 x lr        |
"""
from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn
from torchvision.models import ResNet18_Weights, resnet18

NUM_CLASSES = 10
HEAD_NAME = "fc"
PRETRAINED_WEIGHTS = ResNet18_Weights.IMAGENET1K_V1  # el único peso de ImageNet de resnet18 en torchvision


@dataclass(frozen=True)
class ArmSpec:
    name: str
    model: str                       # "simplecnn3" | "resnet18"
    pretrained: bool
    norm: str                        # "imagenet" | "train_stats"
    trainable: tuple[str, ...] | None  # hijos directos del modelo que se entrenan; None = todos
    head_lr_mult: float              # LR de fc = head_lr_mult * lr (solo en los fine-tunings es 10)
    head_init_from: str | None       # brazo del que se carga fc entrenada (Kumar et al., 2022)
    lr_grid: tuple[float, ...]       # cuadrícula de búsqueda (especificación 4.e)


ARMS: dict[str, ArmSpec] = {
    "scratch": ArmSpec("scratch", "simplecnn3", False, "train_stats", None, 1.0, None, (3e-4, 1e-3, 3e-3)),
    "resnet_random": ArmSpec("resnet_random", "resnet18", False, "imagenet", None, 1.0, None, (3e-4, 1e-3, 3e-3)),
    "frozen": ArmSpec("frozen", "resnet18", True, "imagenet", (HEAD_NAME,), 1.0, None, (1e-3, 3e-3, 1e-2)),
    "partial": ArmSpec("partial", "resnet18", True, "imagenet", ("layer4", HEAD_NAME), 10.0, "frozen",
                       (3e-5, 1e-4, 3e-4)),
    "full": ArmSpec("full", "resnet18", True, "imagenet", None, 10.0, "frozen", (3e-5, 1e-4, 3e-4)),
}


# ---------- modelos ----------

class SimpleCNN3(nn.Module):
    """SimpleCNN de la Tarea 6 con entrada de 3 canales y AdaptiveAvgPool2d(7) antes de la cabeza.

    A 224x224 los dos bloques conv dejan 64x56x56; el pooling adaptativo lo lleva a 64x7x7, así que
    la cabeza densa queda idéntica a la de la Tarea 6 (3136 -> 128 -> 10). 422,218 parámetros.
    """

    def __init__(self, num_classes=NUM_CLASSES, dropout_p=0.5):
        super().__init__()
        self.conv_layers = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1),   # -> 32x224x224
            nn.ReLU(),
            nn.MaxPool2d(2),                              # -> 32x112x112
            nn.Conv2d(32, 64, kernel_size=3, padding=1),  # -> 64x112x112
            nn.ReLU(),
            nn.MaxPool2d(2),                              # -> 64x56x56
        )
        self.pool = nn.AdaptiveAvgPool2d(7)               # -> 64x7x7
        self.classifier = nn.Sequential(
            nn.Flatten(),                                 # -> 3136
            nn.Linear(64 * 7 * 7, 128),
            nn.ReLU(),
            nn.Dropout(dropout_p),
            nn.Linear(128, num_classes),
        )

    def forward(self, x):
        return self.classifier(self.pool(self.conv_layers(x)))


def build_model(arm: str, load_pretrained: bool = True) -> nn.Module:
    """Construye el modelo del brazo, con requires_grad ya aplicado.

    La inicialización aleatoria (pesos de la ResNet aleatoria, fc nueva, SimpleCNN3) consume el RNG
    global de torch: quien llama fija la semilla antes (train.fit lo hace con set_seed).
    load_pretrained=False solo sirve para las pruebas (misma estructura, sin descargar pesos)."""
    spec = ARMS[arm]
    if spec.model == "simplecnn3":
        model = SimpleCNN3(dropout_p=0.5)
    else:
        model = resnet18(weights=PRETRAINED_WEIGHTS if (spec.pretrained and load_pretrained) else None)
        model.fc = nn.Linear(model.fc.in_features, NUM_CLASSES)  # capa lineal nueva de 10 clases
    apply_trainability(model, arm)
    return model


def count_params(model: nn.Module, trainable_only: bool = False) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad or not trainable_only)


# ---------- qué se entrena ----------

def _is_trainable_child(arm: str, child_name: str) -> bool:
    spec = ARMS[arm]
    return spec.trainable is None or child_name in spec.trainable


def apply_trainability(model: nn.Module, arm: str) -> None:
    """requires_grad=False en todo lo congelado del brazo."""
    for child_name, child in model.named_children():
        flag = _is_trainable_child(arm, child_name)
        for p in child.parameters():
            p.requires_grad_(flag)


# ---------- modo de BatchNorm ----------

def set_train_mode(model: nn.Module, arm: str) -> None:
    """Reemplaza a model.train(): pone en modo train solo lo que se entrena.

    frozen: todo el backbone en eval (sus BatchNorm no actualizan running_mean/var); solo fc en train.
    partial: layer4 y fc en train; conv1, bn1 y layer1-3 en eval.
    full, resnet_random y scratch: todo en train."""
    model.train()
    for child_name, child in model.named_children():
        if not _is_trainable_child(arm, child_name):
            child.eval()


def batchnorm_modes(model: nn.Module) -> dict[str, bool]:
    """{nombre del módulo BatchNorm: está en modo train}."""
    return {n: m.training for n, m in model.named_modules() if isinstance(m, nn.modules.batchnorm._BatchNorm)}


def expected_batchnorm_train(model: nn.Module, arm: str) -> dict[str, bool]:
    """Modo que debe tener cada BatchNorm durante el entrenamiento del brazo."""
    return {n: _is_trainable_child(arm, n.split(".")[0]) for n in batchnorm_modes(model)}


def check_batchnorm_modes(model: nn.Module, arm: str) -> dict:
    """Falla si algún BatchNorm no está en el modo esperado. Devuelve el conteo para el JSON."""
    observed, expected = batchnorm_modes(model), expected_batchnorm_train(model, arm)
    wrong = [n for n in observed if observed[n] != expected[n]]
    if wrong:
        raise AssertionError(f"[{arm}] BatchNorm en modo equivocado: {wrong[:5]}{'...' if len(wrong) > 5 else ''}")
    return {"n_batchnorm": len(observed), "n_train_mode": sum(observed.values())}


# ---------- grupos de learning rate ----------

def param_groups(model: nn.Module, arm: str, lr: float) -> list[dict]:
    """Grupos para AdamW. Solo entran parámetros con requires_grad.

    partial y full: {"backbone": lr, "head": 10 * lr}. frozen: {"head": lr}.
    scratch y resnet_random: {"all": lr}."""
    spec = ARMS[arm]
    trainable = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
    if spec.head_lr_mult == 1.0:
        name = "head" if arm == "frozen" else "all"
        groups = [{"name": name, "params": [p for _, p in trainable], "lr": lr}]
    else:
        head = [p for n, p in trainable if n.split(".")[0] == HEAD_NAME]
        body = [p for n, p in trainable if n.split(".")[0] != HEAD_NAME]
        groups = [{"name": "backbone", "params": body, "lr": lr},
                  {"name": "head", "params": head, "lr": spec.head_lr_mult * lr}]
    n_grouped = sum(len(g["params"]) for g in groups)
    if n_grouped != len(trainable) or any(len(g["params"]) == 0 for g in groups):
        raise AssertionError(f"[{arm}] grupos de parámetros incompletos o vacíos")
    return groups


# ---------- capa lineal inicial de los fine-tunings ----------

def head_state(model: nn.Module) -> dict[str, torch.Tensor]:
    """Pesos de fc (copia en CPU), para guardarlos del brazo congelado."""
    return {k: v.detach().cpu().clone() for k, v in getattr(model, HEAD_NAME).state_dict().items()}


def load_head(model: nn.Module, state: dict[str, torch.Tensor]) -> None:
    """Carga fc entrenada en el brazo congelado (misma semilla). strict=True: weight y bias."""
    getattr(model, HEAD_NAME).load_state_dict(state, strict=True)
