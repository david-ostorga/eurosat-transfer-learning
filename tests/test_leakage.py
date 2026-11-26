"""Fuga de datos: nada de val/test entra en las estadísticas, los umbrales o el camino de evaluación."""
import re

import numpy as np
import torch

from eurosat_tl.preprocess import (assign_tercile, channel_stats, eval_input, luminance,
                                   resize_to_model, tercile_thresholds, to_float01, train_input)
from eurosat_tl.repro import REPO_ROOT
from eurosat_tl.splits import cross_split_duplicates


def _toy(n=60, seed=0):
    rng = np.random.default_rng(seed)
    images = rng.integers(0, 256, size=(n, 3, 64, 64), dtype=np.uint8)
    labels = np.repeat(np.arange(3), n // 3)
    train = np.concatenate([np.flatnonzero(labels == c)[:8] for c in range(3)])
    rest = np.setdiff1d(np.arange(n), train)
    return images, labels, train, rest


def test_no_other_code_splits_data():
    """Solo splits.py genera splits; random_split solo se permite en la calibración de MNIST."""
    pattern = re.compile(r"\brandom_split\b|\btrain_test_split\b|\bStratifiedShuffleSplit\b|\bKFold\b")
    offenders = []
    for folder in ("src", "scripts"):
        for path in (REPO_ROOT / folder).rglob("*.py"):
            if path.name == "calibration.py":
                continue
            if pattern.search(path.read_text(encoding="utf-8")):
                offenders.append(str(path.relative_to(REPO_ROOT)))
    assert offenders == [], f"Divisiones de datos fuera de splits.py: {offenders}"


def test_channel_stats_use_only_train():
    images, _, train, rest = _toy()
    m1, s1 = channel_stats(images, train)
    tampered = images.copy()
    tampered[rest] = 255  # cambiar val/test no debe mover las estadísticas
    m2, s2 = channel_stats(tampered, train)
    assert np.allclose(m1, m2) and np.allclose(s1, s2)


def test_channel_stats_match_manual_224():
    images, _, train, _ = _toy()
    x = resize_to_model(to_float01(torch.from_numpy(images[np.sort(train)]))).double()
    m, s = channel_stats(images, train, batch_size=7)
    assert np.allclose(m, x.mean(dim=(0, 2, 3)).numpy(), atol=1e-9)
    assert np.allclose(s, x.std(dim=(0, 2, 3), unbiased=False).numpy(), atol=1e-7)


def test_tercile_thresholds_use_only_train():
    images, labels, train, rest = _toy()
    lum = luminance(images)
    t1 = tercile_thresholds(lum, labels, train)
    lum2 = lum.copy()
    lum2[rest] = 0.0
    assert tercile_thresholds(lum2, labels, train) == t1
    for c in range(3):
        vals = lum[train[labels[train] == c]]
        assert np.allclose(t1[c], np.quantile(vals, [1 / 3, 2 / 3]))
    terc = assign_tercile(lum[train], labels[train], t1)
    assert set(np.unique(terc)) == {0, 1, 2}


def test_eval_path_deterministic_and_unaugmented():
    images, *_ = _toy(n=6)
    xb = torch.from_numpy(images)
    a = eval_input(xb, (0.5,) * 3, (0.25,) * 3)
    b = eval_input(xb, (0.5,) * 3, (0.25,) * 3)
    c = train_input(xb, (0.5,) * 3, (0.25,) * 3, augmentation=None)
    assert torch.equal(a, b) and torch.equal(a, c)


def test_no_pixel_duplicates_across_splits(eurosat, real_splits):
    """Fuga por contenido: ninguna imagen idéntica (píxel a píxel) en dos splits distintos."""
    images, _, _ = eurosat
    splits, _ = real_splits
    dups = cross_split_duplicates(images, splits)
    assert dups["cross_split"] == [], f"Imágenes idénticas en splits distintos: {dups['cross_split'][:10]}"
