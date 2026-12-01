"""Análisis de los incisos a) y b) (especificación 5.a, 4.e y 4.h).

Lee los JSON de results/eurosat/{a,b}/ (no entrena ni evalúa nada: usa el test ya guardado) y escribe
en results/analysis/:
  a_resumen.md / .csv     por brazo: test accuracy y F1 macro (media ± DE de 3 semillas), parámetros,
                          mediana de s/época, mejores épocas y corridas que llegaron al tope de 30
  a_comparaciones.md      todos los pares de brazos, con la regla de no interpretar diferencias
  a_por_clase.md, a_por_tercil.md
  b_resumen.md / .csv     por brazo y aumento, con la diferencia contra el baseline sin aumento
  b_por_clase.md          diferencia por clase de cada aumento contra el baseline
  figures/                curvas train/val, matrices de confusión y test por condición
  manifest.json           qué corridas entraron, con el SHA-256 de cada JSON y de sus predicciones

Regla de interpretación (5.a): una diferencia NO se interpreta como un ganador si es menor a
max(1 punto, DE entre semillas). Con dos condiciones se toma la mayor de sus dos DE.
DE = desviación estándar muestral (ddof=1) de las 3 semillas.

Solo entran corridas que pasan results.final_run_problems (cuda, no smoke, completas, sin cambios de
código, mismo splits.json), con test, con la LR elegida y con la regla de alto revisada si se disparó.

Uso:  uv run python scripts/analyze.py --part all
"""
from __future__ import annotations

import argparse
import csv
import itertools
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from eurosat_tl import results as R
from eurosat_tl.repro import REPO_ROOT, git_info, sha256_file
from eurosat_tl.splits import SPLITS_PATH, load_splits
from eurosat_tl.train import MAX_EPOCHS

OUT = REPO_ROOT / "results" / "analysis"
FIG = OUT / "figures"
SEEDS = (0, 1, 2)
ARMS = ["scratch", "resnet_random", "frozen", "partial", "full"]
ARM_LABEL = {"scratch": "Desde cero (SimpleCNN3)", "resnet_random": "ResNet-18 aleatoria",
             "frozen": "Congelado + lineal", "partial": "Fine-tuning parcial", "full": "Fine-tuning completo"}
B_ARMS = ["scratch", "full"]
AUGS = ["none", "flip_rot", "channel_swap", "hue", "crop"]
AUG_LABEL = {"none": "sin aumento", "flip_rot": "flips + rotaciones", "channel_swap": "intercambio R/B",
             "hue": "tono", "crop": "recorte"}
TERCILES = ("oscuro", "medio", "brillante")
# Paleta categórica de referencia (orden fijo; el color sigue a la entidad, no al rango).
C_TRAIN, C_VAL, C_TRAIN_EVAL = "#257de0", "#f47230", "#00b894"
AUG_COLOR = dict(zip(AUGS, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]))
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"


# ---------- carga y validación ----------

def chosen_lr(arm: str) -> float:
    sel = R.read_json(R.selection_path(arm))
    if sel["status"] != "final":
        raise SystemExit(f"La selección de LR de {arm} no es final.")
    return sel["chosen_lr"]


def load_condition(arm: str, aug: str, splits_sha: str) -> list[dict]:
    lr = chosen_lr(arm)
    runs = []
    for seed in SEEDS:
        path = R.run_path(arm, lr, seed, aug, smoke=False)
        if not path.exists():
            raise SystemExit(f"Falta la corrida {path.name}")
        run = R.read_json(path)
        problems = R.final_run_problems(run, splits_sha)
        if run.get("test") is None:
            problems.append("sin test")
        rule = run.get("stop_rule") or {}
        if rule.get("triggered") and not rule.get("acknowledged"):
            problems.append("regla de alto sin revisar")
        if run["config"]["lr"] != lr or run["config"]["seed"] != seed or run["config"]["aug"] != aug:
            problems.append("configuración distinta a la esperada")
        if arm in ("partial", "full"):
            expected = R.run_id("frozen", chosen_lr("frozen"), seed, "none")
            if (run["config"]["head_init"] or {}).get("run_id") != expected:
                problems.append(f"cabeza inicial distinta de {expected}")
        npz = REPO_ROOT / run["test"]["predictions_file"] if run.get("test") else None
        if npz is not None and sha256_file(npz) != run["test"]["predictions_sha256"]:
            problems.append("las predicciones no coinciden con su SHA-256")
        if problems:
            raise SystemExit(f"{run['run_id']} no entra al análisis: {problems}")
        run["_path"] = path
        runs.append(run)
    return runs


def sd(x) -> float:
    return float(np.std(x, ddof=1))


def summarize(runs: list[dict]) -> dict:
    t = [r["test"] for r in runs]
    s = [r["summary"] for r in runs]
    acc = np.array([100 * x["acc"] for x in t])
    f1 = np.array([100 * x["macro_f1"] for x in t])
    per_class = np.array([[100 * v for v in x["per_class_acc"]] for x in t])            # semillas x 10
    terc = np.array([[100 * x["acc_by_tercile"][k] for k in TERCILES] for x in t])       # semillas x 3
    class_terc = np.array([[[100 * v for v in row] for row in x["acc_by_class_tercile"]] for x in t])
    for arr in (acc, f1, per_class, terc, class_terc):
        if not np.all(np.isfinite(arr)):
            raise SystemExit("Hay una celda vacía (NaN) en las métricas de test; se reporta en vez de seguir.")
    return {
        "acc": acc, "f1": f1, "acc_mean": acc.mean(), "acc_sd": sd(acc), "f1_mean": f1.mean(), "f1_sd": sd(f1),
        "per_class_mean": per_class.mean(0), "per_class_sd": per_class.std(0, ddof=1),
        "tercile_mean": terc.mean(0), "tercile_sd": terc.std(0, ddof=1),
        "class_tercile_mean": class_terc.mean(0),
        "cm": np.sum([np.array(x["confusion_matrix"]) for x in t], axis=0),
        "median_epoch_s": float(np.median([x["median_epoch_time_s"] for x in s])),
        "median_epoch_s_seeds": [x["median_epoch_time_s"] for x in s],
        "n_params_total": s[0]["n_params_total"], "n_params_trainable": s[0]["n_params_trainable"],
        "best_epochs": [x["best_epoch"] for x in s], "epochs_run": [x["epochs_run"] for x in s],
        "hit_cap": sum(1 for x in s if not x["stopped_early"] and x["epochs_run"] == MAX_EPOCHS),
        "best_val_acc_mean": 100 * float(np.mean([x["best_val_acc"] for x in s])),
        "lr": runs[0]["config"]["lr"], "lr_by_group": runs[0]["lr_by_group"],
        "run_ids": [r["run_id"] for r in runs],
    }


def compare(a_mean, a_sd, b_mean, b_sd) -> dict:
    """Diferencia a - b y si se interpreta: |Δ| >= max(1, DE_a, DE_b)."""
    diff = a_mean - b_mean
    threshold = max(1.0, a_sd, b_sd)
    return {"diff": diff, "threshold": threshold, "interpretable": abs(diff) >= threshold}


def verdict(c: dict) -> str:
    # Sin barras verticales: dentro de una celda de tabla Markdown romperían la tabla.
    return "sí" if c["interpretable"] else f"**no** (umbral {c['threshold']:.2f})"


# ---------- escritura ----------

def write_text(name: str, text: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"  {(OUT / name).relative_to(REPO_ROOT).as_posix()}")


def write_csv(name: str, rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"  {(OUT / name).relative_to(REPO_ROOT).as_posix()}")


def pm(m, s, d=2) -> str:
    return f"{m:.{d}f} ± {s:.{d}f}"


RULE_NOTE = ("Regla (especificación 5.a): una diferencia no se interpreta como ganador si |Δ| < max(1 punto, DE). "
             "Con dos condiciones se usa la mayor de sus DE. DE muestral (ddof=1) de las semillas 0, 1 y 2.\n")


def part_a(class_names, splits_sha) -> dict:
    S = {arm: summarize(load_condition(arm, "none", splits_sha)) for arm in ARMS}
    rows, lines = [], [
        "# Inciso a): cinco configuraciones sin aumento (test, 15,000 imágenes)\n",
        "Accuracy y F1 macro en % (media ± DE de 3 semillas). La semilla 0 es la corrida de la búsqueda con la "
        "LR elegida. s/época = mediana por corrida (entrenamiento + validación); se reporta la mediana de las "
        "tres.\n",
        "| Brazo | LR (backbone / cabeza) | Parámetros totales | Entrenables | Accuracy test | F1 macro test | "
        "Accuracy por semilla | s/época | Mejor época por semilla | Tope de 30 |",
        "|---|---|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        s = S[arm]
        lrs = " / ".join(f"{v:g}" for v in s["lr_by_group"].values())
        lines.append(f"| {ARM_LABEL[arm]} | {lrs} | {s['n_params_total']:,} | {s['n_params_trainable']:,} | "
                     f"{pm(s['acc_mean'], s['acc_sd'])} | {pm(s['f1_mean'], s['f1_sd'])} | "
                     f"{', '.join(f'{v:.2f}' for v in s['acc'])} | {s['median_epoch_s']:.2f} | "
                     f"{', '.join(map(str, s['best_epochs']))} | {s['hit_cap']} de 3 |")
        rows.append({"arm": arm, "lr_by_group": s["lr_by_group"], "n_params_total": s["n_params_total"],
                     "n_params_trainable": s["n_params_trainable"], "acc_mean": s["acc_mean"], "acc_sd": s["acc_sd"],
                     "f1_mean": s["f1_mean"], "f1_sd": s["f1_sd"],
                     **{f"acc_s{i}": v for i, v in enumerate(s["acc"])}, **{f"f1_s{i}": v for i, v in enumerate(s["f1"])},
                     "median_epoch_s": s["median_epoch_s"], "best_epochs": s["best_epochs"],
                     "epochs_run": s["epochs_run"], "hit_cap_30": s["hit_cap"]})
    write_text("a_resumen.md", "\n".join(lines) + "\n")
    write_csv("a_resumen.csv", rows)

    lines = ["# Inciso a): comparaciones entre brazos (test)\n", RULE_NOTE,
             "| A | B | Δ accuracy (A − B) | ¿Se interpreta? | Δ F1 macro | ¿Se interpreta? |", "|---|---|---|---|---|---|"]
    for a, b in itertools.combinations(ARMS[::-1], 2):
        ca = compare(S[a]["acc_mean"], S[a]["acc_sd"], S[b]["acc_mean"], S[b]["acc_sd"])
        cf = compare(S[a]["f1_mean"], S[a]["f1_sd"], S[b]["f1_mean"], S[b]["f1_sd"])
        lines.append(f"| {ARM_LABEL[a]} | {ARM_LABEL[b]} | {ca['diff']:+.2f} | {verdict(ca)} | "
                     f"{cf['diff']:+.2f} | {verdict(cf)} |")
    write_text("a_comparaciones.md", "\n".join(lines) + "\n")

    head = "| Clase | " + " | ".join(ARM_LABEL[a] for a in ARMS) + " |"
    lines = ["# Inciso a): accuracy de test por clase (%, media ± DE de 3 semillas; 1,500 imágenes por clase)\n",
             head, "|---" * (len(ARMS) + 1) + "|"]
    for c, name in enumerate(class_names):
        lines.append(f"| {name} | " + " | ".join(pm(S[a]["per_class_mean"][c], S[a]["per_class_sd"][c]) for a in ARMS) + " |")
    write_text("a_por_clase.md", "\n".join(lines) + "\n")

    lines = ["# Inciso a): accuracy de test por tercil de brillo (%, media ± DE de 3 semillas)\n",
             "Terciles dentro de cada clase con umbrales de train (especificación 4.c). El análisis del inciso c) "
             "va en la fase 4.\n",
             "| Brazo | Oscuro | Medio | Brillante | Máx − mín |", "|---|---|---|---|---|"]
    for a in ARMS:
        m, s = S[a]["tercile_mean"], S[a]["tercile_sd"]
        lines.append(f"| {ARM_LABEL[a]} | " + " | ".join(pm(m[k], s[k]) for k in range(3)) + f" | {m.max() - m.min():.2f} |")
    write_text("a_por_tercil.md", "\n".join(lines) + "\n")
    return S


def part_b(class_names, splits_sha, S_a: dict | None) -> dict:
    S = {}
    for arm in B_ARMS:
        S[(arm, "none")] = S_a[arm] if S_a else summarize(load_condition(arm, "none", splits_sha))
        for aug in AUGS[1:]:
            S[(arm, aug)] = summarize(load_condition(arm, aug, splits_sha))
    rows, lines = [], ["# Inciso b): un aumento a la vez (test, 15,000 imágenes)\n", RULE_NOTE,
                       "| Brazo | Aumento | Accuracy test | F1 macro test | Δ accuracy vs sin aumento | ¿Se interpreta? | "
                       "Δ F1 | ¿Se interpreta? | s/época | Tope de 30 |",
                       "|---|---|---|---|---|---|---|---|---|---|"]
    for arm in B_ARMS:
        base = S[(arm, "none")]
        for aug in AUGS:
            s = S[(arm, aug)]
            if aug == "none":
                ca_txt, cf_txt, ca_v, cf_v = "—", "—", "—", "—"
                ca = cf = {"diff": 0.0, "threshold": None, "interpretable": None}
            else:
                ca = compare(s["acc_mean"], s["acc_sd"], base["acc_mean"], base["acc_sd"])
                cf = compare(s["f1_mean"], s["f1_sd"], base["f1_mean"], base["f1_sd"])
                ca_txt, cf_txt, ca_v, cf_v = f"{ca['diff']:+.2f}", f"{cf['diff']:+.2f}", verdict(ca), verdict(cf)
            lines.append(f"| {ARM_LABEL[arm]} | {AUG_LABEL[aug]} | {pm(s['acc_mean'], s['acc_sd'])} | "
                         f"{pm(s['f1_mean'], s['f1_sd'])} | {ca_txt} | {ca_v} | {cf_txt} | {cf_v} | "
                         f"{s['median_epoch_s']:.2f} | {s['hit_cap']} de 3 |")
            rows.append({"arm": arm, "aug": aug, "acc_mean": s["acc_mean"], "acc_sd": s["acc_sd"],
                         "f1_mean": s["f1_mean"], "f1_sd": s["f1_sd"],
                         **{f"acc_s{i}": v for i, v in enumerate(s["acc"])},
                         "delta_acc_vs_none": ca["diff"], "threshold": ca["threshold"],
                         "interpretable": ca["interpretable"], "median_epoch_s": s["median_epoch_s"],
                         "hit_cap_30": s["hit_cap"], "best_epochs": s["best_epochs"]})
    write_text("b_resumen.md", "\n".join(lines) + "\n")
    write_csv("b_resumen.csv", rows)

    lines = ["# Inciso b): Δ accuracy de test por clase contra el baseline sin aumento (puntos, media de 3 semillas)\n",
             "Un asterisco marca las diferencias que se interpretan: |Δ| >= max(1, DE por clase de las dos condiciones).\n"]
    for arm in B_ARMS:
        base = S[(arm, "none")]
        lines += [f"## {ARM_LABEL[arm]}\n", "| Clase | Baseline | " + " | ".join(AUG_LABEL[a] for a in AUGS[1:]) + " |",
                  "|---" * (len(AUGS) + 1) + "|"]
        for c, name in enumerate(class_names):
            cells = []
            for aug in AUGS[1:]:
                s = S[(arm, aug)]
                cmp_ = compare(s["per_class_mean"][c], s["per_class_sd"][c], base["per_class_mean"][c], base["per_class_sd"][c])
                cells.append(f"{cmp_['diff']:+.2f}{'*' if cmp_['interpretable'] else ''}")
            lines.append(f"| {name} | {base['per_class_mean'][c]:.2f} | " + " | ".join(cells) + " |")
        lines.append("")
    write_text("b_por_clase.md", "\n".join(lines))
    return S


# ---------- figuras ----------

def _style(ax, title=None, xlabel=None, ylabel=None):
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#c2c2c2")
    ax.tick_params(colors=INK2, labelsize=7)
    if title:
        ax.set_title(title, fontsize=9, color=INK, loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=8, color=INK2)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8, color=INK2)


def curves_a() -> None:
    fig, axes = plt.subplots(len(ARMS), 2, figsize=(11, 2.6 * len(ARMS)), squeeze=False)
    for i, arm in enumerate(ARMS):
        lr = chosen_lr(arm)
        for seed in SEEDS:
            r = R.read_json(R.run_path(arm, lr, seed, "none", False))
            h, b = r["history"], r["summary"]["best_epoch"]
            ep = np.arange(1, len(h["val_loss"]) + 1)
            lab = (seed == 0)
            ax = axes[i, 0]
            ax.plot(ep, h["train_loss"], color=C_TRAIN, lw=1.2, ls="--", label="train" if lab else None)
            ax.plot(ep, h["val_loss"], color=C_VAL, lw=1.2, label="validación" if lab else None)
            ax.plot([b], [h["val_loss"][b - 1]], "o", color=C_VAL, ms=4, mec="white", mew=1)
            ax = axes[i, 1]
            ax.plot(ep, 100 * np.array(h["train_acc_running"]), color=C_TRAIN, lw=1.2, ls="--",
                    label="train (modo train)" if lab else None)
            ax.plot(ep, 100 * np.array(h["train_acc_eval"]), color=C_TRAIN_EVAL, lw=1.2, ls=":",
                    label="train (modo eval)" if lab else None)
            ax.plot(ep, 100 * np.array(h["val_acc"]), color=C_VAL, lw=1.2, label="validación" if lab else None)
            ax.plot([b], [100 * h["val_acc"][b - 1]], "o", color=C_VAL, ms=4, mec="white", mew=1)
        _style(axes[i, 0], f"{ARM_LABEL[arm]} (LR {lr:g}): pérdida", "época", "cross entropy")
        _style(axes[i, 1], f"{ARM_LABEL[arm]}: accuracy", "época", "%")
        for ax in axes[i]:
            ax.legend(fontsize=7, frameon=False)
    fig.suptitle("Inciso a): curvas por semilla (3 líneas por serie); el punto marca la mejor época", fontsize=10, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    _save(fig, "a_curvas.png")


def curves_b() -> None:
    for arm in B_ARMS:
        lr = chosen_lr(arm)
        fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
        for aug in AUGS:
            for seed in SEEDS:
                h = R.read_json(R.run_path(arm, lr, seed, aug, False))["history"]
                ep = np.arange(1, len(h["val_loss"]) + 1)
                lab = AUG_LABEL[aug] if seed == 0 else None
                axes[0].plot(ep, h["val_loss"], color=AUG_COLOR[aug], lw=1.1, label=lab)
                axes[1].plot(ep, 100 * np.array(h["val_acc"]), color=AUG_COLOR[aug], lw=1.1, label=lab)
        _style(axes[0], "pérdida de validación", "época", "cross entropy")
        _style(axes[1], "accuracy de validación", "época", "%")
        axes[1].legend(fontsize=7, frameon=False)
        fig.suptitle(f"Inciso b), {ARM_LABEL[arm]} (LR {lr:g}): una línea por semilla y aumento", fontsize=10, color=INK)
        fig.tight_layout(rect=(0, 0, 1, 0.95))
        _save(fig, f"b_curvas_{arm}.png")


def confusion(S: dict, keys: list, labels: list[str], class_names, name: str, ncols: int) -> None:
    nrows = int(np.ceil(len(keys) / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(3.6 * ncols, 3.7 * nrows), squeeze=False)
    short = [n[:6] for n in class_names]
    for ax, key, label in zip(axes.flat, keys, labels):
        cm = S[key]["cm"].astype(float)
        pct = 100 * cm / cm.sum(axis=1, keepdims=True)
        ax.imshow(pct, cmap="Blues", vmin=0, vmax=100)
        for i in range(pct.shape[0]):
            for j in range(pct.shape[1]):
                if pct[i, j] >= 0.5:
                    ax.text(j, i, f"{pct[i, j]:.0f}", ha="center", va="center", fontsize=5.5,
                            color="white" if pct[i, j] > 60 else INK)
        ax.set_xticks(range(10)); ax.set_xticklabels(short, rotation=90, fontsize=6, color=INK2)
        ax.set_yticks(range(10)); ax.set_yticklabels(short, fontsize=6, color=INK2)
        ax.set_xlabel("predicha", fontsize=7, color=INK2); ax.set_ylabel("real", fontsize=7, color=INK2)
        ax.set_title(label, fontsize=8, color=INK, loc="left")
    for ax in list(axes.flat)[len(keys):]:
        ax.axis("off")
    fig.suptitle("Matrices de confusión de test: % por fila (clase real), suma de las 3 semillas; "
                 "se omiten celdas < 0.5%", fontsize=9, color=INK)
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))  # margen inferior para la etiqueta "predicha"
    _save(fig, name)


def test_dots(S: dict, keys: list, labels: list[str], name: str, title: str) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 0.42 * len(keys) + 1.2))
    y = np.arange(len(keys))[::-1]
    for yi, key in zip(y, keys):
        s = S[key]
        ax.plot(s["acc"], [yi] * 3, "o", color=C_TRAIN, ms=3.5, alpha=0.45)
        ax.errorbar(s["acc_mean"], yi, xerr=s["acc_sd"], fmt="o", color=C_TRAIN, ms=6, lw=1.5, capsize=3,
                    mec="white", mew=1)
        ax.text(s["acc_mean"], yi + 0.28, f"{s['acc_mean']:.2f} ± {s['acc_sd']:.2f}", ha="center", fontsize=6.5, color=INK)
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=7.5, color=INK)
    _style(ax, title, "accuracy de test (%): puntos tenues = semillas; punto con barra = media ± DE")
    fig.tight_layout()
    _save(fig, name)


def _save(fig, name: str) -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, dpi=130, facecolor="white")
    plt.close(fig)
    print(f"  {(FIG / name).relative_to(REPO_ROOT).as_posix()}")


# ---------- main ----------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", required=True, choices=["a", "b", "all"])
    args = ap.parse_args()
    splits, splits_sha = load_splits()
    class_names = sorted(splits["class_to_idx"], key=splits["class_to_idx"].get)
    S_a = S_b = None
    print("Escribiendo:")
    if args.part in ("a", "all"):
        S_a = part_a(class_names, splits_sha)
        curves_a()
        confusion({(a, "none"): S_a[a] for a in ARMS}, [(a, "none") for a in ARMS],
                  [ARM_LABEL[a] for a in ARMS], class_names, "a_confusion.png", ncols=5)
        test_dots({a: S_a[a] for a in ARMS}, ARMS, [ARM_LABEL[a] for a in ARMS], "a_test.png",
                  "Inciso a): accuracy de test por brazo")
    if args.part in ("b", "all"):
        S_b = part_b(class_names, splits_sha, S_a)
        curves_b()
        keys = [(arm, aug) for arm in B_ARMS for aug in AUGS]
        labels = [f"{'Desde cero' if arm == 'scratch' else 'Completo'}: {AUG_LABEL[aug]}" for arm, aug in keys]
        confusion(S_b, keys, labels, class_names, "b_confusion.png", ncols=5)
        test_dots(S_b, keys, labels, "b_test.png", "Inciso b): accuracy de test por brazo y aumento")

    used = {}
    for S in (S_a or {}, S_b or {}):
        for s in S.values():
            for rid in s["run_ids"]:
                used[rid] = None
    manifest = {"created_at": R.now(), **git_info(), "splits_sha256": splits_sha,
                "splits_file_sha256": sha256_file(SPLITS_PATH), "part": args.part, "runs": {}}
    for rid in used:
        phase = "a" if rid.endswith("__none") else "b"
        p = R.RESULTS_ROOT / phase / f"{rid}.json"
        run = R.read_json(p)
        manifest["runs"][rid] = {"json_sha256": sha256_file(p), "predictions_sha256": run["test"]["predictions_sha256"]}
    R.write_json(OUT / "manifest.json", manifest)
    print(f"  results/analysis/manifest.json ({len(used)} corridas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
