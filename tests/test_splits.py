"""Splits: disjuntos, 200/300/1,500 por clase, deterministas y atados al checksum de etiquetas."""
import copy
import json

import numpy as np
import pytest

from conftest import synthetic_labels
from eurosat_tl.splits import (PER_CLASS, SPLIT_NAMES, SPLITS_PATH, labels_checksum, load_splits,
                               make_splits, verify_splits, write_splits_json)


def test_synthetic_counts_and_disjoint():
    labels, c2i = synthetic_labels()
    s = make_splits(labels, c2i)
    rep = verify_splits(s, labels)
    assert rep["intersections"] == {"train&val": 0, "train&test": 0, "val&test": 0}
    assert rep["totals"] == {"train": 2000, "val": 3000, "test": 15000}
    for k in SPLIT_NAMES:
        assert rep["per_class_counts"][k] == [PER_CLASS[k]] * 10
    assert s["unused_count"] == 7000
    # Pasture (clase 5, 2,000 imágenes) se usa completa.
    used = np.concatenate([s["indices"][k] for k in SPLIT_NAMES])
    assert (labels[used] == 5).sum() == 2000


def test_deterministic_and_seed_dependent():
    labels, c2i = synthetic_labels()
    assert make_splits(labels, c2i)["indices"] == make_splits(labels, c2i)["indices"]
    assert make_splits(labels, c2i, seed=1)["indices"] != make_splits(labels, c2i)["indices"]


def test_class_too_small_raises():
    labels = np.repeat(np.arange(2), [2000, 1999])
    with pytest.raises(ValueError):
        make_splits(labels, {"a": 0, "b": 1})


def test_verify_detects_overlap():
    labels, c2i = synthetic_labels()
    s = make_splits(labels, c2i)
    bad = copy.deepcopy(s)
    bad["indices"]["train"][0] = bad["indices"]["val"][0]
    with pytest.raises(AssertionError):
        verify_splits(bad, labels)


def test_verify_detects_reordered_labels():
    labels, c2i = synthetic_labels()
    s = make_splits(labels, c2i)
    shuffled = np.random.default_rng(123).permutation(labels)
    assert labels_checksum(shuffled) != s["labels_sha256"]
    with pytest.raises(AssertionError, match="checksum"):
        verify_splits(s, shuffled)


def test_write_lf_and_no_overwrite(tmp_path):
    labels, c2i = synthetic_labels()
    s = make_splits(labels, c2i)
    path = tmp_path / "splits.json"
    write_splits_json(s, path)
    assert b"\r" not in path.read_bytes()
    with pytest.raises(FileExistsError):
        write_splits_json(s, path)
    loaded, sha = load_splits(path, labels)
    assert loaded["indices"] == s["indices"] and len(sha) == 64


# ---------- datos reales ----------

def test_real_splits_file(eurosat, real_splits):
    _, labels, c2i = eurosat
    splits, sha = real_splits
    assert splits["dataset_size"] == 27000 == len(labels)
    assert splits["class_to_idx"] == dict(sorted(c2i.items(), key=lambda kv: kv[1]))
    assert splits["totals"] == {"train": 2000, "val": 3000, "test": 15000}
    assert splits["unused_count"] == 7000
    assert splits["seed"] == 0
    assert b"\r" not in SPLITS_PATH.read_bytes()


def test_real_splits_regenerate_identically(eurosat, real_splits):
    """Regenerar con semilla 0 da exactamente el mismo archivo (byte a byte)."""
    _, labels, c2i = eurosat
    regenerated = make_splits(labels, c2i)
    text = json.dumps(regenerated, indent=1, ensure_ascii=False) + "\n"
    assert text.encode("utf-8") == SPLITS_PATH.read_bytes()
