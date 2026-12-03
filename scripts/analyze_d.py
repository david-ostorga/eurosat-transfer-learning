"""Inciso d): filtros de la primera capa de cuatro modelos (semilla 0) y cambio de su norma L2
(especificación 4.h; decisión 3).

Modelos (todos con semilla 0 y la LR elegida; checkpoints verificados contra el SHA-256 de su JSON):
  1. ResNet-18 preentrenada antes de entrenar: conv1 de IMAGENET1K_V1 (archivo de torch hub, verificado
     contra el SHA-256 registrado en la corrida del fine-tuning completo)
  2. ResNet-18 preentrenada después del fine-tuning completo: conv1 de full, semilla 0
  3. ResNet-18 aleatoria entrenada: conv1 de resnet_random, semilla 0
  4. SimpleCNN entrenada: conv_layers.0 de scratch, semilla 0
Visualización: cada filtro normalizado por separado (min-max sobre sus 3 x k x k valores) y mostrado
como RGB: el canal 0 del filtro pesa la entrada R, el 1 la G y el 2 la B. Todos los filtros se amplían
por vecino más cercano (sin interpolar) al mismo tamaño en pantalla: 7x7 x3 y 3x3 x7.

Métricas de cambio entre 1 y 2, sobre W = conv1.weight (64 x 3 x 7 x 7):
  principal:   ||W_ft − W_pre|| / ||W_pre||          (cuánto se movieron los pesos)
  secundaria:  (||W_ft|| − ||W_pre||) / ||W_pre||     (cuánto cambió su tamaño)
  más la distribución por filtro de la principal (mediana y máximo).
Predicción: < 10%; se cambia de opinión si supera 30%.

Verificaciones adicionales: el conv1 del congelado y del parcial (semilla 0) debe ser idéntico bit a
bit al preentrenado, porque esas configuraciones no lo entrenan.

Complementario (fuera de la especificación, que pide semilla 0): las dos métricas para las semillas 1 y 2.

Escribe en results/analysis/: d_normas.md, figures/d_filtros.png y d_manifest.json.

Uso:  uv run python scripts/analyze_d.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze as A  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402

from eurosat_tl import results as R  # noqa: E402
from eurosat_tl.experiment import pretrained_info  # noqa: E402
from eurosat_tl.repro import REPO_ROOT, git_info, sha256_file  # noqa: E402
from eurosat_tl.splits import load_splits  # noqa: E402

PRETRAINED_PATH = Path(torch.hub.get_dir()) / "checkpoints" / "resnet18-f37072fd.pth"


def run_for(arm: str, seed: int, splits_sha: str) -> dict:
    run = A.load_condition(arm, "none", splits_sha)[seed]  # misma validación que el análisis de a)
    return run


def first_layer(run: dict, key: str) -> torch.Tensor:
    path = REPO_ROOT / run["checkpoint"]["path"]
    if sha256_file(path) != run["checkpoint"]["sha256"]:
        raise SystemExit(f"El checkpoint de {run['run_id']} no coincide con su SHA-256.")
    return torch.load(path, map_location="cpu", weights_only=True)[key].detach().double()


def pretrained_conv1(expected_sha: str) -> torch.Tensor:
    info = pretrained_info()
    if info["sha256"] != expected_sha or sha256_file(PRETRAINED_PATH) != expected_sha:
        raise SystemExit("Los pesos de ImageNet no coinciden con el SHA-256 registrado en las corridas.")
    return torch.load(PRETRAINED_PATH, map_location="cpu", weights_only=True)["conv1.weight"].detach().double()


def change_metrics(w_ft: torch.Tensor, w_pre: torch.Tensor) -> dict:
    n_pre = torch.linalg.vector_norm(w_pre)
    per_filter = (torch.linalg.vector_norm((w_ft - w_pre).flatten(1), dim=1)
                  / torch.linalg.vector_norm(w_pre.flatten(1), dim=1))
    return {"rel_change": float(torch.linalg.vector_norm(w_ft - w_pre) / n_pre),
            "rel_norm_change": float((torch.linalg.vector_norm(w_ft) - n_pre) / n_pre),
            "per_filter_median": float(per_filter.median()), "per_filter_max": float(per_filter.max()),
            "norm_pre": float(n_pre), "norm_ft": float(torch.linalg.vector_norm(w_ft))}


FILTER_PX = 21  # lado en píxeles de cada filtro en la figura: 7x7 se amplía x3 y 3x3 se amplía x7


def filter_grid(ax, w: torch.Tensor, ncols: int, title: str) -> None:
    """Cada filtro (3 x k x k) normalizado por separado a [0, 1] y mostrado como RGB, ampliado por vecino
    más cercano (cada peso se repite como un bloque de píxeles; sin interpolar) a FILTER_PX x FILTER_PX."""
    n, _, k, _ = w.shape
    scale = FILTER_PX // k
    if scale * k != FILTER_PX:
        raise ValueError(f"FILTER_PX={FILTER_PX} no es múltiplo del tamaño de filtro {k}")
    nrows = int(np.ceil(n / ncols))
    pad, size = 3, FILTER_PX
    canvas = np.ones((nrows * (size + pad) + pad, ncols * (size + pad) + pad, 3))
    for i in range(n):
        f = w[i].numpy()
        f = (f - f.min()) / (f.max() - f.min()) if f.max() > f.min() else np.zeros_like(f)
        f = f.repeat(scale, axis=1).repeat(scale, axis=2)  # vecino más cercano: bloques de scale x scale
        r, c = divmod(i, ncols)
        canvas[pad + r * (size + pad): pad + r * (size + pad) + size,
               pad + c * (size + pad): pad + c * (size + pad) + size] = f.transpose(1, 2, 0)
    ax.imshow(canvas, interpolation="nearest")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontsize=8.5, color=A.INK, loc="left")


def main() -> int:
    _, splits_sha = load_splits()
    full0 = run_for("full", 0, splits_sha)
    w_pre = pretrained_conv1(full0["pretrained_weights"]["sha256"])
    w_ft = first_layer(full0, "conv1.weight")
    rand0 = run_for("resnet_random", 0, splits_sha)
    w_rand = first_layer(rand0, "conv1.weight")
    scr0 = run_for("scratch", 0, splits_sha)
    w_scr = first_layer(scr0, "conv_layers.0.weight")

    checks = {}
    for arm in ("frozen", "partial"):
        w = first_layer(run_for(arm, 0, splits_sha), "conv1.weight")
        checks[arm] = bool(torch.equal(w, w_pre))
    if not all(checks.values()):
        raise SystemExit(f"conv1 del congelado o del parcial no es idéntico al preentrenado: {checks}")

    main_m = change_metrics(w_ft, w_pre)
    extra = {s: change_metrics(first_layer(run_for("full", s, splits_sha), "conv1.weight"), w_pre) for s in (1, 2)}

    print("Escribiendo:")
    lines = [
        "# Inciso d): cambio de la primera capa (conv1) entre la ResNet-18 preentrenada y el fine-tuning completo\n",
        f"W = conv1.weight ({tuple(w_pre.shape)[0]} x {tuple(w_pre.shape)[1]} x {tuple(w_pre.shape)[2]} x "
        f"{tuple(w_pre.shape)[3]}). Fine-tuning completo con LR {full0['config']['lr']:g} (backbone), semilla 0.\n",
        "| Métrica | Semilla 0 |", "|---|---|",
        f"| **Principal**: ‖W_ft − W_pre‖ / ‖W_pre‖ | **{100 * main_m['rel_change']:.2f}%** |",
        f"| Secundaria: (‖W_ft‖ − ‖W_pre‖) / ‖W_pre‖ | {100 * main_m['rel_norm_change']:+.2f}% |",
        f"| Principal por filtro: mediana | {100 * main_m['per_filter_median']:.2f}% |",
        f"| Principal por filtro: máximo | {100 * main_m['per_filter_max']:.2f}% |",
        f"| ‖W_pre‖ / ‖W_ft‖ | {main_m['norm_pre']:.4f} / {main_m['norm_ft']:.4f} |",
        "",
        "Predicción de la especificación: cambio relativo menor a 10%; se cambia de opinión si supera 30%.\n",
        "Verificación: el conv1 del congelado y del parcial (semilla 0) es idéntico bit a bit al preentrenado: "
        f"{'sí' if all(checks.values()) else 'NO'}.\n",
        "## Complementario (fuera de la especificación, que pide semilla 0)\n",
        "| Semilla | Principal | Secundaria |", "|---|---|---|"]
    for s, m in extra.items():
        lines.append(f"| {s} | {100 * m['rel_change']:.2f}% | {100 * m['rel_norm_change']:+.2f}% |")
    A.write_text("d_normas.md", "\n".join(lines) + "\n")

    fig, axes = plt.subplots(1, 4, figsize=(15, 4.4), gridspec_kw={"width_ratios": [1, 1, 1, 1]})
    filter_grid(axes[0], w_pre.float(), 8, "ResNet-18 preentrenada (antes)")
    filter_grid(axes[1], w_ft.float(), 8, f"ResNet-18 tras fine-tuning completo\n(cambio {100 * main_m['rel_change']:.1f}%)")
    filter_grid(axes[2], w_rand.float(), 8, "ResNet-18 aleatoria entrenada")
    filter_grid(axes[3], w_scr.float(), 8, "SimpleCNN entrenada (32 filtros 3x3,\nampliados x7 por vecino más cercano)")
    fig.suptitle("Inciso d): filtros de la primera capa, semilla 0; cada filtro normalizado por separado "
                 "(min-max) y mostrado como RGB", fontsize=10, color=A.INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    A._save(fig, "d_filtros.png")

    R.write_json(A.OUT / "d_manifest.json", {
        "created_at": R.now(), **git_info(), "pretrained_sha256": full0["pretrained_weights"]["sha256"],
        "runs": {r["run_id"]: r["checkpoint"]["sha256"] for r in (full0, rand0, scr0)},
        "metrics_seed0": main_m, "metrics_complementary": {str(k): v for k, v in extra.items()},
        "checks_conv1_identical_to_pretrained": checks})
    print("  results/analysis/d_manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
