"""Métricas de test (especificación 5.a e inciso c): accuracy, F1 macro, matriz de confusión,
accuracy por clase y por tercil de brillo (global y por clase x tercil)."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score

from .preprocess import assign_tercile, luminance, tercile_thresholds

N_CLASSES = 10
TERCILE_NAMES = ("oscuro", "medio", "brillante")


def luminance_for(images_uint8, indices, chunk: int = 2000) -> np.ndarray:
    """Luminancia (preprocess.luminance) de las imágenes `indices`, en un arreglo del tamaño del
    dataset con NaN en el resto (así se indexa con índices del dataset). Por bloques, para no
    convertir todo a float64 de una vez."""
    out = np.full(len(images_uint8), np.nan)
    idx = np.sort(np.asarray(indices))
    for start in range(0, len(idx), chunk):
        part = idx[start:start + chunk]
        out[part] = luminance(images_uint8[part])
    return out


def terciles_for(images_uint8, labels, train_idx, eval_idx) -> tuple[np.ndarray, dict]:
    """Tercil (0/1/2) de cada imagen de `eval_idx`, con umbrales por clase calculados solo con train."""
    lum = luminance_for(images_uint8, np.concatenate([train_idx, eval_idx]))
    thresholds = tercile_thresholds(lum, labels, train_idx)
    eval_idx = np.sort(np.asarray(eval_idx))
    return assign_tercile(lum[eval_idx], labels[eval_idx], thresholds), thresholds


def classification_metrics(y: np.ndarray, pred: np.ndarray, tercile: np.ndarray | None = None) -> dict:
    y, pred = np.asarray(y), np.asarray(pred)
    if y.shape != pred.shape:
        raise ValueError("y y pred deben tener la misma forma")
    cm = confusion_matrix(y, pred, labels=list(range(N_CLASSES)))
    out = {
        "n": int(len(y)),
        "acc": float((y == pred).mean()),
        "correct": int((y == pred).sum()),
        "macro_f1": float(f1_score(y, pred, average="macro", labels=list(range(N_CLASSES)))),
        "per_class_acc": (cm.diagonal() / cm.sum(axis=1)).tolist(),
        "confusion_matrix": cm.tolist(),  # filas = clase real, columnas = predicha
    }
    if tercile is not None:
        tercile = np.asarray(tercile)
        out["acc_by_tercile"] = {TERCILE_NAMES[t]: float((y[tercile == t] == pred[tercile == t]).mean())
                                 for t in range(3)}
        out["n_by_tercile"] = {TERCILE_NAMES[t]: int((tercile == t).sum()) for t in range(3)}
        out["acc_by_class_tercile"] = [
            [float((y[(y == c) & (tercile == t)] == pred[(y == c) & (tercile == t)]).mean()) for t in range(3)]
            for c in range(N_CLASSES)]
    return out
