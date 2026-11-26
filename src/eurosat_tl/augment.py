"""Aumentos del inciso b), aplicados POR MUESTRA.

Las transformaciones de torchvision.transforms.v2 aplicadas a un tensor (B,3,H,W) usan los
mismos parámetros aleatorios para todo el lote. Por eso PerSampleAugment recorre el lote y
aplica la transformación a cada imagen (3,H,W) por separado: cada una recibe su propio
flip, rotación, tono o recorte. Los parámetros salen del RNG global de torch, que fija
set_seed, así que la semilla controla los aumentos.

Todo se aplica sobre la imagen 64x64 en [0,1]; el resize a 224 va después (el recorte
hace su propio reescalado a 224, como RandomResizedCrop de la especificación).

apply_with_params() devuelve además los parámetros sorteados por imagen; __call__ (el que
usa el entrenamiento) es exactamente el mismo camino descartando los parámetros.
"""
from __future__ import annotations

from typing import Callable

import torch
from torch import nn
from torchvision.transforms import InterpolationMode
from torchvision.transforms import v2

from .preprocess import IMAGE_SIZE, resize_to_model

AUG_CONDITIONS = ("none", "flip_rot", "channel_swap", "hue", "crop")

# Parámetros exactos de la especificación (sección 4.c).
FLIP_P = 0.5
CHANNEL_SWAP_P = 0.5
HUE = 0.5
CROP_SCALE = (0.05, 0.15)
CROP_RATIO = (3 / 4, 4 / 3)

# Las 8 simetrías del cuadrado (grupo diédrico D4) sobre tensores (..., H, W).
# torch.rot90 con k=1 y dims=(-2,-1) gira en sentido antihorario.
D4_ELEMENTS: list[tuple[str, Callable[[torch.Tensor], torch.Tensor]]] = [
    ("identidad", lambda x: x),
    ("rot. 90° antihorario", lambda x: torch.rot90(x, 1, dims=(-2, -1))),
    ("rot. 180°", lambda x: torch.rot90(x, 2, dims=(-2, -1))),
    ("rot. 270° antihorario", lambda x: torch.rot90(x, 3, dims=(-2, -1))),
    ("flip H (espejo izq.-der.)", lambda x: torch.flip(x, dims=(-1,))),
    ("flip V (espejo arriba-abajo)", lambda x: torch.flip(x, dims=(-2,))),
    ("transpuesta (diagonal principal)", lambda x: x.transpose(-2, -1)),
    ("antitranspuesta (diagonal secundaria)", lambda x: torch.flip(x.transpose(-2, -1), dims=(-2, -1))),
]


def flip_rot(x: torch.Tensor, hflip: bool, vflip: bool, k: int) -> torch.Tensor:
    """Mismo orden que el aumento: flip H, después flip V, después rotación k*90° antihoraria."""
    if hflip:
        x = torch.flip(x, dims=(-1,))
    if vflip:
        x = torch.flip(x, dims=(-2,))
    return torch.rot90(x, k, dims=(-2, -1))


def d4_name(hflip: bool, vflip: bool, k: int) -> str:
    """Simetría neta (uno de los 8 elementos de D4) que resulta de componer los sorteos."""
    probe = torch.arange(9).view(3, 3)
    target = flip_rot(probe, hflip, vflip, k)
    for name, fn in D4_ELEMENTS:
        if torch.equal(fn(probe), target):
            return name
    raise AssertionError("La composición no es un elemento de D4")


class RandomFlipRot90(nn.Module):
    """Flip horizontal (p), flip vertical (p) y rotación de 0/90/180/270° al azar.

    Consume el RNG igual que v2.RandomHorizontalFlip, v2.RandomVerticalFlip (un torch.rand(1)
    cada uno; se aplica si es < p) y una rotación con torch.randint(0, 4)."""

    def __init__(self, p: float = FLIP_P):
        super().__init__()
        self.p = p

    def sample_and_apply(self, x: torch.Tensor) -> tuple[torch.Tensor, dict]:
        hflip = bool(torch.rand(1).item() < self.p)
        vflip = bool(torch.rand(1).item() < self.p)
        k = int(torch.randint(0, 4, (1,)).item())
        return flip_rot(x, hflip, vflip, k), {"hflip": hflip, "vflip": vflip, "rot90_k": k}

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.sample_and_apply(x)[0]


class RandomSwapRB(nn.Module):
    """Intercambia los canales R y B con probabilidad p."""

    def __init__(self, p: float = CHANNEL_SWAP_P):
        super().__init__()
        self.p = p

    def sample_and_apply(self, x: torch.Tensor) -> tuple[torch.Tensor, dict]:
        swap = bool(torch.rand(1).item() < self.p)
        return (x[[2, 1, 0]] if swap else x), {"swap_rb": swap}

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.sample_and_apply(x)[0]


def build_transform(condition: str) -> nn.Module | None:
    """Transformación para UNA imagen (3,64,64) en [0,1]."""
    if condition == "none":
        return None
    if condition == "flip_rot":
        return RandomFlipRot90(FLIP_P)
    if condition == "channel_swap":
        return RandomSwapRB(CHANNEL_SWAP_P)
    if condition == "hue":
        return v2.ColorJitter(hue=HUE)  # siempre aplicado (sin RandomApply)
    if condition == "crop":
        return v2.RandomResizedCrop(IMAGE_SIZE, scale=CROP_SCALE, ratio=CROP_RATIO,
                                    interpolation=InterpolationMode.BILINEAR, antialias=True)
    raise ValueError(f"Aumento desconocido: {condition!r}; opciones: {AUG_CONDITIONS}")


def _apply_one(transform: nn.Module, img: torch.Tensor) -> tuple[torch.Tensor, dict]:
    """Aplica la transformación a una imagen y devuelve los parámetros sorteados.
    Para transformaciones v2, forward() es exactamente make_params() + transform()."""
    if hasattr(transform, "sample_and_apply"):
        return transform.sample_and_apply(img)
    params = transform.make_params([img])
    return transform.transform(img, params), params


class PerSampleAugment:
    """Aplica la transformación imagen por imagen y devuelve el lote a 224x224."""

    def __init__(self, condition: str):
        if condition == "none":
            raise ValueError("Sin aumento no se construye PerSampleAugment (usa augmentation=None).")
        self.condition = condition
        self.transform = build_transform(condition)
        self.resizes_itself = condition == "crop"

    def apply_with_params(self, x: torch.Tensor) -> tuple[torch.Tensor, list[dict]]:
        if x.ndim != 4 or x.shape[1] != 3:
            raise AssertionError(f"Se esperaba un lote (B,3,H,W); llegó {tuple(x.shape)}")
        outs, params = zip(*(_apply_one(self.transform, x[i]) for i in range(x.shape[0])))
        out = torch.stack(outs)
        return (out if self.resizes_itself else resize_to_model(out)), list(params)

    def __call__(self, x: torch.Tensor) -> torch.Tensor:
        return self.apply_with_params(x)[0]

    def __repr__(self) -> str:
        return f"PerSampleAugment({self.condition}: {self.transform})"
