import numpy as np
import pytest

from eurosat_tl.data import cache_exists, load_eurosat
from eurosat_tl.splits import SPLITS_PATH


@pytest.fixture(scope="session")
def eurosat():
    """Datos reales (caché uint8). Las pruebas que lo usan se saltan si no existe."""
    if not cache_exists():
        pytest.skip("No existe el caché de EuroSAT (corre scripts/make_splits.py)")
    images, labels, class_to_idx, meta = load_eurosat(build_if_missing=False)
    return images, labels, class_to_idx


@pytest.fixture(scope="session")
def real_splits(eurosat):
    if not SPLITS_PATH.exists():
        pytest.skip("No existe splits/splits.json")
    from eurosat_tl.splits import load_splits
    _, labels, _ = eurosat
    return load_splits(labels=labels)


def synthetic_labels():
    """Etiquetas con los mismos tamaños de clase que EuroSAT, en orden tipo ImageFolder."""
    sizes = [3000, 3000, 3000, 2500, 2500, 2000, 2500, 3000, 2500, 3000]
    return np.repeat(np.arange(10), sizes), {f"c{i}": i for i in range(10)}
