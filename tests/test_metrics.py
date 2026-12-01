"""Métricas de test: contra sklearn y contra casos calculados a mano."""
import numpy as np
from sklearn.metrics import f1_score

from eurosat_tl.metrics import classification_metrics, luminance_for, terciles_for
from eurosat_tl.preprocess import luminance


def test_known_case():
    y = np.array([0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 7, 8, 9])
    pred = y.copy()
    pred[[1, 3]] = [1, 0]  # dos errores: un 0 como 1 y un 1 como 0
    m = classification_metrics(y, pred)
    assert m["n"] == 15 and m["correct"] == 13 and m["acc"] == 13 / 15
    assert m["macro_f1"] == f1_score(y, pred, average="macro")
    assert m["per_class_acc"][0] == 0.5 and m["per_class_acc"][1] == 0.5 and m["per_class_acc"][2] == 1.0
    cm = np.array(m["confusion_matrix"])
    assert cm[0, 1] == 1 and cm[1, 0] == 1 and cm.sum() == 15  # filas = real, columnas = predicha


def test_tercile_breakdown():
    y = np.array([0, 0, 0, 1, 1, 1])
    pred = np.array([0, 1, 0, 1, 1, 0])
    terc = np.array([0, 1, 2, 0, 1, 2])
    m = classification_metrics(y, pred, terc)
    assert m["acc_by_tercile"] == {"oscuro": 1.0, "medio": 0.5, "brillante": 0.5}
    assert m["n_by_tercile"] == {"oscuro": 2, "medio": 2, "brillante": 2}
    assert m["acc_by_class_tercile"][0] == [1.0, 0.0, 1.0]


def test_luminance_for_matches_direct_and_terciles_use_train():
    rng = np.random.default_rng(0)
    images = rng.integers(0, 256, size=(40, 3, 64, 64), dtype=np.uint8)
    labels = np.repeat([0, 1], 20)
    idx = np.array([3, 1, 30])
    lum = luminance_for(images, idx, chunk=2)
    assert np.allclose(lum[[1, 3, 30]], luminance(images[[1, 3, 30]])) and np.isnan(lum[0])
    train = np.r_[0:10, 20:30]
    test = np.r_[10:20, 30:40]
    t1, th1 = terciles_for(images, labels, train, test)
    tampered = images.copy()
    tampered[test] = 255  # cambiar test no mueve los umbrales
    _, th2 = terciles_for(tampered, labels, train, test)
    assert th1 == th2 and set(np.unique(t1)) <= {0, 1, 2}
