"""Inciso c): errores por clase y por tercil de brillo en los cinco brazos (especificación 4.c, 4.h, 5.a).

Brillo (4.c): luminancia media de la imagen ORIGINAL de 64x64 del caché uint8, sin normalizar,
L = 0.299R + 0.587G + 0.114B en escala 0-255. Terciles dentro de cada clase con umbrales calculados
solo con las 200 imágenes de train de esa clase (metrics.terciles_for -> preprocess.tercile_thresholds).

No usa los terciles guardados: los recalcula desde el caché y verifica que coincidan con los de cada
archivo de predicciones; después recalcula las métricas desde las predicciones y verifica que
coincidan con el test guardado en cada JSON. Solo entran las corridas que acepta analyze.load_condition.

Predicciones que se contrastan ("Qué espero observar"):
- confusiones AnnualCrop-PermanentCrop, HerbaceousVegetation-Pasture, Highway-River,
  Residential-Industrial, con más errores en esos pares en la CNN desde cero que en el fine-tuning;
- más errores en los terciles extremos que en el central: 1 a 4 puntos desde cero, < 1 con fine-tuning;
- se cambia de opinión si ni el tercil más oscuro ni el más brillante es el de peor accuracy en
  ningún brazo.

Escribe en results/analysis/: c_umbrales.md, c_por_clase.md, c_pares.md, c_terciles.md,
c_clase_tercil.csv, figures/c_terciles.png y c_manifest.json.

Uso:  uv run python scripts/analyze_c.py
"""
from __future__ import annotations

import csv
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze as A  # noqa: E402  (carga validada de corridas, regla de interpretación, estilo de figuras)

import matplotlib.pyplot as plt  # noqa: E402

from eurosat_tl import results as R  # noqa: E402
from eurosat_tl.data import load_eurosat  # noqa: E402
from eurosat_tl.metrics import classification_metrics, luminance_for, terciles_for  # noqa: E402
from eurosat_tl.repro import REPO_ROOT, git_info, sha256_file  # noqa: E402
from eurosat_tl.splits import load_splits  # noqa: E402

PREDICTED_PAIRS = [("AnnualCrop", "PermanentCrop"), ("HerbaceousVegetation", "Pasture"),
                   ("Highway", "River"), ("Residential", "Industrial")]
TERC = A.TERCILES
TERC_COLOR = {"oscuro": "#0f4a96", "medio": "#257de0", "brillante": "#84b9f3"}  # una sola tonalidad, ordinal


def verdict(c: dict) -> str:
    return "sí" if c["interpretable"] else f"**no** (umbral {c['threshold']:.2f})"


def load_runs(images, labels, train_idx, test_idx, splits_sha):
    """Por brazo, la lista de 3 semillas con sus predicciones verificadas y métricas recalculadas."""
    idx = np.sort(test_idx)
    y = labels[idx]
    tercile, thresholds = terciles_for(images, labels, train_idx, idx)
    out = {}
    for arm in A.ARMS:
        runs = []
        for run in A.load_condition(arm, "none", splits_sha):
            npz = np.load(REPO_ROOT / run["test"]["predictions_file"])
            problems = []
            if not np.array_equal(npz["index"], idx):
                problems.append("índices de test distintos")
            if not np.array_equal(npz["y"], y):
                problems.append("etiquetas distintas")
            if not np.array_equal(npz["tercile"], tercile):
                problems.append("terciles distintos a los recalculados desde el caché")
            m = classification_metrics(y, npz["pred"], tercile)
            for key in ("acc", "macro_f1"):
                if not np.isclose(m[key], run["test"][key], rtol=0, atol=1e-12):
                    problems.append(f"{key} recalculado distinto")
            if m["confusion_matrix"] != run["test"]["confusion_matrix"]:
                problems.append("matriz de confusión recalculada distinta")
            if problems:
                raise SystemExit(f"{run['run_id']}: {problems}")
            runs.append({"run_id": run["run_id"], "pred": npz["pred"], "m": m})
        out[arm] = runs
    return out, y, tercile, thresholds


def pair_rate(cm: np.ndarray, a: int, b: int) -> float:
    """% de las imágenes de las clases a y b que se confunden entre sí (en cualquier dirección)."""
    return 100 * (cm[a, b] + cm[b, a]) / (cm[a].sum() + cm[b].sum())


def main() -> int:
    images, labels, _, _ = load_eurosat(build_if_missing=False)
    splits, splits_sha = load_splits(labels=labels)
    names = sorted(splits["class_to_idx"], key=splits["class_to_idx"].get)
    cidx = splits["class_to_idx"]
    train_idx = np.asarray(splits["indices"]["train"])
    test_idx = np.sort(np.asarray(splits["indices"]["test"]))
    runs, y, tercile, thresholds = load_runs(images, labels, train_idx, test_idx, splits_sha)
    lum = luminance_for(images, test_idx)[test_idx]
    print("Escribiendo:")

    # --- umbrales y conteos ---
    lines = ["# Inciso c): umbrales de brillo por clase (train) y conteos de test por tercil\n",
             "L = 0.299R + 0.587G + 0.114B sobre la imagen original de 64x64 del caché uint8, escala 0-255. "
             "Umbrales = cuantiles 1/3 y 2/3 de las 200 imágenes de train de cada clase. Tercil: oscuro si "
             "L <= q1, medio si q1 < L <= q2, brillante si L > q2.\n",
             "| Clase | q1 | q2 | n oscuro | n medio | n brillante | L media oscuro | L media medio | L media brillante |",
             "|---|---|---|---|---|---|---|---|---|"]
    for c, name in enumerate(names):
        q1, q2 = thresholds[c]
        n = [int(((y == c) & (tercile == t)).sum()) for t in range(3)]
        lm = [lum[(y == c) & (tercile == t)].mean() for t in range(3)]
        lines.append(f"| {name} | {q1:.1f} | {q2:.1f} | " + " | ".join(map(str, n)) + " | "
                     + " | ".join(f"{v:.1f}" for v in lm) + " |")
    A.write_text("c_umbrales.md", "\n".join(lines) + "\n")

    # --- error por clase ---
    err = {arm: np.array([[100 - 100 * v for v in r["m"]["per_class_acc"]] for r in runs[arm]]) for arm in A.ARMS}
    lines = ["# Inciso c): error de test por clase (%, media ± DE de 3 semillas; 1,500 imágenes por clase)\n",
             "La última columna compara desde cero contra fine-tuning completo con la regla de 5.a.\n",
             "| Clase | " + " | ".join(A.ARM_LABEL[a] for a in A.ARMS) + " | Δ desde cero − completo | ¿Se interpreta? |",
             "|---" * (len(A.ARMS) + 3) + "|"]
    for c, name in enumerate(names):
        cells = [A.pm(err[a][:, c].mean(), A.sd(err[a][:, c])) for a in A.ARMS]
        cmp_ = A.compare(err["scratch"][:, c].mean(), A.sd(err["scratch"][:, c]),
                         err["full"][:, c].mean(), A.sd(err["full"][:, c]))
        lines.append(f"| {name} | " + " | ".join(cells) + f" | {cmp_['diff']:+.2f} | {verdict(cmp_)} |")
    A.write_text("c_por_clase.md", "\n".join(lines) + "\n")

    # --- pares de confusión ---
    all_pairs = list(itertools.combinations(range(10), 2))
    rate = {arm: np.array([[pair_rate(np.array(r["m"]["confusion_matrix"]), a, b) for a, b in all_pairs]
                           for r in runs[arm]]) for arm in A.ARMS}  # semillas x 45
    rank = {arm: {p: int(np.where(np.argsort(-rate[arm].mean(0)) == k)[0][0]) + 1 for k, p in enumerate(all_pairs)}
            for arm in A.ARMS}
    lines = ["# Inciso c): pares de clases que se confunden\n",
             "Tasa del par = (a→b + b→a) / (n_a + n_b), en % de las 3,000 imágenes de test del par; media ± DE de 3 "
             "semillas. Rango = posición del par entre los 45 pares posibles de ese brazo (1 = el más confundido).\n",
             "## Pares predichos\n",
             "| Par | " + " | ".join(A.ARM_LABEL[a] for a in A.ARMS) + " | Δ desde cero − completo | ¿Se interpreta? |",
             "|---" * (len(A.ARMS) + 3) + "|"]
    for a_name, b_name in PREDICTED_PAIRS:
        p = tuple(sorted((cidx[a_name], cidx[b_name])))
        k = all_pairs.index(p)
        cells = [f"{A.pm(rate[arm][:, k].mean(), A.sd(rate[arm][:, k]))} (rango {rank[arm][p]})" for arm in A.ARMS]
        cmp_ = A.compare(rate["scratch"][:, k].mean(), A.sd(rate["scratch"][:, k]),
                         rate["full"][:, k].mean(), A.sd(rate["full"][:, k]))
        lines.append(f"| {a_name}–{b_name} | " + " | ".join(cells) + f" | {cmp_['diff']:+.2f} | {verdict(cmp_)} |")
    lines += ["", "## Los 5 pares más confundidos de cada brazo\n",
              "| Brazo | 1 | 2 | 3 | 4 | 5 |", "|---|---|---|---|---|---|"]
    for arm in A.ARMS:
        top = np.argsort(-rate[arm].mean(0))[:5]
        cells = [f"{names[all_pairs[k][0]]}–{names[all_pairs[k][1]]} ({rate[arm][:, k].mean():.2f})" for k in top]
        lines.append(f"| {A.ARM_LABEL[arm]} | " + " | ".join(cells) + " |")
    A.write_text("c_pares.md", "\n".join(lines) + "\n")

    # --- terciles ---
    terc_acc = {arm: np.array([[100 * r["m"]["acc_by_tercile"][t] for t in TERC] for r in runs[arm]]) for arm in A.ARMS}
    lines = ["# Inciso c): accuracy de test por tercil de brillo (%, media ± DE de 3 semillas)\n",
             "Δ = tercil extremo − tercil medio (negativo = más errores en el extremo), con la regla de 5.a.\n",
             "| Brazo | Oscuro | Medio | Brillante | Peor tercil | Δ oscuro − medio | ¿Se interpreta? | "
             "Δ brillante − medio | ¿Se interpreta? |", "|---|---|---|---|---|---|---|---|---|"]
    worst_is_extreme = {}
    for arm in A.ARMS:
        t = terc_acc[arm]
        m = t.mean(0)
        worst = TERC[int(np.argmin(m))]
        worst_is_extreme[arm] = worst != "medio"
        cd = A.compare(m[0], A.sd(t[:, 0]), m[1], A.sd(t[:, 1]))
        cb = A.compare(m[2], A.sd(t[:, 2]), m[1], A.sd(t[:, 1]))
        lines.append(f"| {A.ARM_LABEL[arm]} | " + " | ".join(A.pm(m[k], A.sd(t[:, k])) for k in range(3))
                     + f" | {worst} | {cd['diff']:+.2f} | {verdict(cd)} | {cb['diff']:+.2f} | {verdict(cb)} |")
    any_extreme = any(worst_is_extreme.values())
    lines += ["", f"Criterio para cambiar de opinión (\"ni el tercil más oscuro ni el más brillante son los de peor "
              f"accuracy en ningún brazo\"): el peor tercil es un extremo en "
              f"{sum(worst_is_extreme.values())} de 5 brazos → "
              f"{'no se cumple el criterio de cambio' if any_extreme else 'SE CUMPLE el criterio de cambio de opinión'}.\n"]
    A.write_text("c_terciles.md", "\n".join(lines))

    # --- clase x tercil (CSV) ---
    rows = []
    for arm in A.ARMS:
        ct = np.array([[[100 * v for v in row] for row in r["m"]["acc_by_class_tercile"]] for r in runs[arm]])
        for c, name in enumerate(names):
            for k, tname in enumerate(TERC):
                rows.append({"arm": arm, "class": name, "tercile": tname,
                             "n": int(((y == c) & (tercile == k)).sum()),
                             "acc_mean": float(ct[:, c, k].mean()), "acc_sd": A.sd(ct[:, c, k]),
                             **{f"acc_s{i}": float(ct[i, c, k]) for i in range(3)}})
    A.OUT.mkdir(parents=True, exist_ok=True)
    with open(A.OUT / "c_clase_tercil.csv", "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    print("  results/analysis/c_clase_tercil.csv")

    # --- figura ---
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ypos = np.arange(len(A.ARMS))[::-1]
    for k, tname in enumerate(TERC):
        for yi, arm in zip(ypos, A.ARMS):
            t = terc_acc[arm][:, k]
            ax.errorbar(t.mean(), yi + (k - 1) * 0.22, xerr=A.sd(t), fmt="o", ms=5, lw=1.4, capsize=2.5,
                        color=TERC_COLOR[tname], mec="white", mew=0.8, label=tname if yi == ypos[0] else None)
    ax.set_yticks(ypos); ax.set_yticklabels([A.ARM_LABEL[a] for a in A.ARMS], fontsize=7.5)
    A._style(ax, "Inciso c): accuracy de test por tercil de brillo (media ± DE de 3 semillas)", "accuracy (%)")
    ax.legend(title="tercil", fontsize=7, title_fontsize=7, frameon=False,
              loc="upper left", bbox_to_anchor=(1.01, 1.0))  # fuera del área de la gráfica, a la derecha
    fig.tight_layout()
    A._save(fig, "c_terciles.png")

    manifest = {"created_at": R.now(), **git_info(), "splits_sha256": splits_sha,
                "luminance": "imagen original 64x64 del caché uint8, 0.299R + 0.587G + 0.114B, escala 0-255",
                "thresholds": {names[c]: list(v) for c, v in thresholds.items()},
                "runs": {r["run_id"]: sha256_file(R.run_path(arm, A.chosen_lr(arm), s, "none", False))
                         for arm in A.ARMS for s, r in enumerate(runs[arm])}}
    R.write_json(A.OUT / "c_manifest.json", manifest)
    print("  results/analysis/c_manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
