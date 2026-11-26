"""Preprocesamiento común a los cinco brazos.

Camino de evaluación (val/test):  uint8 64x64 -> [0,1] -> resize 224 bilineal -> normalizar.
Camino de entrenamiento:           uint8 64x64 -> [0,1] -> aumento POR MUESTRA (opcional)
                                   -> resize 224 bilineal -> normalizar.
El resize va siempre después del aumento. eval_input no acepta aumento por diseño.
"""
from __future__ import annotations

import numpy as np
import torch
from torchvision.transforms import InterpolationMode
from torchvision.transforms.v2 import functional as TF

IMAGE_SIZE = 224
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
LUMA_WEIGHTS = (0.299, 0.587, 0.114)


def to_float01(x_uint8: torch.Tensor) -> torch.Tensor:
    if x_uint8.dtype != torch.uint8:
        raise TypeError(f"Se esperaba uint8, llegó {x_uint8.dtype}")
    return x_uint8.float().div_(255.0)


def resize_to_model(x: torch.Tensor) -> torch.Tensor:
    """Único resize del proyecto: bilineal (antialias=True; en ampliación no tiene efecto)."""
    return TF.resize(x, [IMAGE_SIZE, IMAGE_SIZE], interpolation=InterpolationMode.BILINEAR,
                     antialias=True)


def normalize(x: torch.Tensor, mean, std) -> torch.Tensor:
    m = torch.as_tensor(mean, dtype=x.dtype, device=x.device).view(1, 3, 1, 1)
    s = torch.as_tensor(std, dtype=x.dtype, device=x.device).view(1, 3, 1, 1)
    return (x - m) / s


def _check(x: torch.Tensor) -> torch.Tensor:
    if x.ndim != 4 or tuple(x.shape[1:]) != (3, IMAGE_SIZE, IMAGE_SIZE):
        raise AssertionError(f"Entrada al modelo con forma {tuple(x.shape)}; se esperaba (B,3,224,224)")
    if x.dtype != torch.float32:
        raise AssertionError(f"Entrada al modelo en {x.dtype}; se esperaba float32")
    return x


def eval_input(x_uint8: torch.Tensor, mean, std) -> torch.Tensor:
    """Validación y test: solo resize y normalización."""
    return _check(normalize(resize_to_model(to_float01(x_uint8)), mean, std))


def train_input(x_uint8: torch.Tensor, mean, std, augmentation=None) -> torch.Tensor:
    """Entrenamiento. `augmentation` (augment.PerSampleAugment) recibe [B,3,64,64] en [0,1]
    y devuelve [B,3,224,224]; sin aumento es idéntico a eval_input."""
    x = to_float01(x_uint8)
    x = resize_to_model(x) if augmentation is None else augmentation(x)
    return _check(normalize(x, mean, std))


@torch.no_grad()
def channel_stats(images_uint8, indices, device: torch.device | str = "cpu",
                  batch_size: int = 250) -> tuple[list[float], list[float]]:
    """Media y desviación estándar por canal de las imágenes `indices` tal como entran a
    la red antes de normalizar: [0,1] y redimensionadas a 224, sin aumento. Acumula en float64."""
    indices = np.asarray(indices)
    s = torch.zeros(3, dtype=torch.float64, device=device)
    s2 = torch.zeros(3, dtype=torch.float64, device=device)
    n = 0
    for start in range(0, len(indices), batch_size):
        chunk = np.sort(indices[start:start + batch_size])
        xb = torch.from_numpy(np.ascontiguousarray(images_uint8[chunk])).to(device)
        x = resize_to_model(to_float01(xb)).double()
        s += x.sum(dim=(0, 2, 3))
        s2 += (x * x).sum(dim=(0, 2, 3))
        n += x.shape[0] * x.shape[2] * x.shape[3]
    mean = s / n
    std = torch.sqrt(s2 / n - mean * mean)
    return mean.tolist(), std.tolist()


def luminance(images_uint8) -> np.ndarray:
    """Luminancia media de la imagen ORIGINAL 64x64 sin normalizar, escala 0-255:
    L = 0.299R + 0.587G + 0.114B promediada sobre todos los píxeles."""
    x = np.asarray(images_uint8, dtype=np.float64)
    w = np.asarray(LUMA_WEIGHTS).reshape(1, 3, 1, 1)
    return (x * w).sum(axis=1).mean(axis=(1, 2))


def tercile_thresholds(lum: np.ndarray, labels: np.ndarray, train_idx) -> dict[int, tuple[float, float]]:
    """Umbrales (q1/3, q2/3) por clase, calculados SOLO con las imágenes de train de esa clase."""
    train_idx = np.asarray(train_idx)
    out = {}
    for c in np.unique(labels[train_idx]):
        vals = lum[train_idx[labels[train_idx] == c]]
        q1, q2 = np.quantile(vals, [1 / 3, 2 / 3])
        out[int(c)] = (float(q1), float(q2))
    return out


def assign_tercile(lum: np.ndarray, labels: np.ndarray, thresholds: dict) -> np.ndarray:
    """0 = oscuro (L <= q1), 1 = medio (q1 < L <= q2), 2 = brillante (L > q2)."""
    q1 = np.array([thresholds[int(c)][0] for c in labels])
    q2 = np.array([thresholds[int(c)][1] for c in labels])
    return (lum > q1).astype(np.int64) + (lum > q2).astype(np.int64)
