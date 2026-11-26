"""Genera splits/splits.json una sola vez; si ya existe, solo lo verifica.

Uso:  uv run python scripts/make_splits.py
"""
from __future__ import annotations

import sys

import numpy as np

from eurosat_tl.data import load_eurosat
from eurosat_tl.splits import (SPLIT_NAMES, SPLITS_PATH, EXPECTED_DATASET_SIZE, EXPECTED_NUM_CLASSES,
                               cross_split_duplicates, load_splits, make_splits, verify_splits,
                               write_splits_json)


def main() -> int:
    images, labels, class_to_idx, _ = load_eurosat()
    counts = np.bincount(labels, minlength=len(class_to_idx))
    print(f"Dataset: {len(labels)} imágenes, {len(class_to_idx)} clases")
    for name, c in sorted(class_to_idx.items(), key=lambda kv: kv[1]):
        print(f"  {c} {name:<22} {counts[c]}")
    if len(labels) != EXPECTED_DATASET_SIZE or len(class_to_idx) != EXPECTED_NUM_CLASSES:
        print("ERROR: el dataset no tiene 27,000 imágenes y 10 clases.")
        return 1

    if SPLITS_PATH.exists():
        print(f"\n{SPLITS_PATH} ya existe: solo se verifica (no se sobreescribe).")
    else:
        splits = make_splits(labels, class_to_idx)
        verify_splits(splits, labels)
        sha = write_splits_json(splits)
        print(f"\nEscrito {SPLITS_PATH}")

    splits, sha = load_splits(labels=labels)
    report = verify_splits(splits, labels)
    print("\nVerificación")
    print(f"  intersecciones: {report['intersections']}")
    print(f"  totales:        {report['totals']}")
    for k in SPLIT_NAMES:
        print(f"  por clase {k:<5}: {report['per_class_counts'][k]}")
    print(f"  sin usar:       {splits['unused_count']}")
    print(f"  labels_sha256:  {splits['labels_sha256']}")
    print(f"  splits.json SHA-256: {sha}")

    dups = cross_split_duplicates(images, splits)
    print(f"\nDuplicados por contenido de píxeles: entre splits = {len(dups['cross_split'])}, "
          f"dentro de un split = {len(dups['within_split'])}")
    for group in dups["cross_split"][:20]:
        print(f"  {group}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
