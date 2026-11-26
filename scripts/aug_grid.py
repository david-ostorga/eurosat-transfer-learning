"""Cuadrículas visuales de aumentos (sección 4.d de la especificación).

Imágenes: dos imágenes distintas de train por clase (A y B), elegidas con la semilla 0.

1) results/figures/aug_grid.png — por clase (una fila): A y B, cada una con su original y
   una realización de cada uno de los 4 aumentos (por muestra, semilla 0). El título de
   cada celda dice el parámetro sorteado: simetría resultante y sorteos de flips/rotación,
   R/B sí/no, desplazamiento de tono y área del recorte.
2) results/figures/aug_grid_d4.png — para las mismas A y B, las 8 simetrías del cuadrado
   de forma determinista (sin sorteo), cada una con su nombre.

Todo a 224x224 tal como lo ve la red (antes de normalizar).

Uso:  uv run python scripts/aug_grid.py
También crea la plantilla verification/aug_grid_clasificacion.md si no existe
(no la sobreescribe, para no borrar anotaciones).
"""
from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from eurosat_tl.augment import AUG_CONDITIONS, D4_ELEMENTS, PerSampleAugment, d4_name
from eurosat_tl.data import load_eurosat
from eurosat_tl.preprocess import resize_to_model, to_float01
from eurosat_tl.repro import REPO_ROOT, set_seed
from eurosat_tl.splits import load_splits

SEED = 0
N_IMAGES_PER_CLASS = 2
FIG_DIR = REPO_ROOT / "results" / "figures"
OUT_PNG = FIG_DIR / "aug_grid.png"
OUT_D4 = FIG_DIR / "aug_grid_d4.png"
TEMPLATE = REPO_ROOT / "verification" / "aug_grid_clasificacion.md"

LABELS_ES = {
    "flip_rot": "flips + rot. 90°",
    "channel_swap": "intercambio R/B (p=0.5)",
    "hue": "tono (hue=0.5)",
    "crop": "recorte 5-15%",
}
D4_SHORT = {
    "identidad": "identidad",
    "rot. 90° antihorario": "rot. 90° antih.",
    "rot. 180°": "rot. 180°",
    "rot. 270° antihorario": "rot. 270° antih.",
    "flip H (espejo izq.-der.)": "flip H",
    "flip V (espejo arriba-abajo)": "flip V",
    "transpuesta (diagonal principal)": "transpuesta",
    "antitranspuesta (diagonal secundaria)": "antitranspuesta",
}


def choose_images(labels: np.ndarray, train: np.ndarray, n_classes: int) -> dict[int, list[int]]:
    """Dos imágenes distintas de train por clase, sin reemplazo, con np.random.default_rng(0)."""
    rng = np.random.default_rng(SEED)
    chosen = {}
    for c in range(n_classes):
        pool = np.sort(train[labels[train] == c])
        chosen[c] = sorted(int(i) for i in rng.choice(pool, size=N_IMAGES_PER_CLASS, replace=False))
    return chosen


def describe(condition: str, p: dict) -> str:
    """Texto del parámetro sorteado para el título de la celda."""
    if condition == "flip_rot":
        net = D4_SHORT[d4_name(p["hflip"], p["vflip"], p["rot90_k"])]
        draw = (f"H {'sí' if p['hflip'] else 'no'}, V {'sí' if p['vflip'] else 'no'}, "
                f"rot {90 * p['rot90_k']}°")
        return f"D4: {net}\n({draw})"
    if condition == "channel_swap":
        return f"R/B: {'sí' if p['swap_rb'] else 'no'}"
    if condition == "hue":
        h = float(p["hue_factor"])
        return f"tono: {h:+.3f}\n({h * 360:+.0f}° del círculo)"
    if condition == "crop":
        area = p["height"] * p["width"] / (64 * 64)
        return f"recorte: {100 * area:.1f}% área\n{p['height']}x{p['width']} px en ({p['top']},{p['left']})"
    raise ValueError(condition)


def _top_margin(fig, inches: float) -> tuple[float, float, float, float]:
    """rect para tight_layout que reserva `inches` arriba para el suptitle."""
    return (0.0, 0.0, 1.0, 1.0 - inches / fig.get_figheight())


def show(ax, img: torch.Tensor, title: str, highlight: bool = False) -> None:
    ax.imshow(img.permute(1, 2, 0).clamp(0, 1).numpy())
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(title, fontsize=6.5)
    if highlight:
        for side in ax.spines.values():
            side.set_edgecolor("crimson"); side.set_linewidth(1.5)


def sampled_grid(images, chosen, idx_to_class, conditions) -> None:
    set_seed(SEED)
    n_classes = len(chosen)
    per_image = 1 + len(conditions)
    n_cols = N_IMAGES_PER_CLASS * per_image
    fig, axes = plt.subplots(n_classes, n_cols, figsize=(1.75 * n_cols, 2.0 * n_classes))
    for c in range(n_classes):
        ids = chosen[c]
        x = to_float01(torch.from_numpy(np.array(images[ids])))  # copia: el caché es memmap de solo lectura
        # Cada aumento se aplica al lote de las dos imágenes; cada muestra recibe sus propios parámetros.
        cols = [("original", resize_to_model(x), [None] * len(ids))]
        for cond in conditions:
            out, params = PerSampleAugment(cond).apply_with_params(x)
            cols.append((cond, out, params))
        for k, img_idx in enumerate(ids):
            tag = "AB"[k]
            for j, (cond, batch, params) in enumerate(cols):
                title = f"{tag}: original ({img_idx})" if cond == "original" else f"{tag} · {describe(cond, params[k])}"
                show(axes[c, k * per_image + j], batch[k], title, highlight=(cond == "original"))
        axes[c, 0].set_ylabel(idx_to_class[c], fontsize=8)
    order = " | ".join(["original"] + [LABELS_ES[c] for c in conditions])
    fig.suptitle("Aumentos por muestra (semilla 0) — dos imágenes de train por clase (A y B)\n"
                 f"columnas por imagen: {order}", fontsize=10)
    fig.tight_layout(rect=_top_margin(fig, 0.7))
    fig.savefig(OUT_PNG, dpi=120)
    plt.close(fig)
    print(f"Guardado {OUT_PNG}")


def d4_grid(images, chosen, idx_to_class) -> None:
    """Las 8 simetrías, deterministas, para A y B de cada clase (una fila por imagen)."""
    rows = [(c, k, idx) for c in range(len(chosen)) for k, idx in enumerate(chosen[c])]
    n_cols = len(D4_ELEMENTS)
    fig, axes = plt.subplots(len(rows), n_cols, figsize=(1.55 * n_cols, 1.75 * len(rows)))
    for r, (c, k, idx) in enumerate(rows):
        x = to_float01(torch.from_numpy(np.array(images[idx])))  # (3,64,64)
        for j, (name, fn) in enumerate(D4_ELEMENTS):
            img = resize_to_model(fn(x).unsqueeze(0))[0]  # simetría en 64x64, después resize
            show(axes[r, j], img, D4_SHORT[name], highlight=(j == 0))
        axes[r, 0].set_ylabel(f"{idx_to_class[c]} {'AB'[k]}\n({idx})", fontsize=7)
    fig.suptitle("Las 8 simetrías del cuadrado (deterministas) — mismas imágenes A y B de aug_grid.png\n"
                 "rotaciones en sentido antihorario; transpuesta = espejo sobre la diagonal principal "
                 "(sup. izq.-inf. der.); antitranspuesta = espejo sobre la diagonal secundaria",
                 fontsize=10)
    fig.tight_layout(rect=_top_margin(fig, 0.7))
    fig.savefig(OUT_D4, dpi=110)
    plt.close(fig)
    print(f"Guardado {OUT_D4}")


def write_template(chosen, idx_to_class, conditions) -> None:
    if TEMPLATE.exists():
        print(f"La plantilla ya existe, no se toca: {TEMPLATE}")
        return
    TEMPLATE.parent.mkdir(parents=True, exist_ok=True)
    n_classes = len(chosen)
    image_rows = "\n".join(f"| {idx_to_class[c]} | {chosen[c][0]} | {chosen[c][1]} |" for c in range(n_classes))
    aug_rows = "\n".join(f"| {LABELS_ES[c]} | | |" for c in conditions)
    d4_rows = "\n".join(f"| {name} | | |" for name, _ in D4_ELEMENTS[1:])
    text = (
        "# Clasificación de los aumentos antes de entrenar\n\n"
        "Generado con `scripts/aug_grid.py` (semilla 0). Dos imágenes de train por clase, elegidas con\n"
        "`np.random.default_rng(0)` sin reemplazo:\n\n"
        "| Clase | Imagen A (índice del dataset) | Imagen B (índice del dataset) |\n"
        "|---|---|---|\n"
        f"{image_rows}\n\n"
        "Fecha de la anotación: \n\n"
        "## 1. Aumentos sorteados (`results/figures/aug_grid.png`)\n\n"
        "Cada imagen con su original y una realización de cada aumento (por muestra). El título de cada\n"
        "celda indica el parámetro sorteado.\n\n"
        "| Aumento | ¿Preserva o rompe la etiqueta? | Observaciones (clases afectadas) |\n"
        "|---|---|---|\n"
        f"{aug_rows}\n\n"
        "## 2. Simetrías del cuadrado (`results/figures/aug_grid_d4.png`)\n\n"
        "Las 8 simetrías de forma determinista (sin depender del sorteo). El aumento de flips + rotación\n"
        "produce cada una con probabilidad 1/8.\n\n"
        "| Simetría | ¿Preserva la etiqueta? | Observaciones (clases donde la orientación parece importar) |\n"
        "|---|---|---|\n"
        f"{d4_rows}\n\n"
        "Conclusión sobre flips + rotaciones: \n"
    )
    with open(TEMPLATE, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"Plantilla creada: {TEMPLATE}")


def main() -> int:
    images, labels, class_to_idx, _ = load_eurosat()
    splits, _ = load_splits(labels=labels)
    train = np.asarray(splits["indices"]["train"])
    idx_to_class = {v: k for k, v in class_to_idx.items()}
    conditions = [c for c in AUG_CONDITIONS if c != "none"]
    chosen = choose_images(labels, train, len(class_to_idx))
    for c in range(len(class_to_idx)):
        print(f"  {idx_to_class[c]:<22} A={chosen[c][0]:>5}  B={chosen[c][1]:>5}")

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    sampled_grid(images, chosen, idx_to_class, conditions)
    d4_grid(images, chosen, idx_to_class)
    write_template(chosen, idx_to_class, conditions)
    return 0


if __name__ == "__main__":
    sys.exit(main())
