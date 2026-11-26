"""Reproducibilidad y trazabilidad: semillas, dispositivo explícito, entorno y hashes."""
from __future__ import annotations

import hashlib
import platform
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch

REPO_ROOT = Path(__file__).resolve().parents[2]


def set_seed(seed: int) -> None:
    """Igual que en la Tarea 6: random, numpy y torch (incluida CUDA)."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def resolve_device(name: str) -> torch.device:
    """Dispositivo explícito, sin fallback: si no está disponible, falla."""
    if name == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("Se pidió --device cuda pero torch.cuda.is_available() es False.")
        return torch.device("cuda")
    if name == "mps":
        if not (getattr(torch.backends, "mps", None) and torch.backends.mps.is_available()):
            raise RuntimeError("Se pidió --device mps pero MPS no está disponible.")
        return torch.device("mps")
    if name == "cpu":
        return torch.device("cpu")
    raise ValueError(f"Dispositivo desconocido: {name!r} (usa cuda, mps o cpu)")


def sync(device: torch.device) -> None:
    """Sincroniza antes de leer el reloj (la GPU es asíncrona)."""
    if device.type == "cuda":
        torch.cuda.synchronize()
    elif device.type == "mps":
        torch.mps.synchronize()


def backend_flags() -> dict:
    """Banderas numéricas por defecto de PyTorch (no se modifican; solo se registran)."""
    flags = {
        "cudnn_allow_tf32": torch.backends.cudnn.allow_tf32,
        "cuda_matmul_allow_tf32": torch.backends.cuda.matmul.allow_tf32,
        "float32_matmul_precision": torch.get_float32_matmul_precision(),
        "cudnn_benchmark": torch.backends.cudnn.benchmark,
        "cudnn_deterministic": torch.backends.cudnn.deterministic,
        "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
    }
    for key, getter in (
        ("cuda_matmul_fp32_precision", lambda: torch.backends.cuda.matmul.fp32_precision),
        ("cudnn_conv_fp32_precision", lambda: torch.backends.cudnn.conv.fp32_precision),
    ):
        try:
            flags[key] = getter()
        except AttributeError:
            pass
    return flags


def git_info() -> dict:
    def run(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    try:
        commit = run("rev-parse", "HEAD")
        dirty = bool(run("status", "--porcelain"))
    except (subprocess.CalledProcessError, FileNotFoundError):
        commit, dirty = None, None
    return {"git_commit": commit, "git_dirty": dirty}


def environment_info(device: torch.device) -> dict:
    import torchvision
    info = {
        "device": device.type,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "torch": torch.__version__,
        "torchvision": torchvision.__version__,
        "cuda": torch.version.cuda,
        "cudnn": torch.backends.cudnn.version() if torch.backends.cudnn.is_available() else None,
        "gpu_name": torch.cuda.get_device_name(0) if device.type == "cuda" else None,
        "backend_flags": backend_flags(),
    }
    info.update(git_info())
    return info


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
