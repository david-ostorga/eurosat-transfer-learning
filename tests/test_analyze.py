"""Regla de interpretación del análisis (especificación 5.a): |Δ| < max(1 punto, DE) no es un ganador."""
import importlib.util

import numpy as np
import pytest

from eurosat_tl.repro import REPO_ROOT

spec = importlib.util.spec_from_file_location("analyze", REPO_ROOT / "scripts" / "analyze.py")
analyze = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyze)


def test_threshold_is_one_point_or_larger_sd():
    c = analyze.compare(94.0, 0.3, 93.2, 0.4)          # Δ 0.8 < 1
    assert c["threshold"] == 1.0 and not c["interpretable"]
    c = analyze.compare(94.0, 0.3, 92.9, 0.4)          # Δ 1.1 >= 1
    assert c["interpretable"]
    c = analyze.compare(80.0, 2.0, 78.5, 0.5)          # DE 2.0 > 1: Δ 1.5 < 2.0
    assert c["threshold"] == 2.0 and not c["interpretable"]
    c = analyze.compare(72.0, 0.5, 74.0, 2.0)          # Δ = −2.0, exactamente el umbral: se interpreta
    assert c["diff"] == pytest.approx(-2.0) and c["interpretable"]


def test_sd_is_sample_sd():
    assert analyze.sd([1.0, 2.0, 3.0]) == pytest.approx(1.0)  # ddof=1
    assert analyze.sd([72.0, 72.0, 72.0]) == 0.0
    assert analyze.sd(np.array([94.17, 94.87, 95.0])) == pytest.approx(np.std([94.17, 94.87, 95.0], ddof=1))
