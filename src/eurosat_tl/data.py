"""EuroSAT RGB: descarga con torchvision y caché uint8 decodificado una sola vez.

El caché (data/eurosat_cache/) guarda las 27,000 imágenes como uint8 [N,3,64,64]
en el orden de torchvision.datasets.EuroSAT, más etiquetas y metadatos. Así ninguna
corrida vuelve a decodificar JPEG ni usa workers de DataLoader (spawn en Windows).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .repro import REPO_ROOT, sha256_file
from .splits import labels_checksum

DATA_ROOT = REPO_ROOT / "data"
CACHE_DIR = DATA_ROOT / "eurosat_cache"
IMAGE_SIZE_RAW = 64


def _cache_paths(cache_dir: Path) -> dict:
    return {
        "images": cache_dir / "images_uint8_nchw.npy",
        "labels": cache_dir / "labels_int64.npy",
        "meta": cache_dir / "meta.json",
    }


def build_cache(root: Path = DATA_ROOT, cache_dir: Path = CACHE_DIR, download: bool = True) -> None:
    from PIL import Image
    from torchvision.datasets import EuroSAT

    ds = EuroSAT(str(root), download=download)
    n = len(ds.samples)
    images = np.empty((n, 3, IMAGE_SIZE_RAW, IMAGE_SIZE_RAW), dtype=np.uint8)
    labels = np.empty(n, dtype=np.int64)
    rel_paths = []
    base = Path(ds.root)
    for i, (path, target) in enumerate(ds.samples):
        with Image.open(path) as im:
            arr = np.asarray(im.convert("RGB"))
        if arr.shape != (IMAGE_SIZE_RAW, IMAGE_SIZE_RAW, 3):
            raise ValueError(f"{path}: forma {arr.shape}, se esperaba 64x64x3")
        images[i] = arr.transpose(2, 0, 1)
        labels[i] = target
        rel_paths.append(Path(path).relative_to(base).as_posix())

    cache_dir.mkdir(parents=True, exist_ok=True)
    p = _cache_paths(cache_dir)
    np.save(p["images"], images)
    np.save(p["labels"], labels)
    meta = {
        "source": "torchvision.datasets.EuroSAT",
        "n_images": n,
        "class_to_idx": ds.class_to_idx,
        "labels_sha256": labels_checksum(labels),
        "images_npy_sha256": sha256_file(p["images"]),
        "files": rel_paths,
    }
    with open(p["meta"], "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
        f.write("\n")


def load_eurosat(cache_dir: Path = CACHE_DIR, build_if_missing: bool = True,
                 verify_images_hash: bool = False) -> tuple[np.ndarray, np.ndarray, dict, dict]:
    """Devuelve (images uint8 [N,3,64,64], labels int64 [N], class_to_idx, meta)."""
    p = _cache_paths(cache_dir)
    if not all(x.exists() for x in p.values()):
        if not build_if_missing:
            raise FileNotFoundError(f"No existe el caché de EuroSAT en {cache_dir}")
        build_cache(cache_dir=cache_dir)
    with open(p["meta"], encoding="utf-8") as f:
        meta = json.load(f)
    if verify_images_hash and sha256_file(p["images"]) != meta["images_npy_sha256"]:
        raise RuntimeError("El caché de imágenes no coincide con su SHA-256 registrado.")
    images = np.load(p["images"], mmap_mode="r")
    labels = np.load(p["labels"])
    if labels_checksum(labels) != meta["labels_sha256"]:
        raise RuntimeError("El caché de etiquetas no coincide con su checksum.")
    return images, labels, meta["class_to_idx"], meta


def cache_exists(cache_dir: Path = CACHE_DIR) -> bool:
    return all(x.exists() for x in _cache_paths(cache_dir).values())
