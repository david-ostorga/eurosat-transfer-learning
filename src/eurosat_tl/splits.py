"""Splits estratificados de EuroSAT: 200/300/1,500 por clase, semilla 0, guardados en splits.json.

splits.json se genera UNA vez (scripts/make_splits.py). Todo el código lee los splits
con load_splits(); ningún otro módulo divide los datos.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from .repro import REPO_ROOT, sha256_bytes, sha256_file

SPLITS_PATH = REPO_ROOT / "splits" / "splits.json"
SPLIT_SEED = 0
PER_CLASS = {"train": 200, "val": 300, "test": 1500}
SPLIT_NAMES = ("train", "val", "test")
EXPECTED_DATASET_SIZE = 27000
EXPECTED_NUM_CLASSES = 10
SCHEMA_VERSION = 1


def labels_checksum(labels) -> str:
    """SHA-256 del vector de etiquetas (int64 little-endian) en el orden del dataset."""
    return sha256_bytes(np.asarray(labels, dtype="<i8").tobytes())


def make_splits(labels, class_to_idx: dict, seed: int = SPLIT_SEED,
                per_class: dict = PER_CLASS) -> dict:
    """Por clase (en orden de índice de clase) se permutan sus índices una sola vez con un
    único generador y se cortan train [0:200], val [200:500] y test [500:2000]."""
    labels = np.asarray(labels, dtype=np.int64)
    rng = np.random.default_rng(seed)
    n_tr, n_va, n_te = (per_class[k] for k in SPLIT_NAMES)
    out = {k: [] for k in SPLIT_NAMES}
    for c in sorted(class_to_idx.values()):
        idx = np.flatnonzero(labels == c)  # orden ascendente del dataset
        if len(idx) < n_tr + n_va + n_te:
            raise ValueError(f"La clase {c} tiene {len(idx)} imágenes; se necesitan {n_tr + n_va + n_te}.")
        perm = rng.permutation(idx)
        out["train"].append(perm[:n_tr])
        out["val"].append(perm[n_tr:n_tr + n_va])
        out["test"].append(perm[n_tr + n_va:n_tr + n_va + n_te])
    indices = {k: sorted(int(i) for i in np.concatenate(v)) for k, v in out.items()}

    import torchvision
    counts = np.bincount(labels, minlength=len(class_to_idx))
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset": "torchvision.datasets.EuroSAT (RGB, 64x64)",
        "torchvision_version": torchvision.__version__,
        "dataset_size": int(len(labels)),
        "class_to_idx": dict(sorted(class_to_idx.items(), key=lambda kv: kv[1])),
        "class_counts_full_dataset": {name: int(counts[i]) for name, i in
                                      sorted(class_to_idx.items(), key=lambda kv: kv[1])},
        "labels_sha256": labels_checksum(labels),
        "seed": seed,
        "rng": "numpy.random.default_rng (PCG64), un solo generador para todas las clases",
        "procedure": ("Para cada clase, en orden de índice de clase: índices de la clase en orden "
                      "del dataset -> rng.permutation -> train [0:200], val [200:500], test [500:2000]."),
        "per_class": dict(per_class),
        "totals": {k: len(v) for k, v in indices.items()},
        "unused_count": int(len(labels) - sum(len(v) for v in indices.values())),
        "indices": indices,
    }


def verify_splits(splits: dict, labels=None) -> dict:
    """Verifica estructura, traslapes, conteos por clase y (si se dan) las etiquetas.
    Lanza AssertionError con un mensaje claro si algo falla; devuelve un reporte."""
    idx = {k: np.asarray(splits["indices"][k], dtype=np.int64) for k in SPLIT_NAMES}
    n_classes = len(splits["class_to_idx"])
    report = {}

    for k in SPLIT_NAMES:
        assert len(np.unique(idx[k])) == len(idx[k]), f"Índices repetidos dentro de {k}"
        assert idx[k].min() >= 0 and idx[k].max() < splits["dataset_size"], f"Índice fuera de rango en {k}"
    inter = {
        "train&val": int(len(np.intersect1d(idx["train"], idx["val"]))),
        "train&test": int(len(np.intersect1d(idx["train"], idx["test"]))),
        "val&test": int(len(np.intersect1d(idx["val"], idx["test"]))),
    }
    report["intersections"] = inter
    assert all(v == 0 for v in inter.values()), f"Traslape entre splits: {inter}"

    totals = {k: int(len(idx[k])) for k in SPLIT_NAMES}
    expected_totals = {k: PER_CLASS[k] * n_classes for k in SPLIT_NAMES}
    report["totals"] = totals
    assert totals == expected_totals, f"Totales {totals} != {expected_totals}"
    assert splits["unused_count"] == splits["dataset_size"] - sum(totals.values())

    if labels is not None:
        labels = np.asarray(labels, dtype=np.int64)
        assert len(labels) == splits["dataset_size"], (
            f"El dataset tiene {len(labels)} imágenes; splits.json dice {splits['dataset_size']}")
        assert labels_checksum(labels) == splits["labels_sha256"], (
            "El checksum de etiquetas no coincide: cambió el orden o el contenido del dataset; "
            "los índices de splits.json ya no son válidos.")
        per_class = {}
        for k in SPLIT_NAMES:
            counts = np.bincount(labels[idx[k]], minlength=n_classes)
            per_class[k] = counts.tolist()
            assert (counts == PER_CLASS[k]).all(), f"Conteo por clase en {k}: {counts.tolist()}"
        report["per_class_counts"] = per_class
    return report


def write_splits_json(splits: dict, path: Path = SPLITS_PATH) -> str:
    """Escribe con finales LF y devuelve el SHA-256 del archivo. No sobreescribe."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} ya existe; splits.json se genera una sola vez.")
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(splits, indent=1, ensure_ascii=False) + "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return sha256_file(path)


def load_splits(path: Path = SPLITS_PATH, labels=None) -> tuple[dict, str]:
    """Única puerta de entrada a los splits. Verifica todo y devuelve (splits, sha256)."""
    path = Path(path)
    raw = path.read_bytes()
    assert b"\r" not in raw, f"{path} tiene finales CRLF; el SHA-256 no sería estable entre sistemas."
    splits = json.loads(raw.decode("utf-8"))
    verify_splits(splits, labels)
    return splits, hashlib.sha256(raw).hexdigest()


def image_hashes(images: np.ndarray) -> list[str]:
    """Hash por contenido de píxeles (uint8), para detectar imágenes duplicadas."""
    return [hashlib.sha1(np.ascontiguousarray(img).tobytes()).hexdigest() for img in images]


def cross_split_duplicates(images: np.ndarray, splits: dict) -> dict:
    """Pares de imágenes con píxeles idénticos en splits distintos (fuga por contenido)
    y duplicados dentro de cada split."""
    owner: dict[str, list[tuple[str, int]]] = {}
    for k in SPLIT_NAMES:
        ids = splits["indices"][k]
        for i, h in zip(ids, image_hashes(images[ids])):
            owner.setdefault(h, []).append((k, i))
    cross, within = [], []
    for members in owner.values():
        if len(members) > 1:
            (cross if len({s for s, _ in members}) > 1 else within).append(members)
    return {"cross_split": cross, "within_split": within}
