"""Búsqueda de learning rate de un brazo con la semilla 0 (especificación 4.e y 4.g).

Corre (o reutiliza, si ya están completas) las LR de la cuadrícula, elige la de mayor val_acc en la
mejor época (empate: menor val_loss) y guarda results/eurosat/a/lr_selection__<brazo>.json.
- Si la elegida no cae en un extremo: la selección es final y se evalúa el test SOLO de esa corrida,
  que es el resultado de la semilla 0 (con --smoke no se evalúa test).
- Si una corrida dispara la regla de alto, todo se detiene (código 3) hasta revisarla; después se
  repite el comando con --ack-stop-rule RUN_ID.
- Si cae en un extremo: se detiene con status "pending_extension" (código de salida 2) y no evalúa
  test. Con tu aprobación, --extend low|high agrega un paso en escala log; si sigue en el extremo,
  la selección queda final con la limitación documentada.

Uso:
  uv run python scripts/lr_search.py --arm scratch --device cuda
  uv run python scripts/lr_search.py --arm scratch --device cuda --extend high   # solo con aprobación
"""
from __future__ import annotations

import argparse
import sys

from eurosat_tl import experiment as E
from eurosat_tl.models import ARMS
from eurosat_tl.repro import resolve_device


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", required=True, choices=list(ARMS))
    ap.add_argument("--device", required=True, choices=["cuda", "mps", "cpu"])
    ap.add_argument("--extend", choices=["low", "high"], help="extensión aprobada de un paso")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--epochs", type=int, help="solo con --smoke")
    ap.add_argument("--subset", type=int, help="solo con --smoke")
    ap.add_argument("--allow-dirty", action="store_true", help="solo para pruebas; queda registrado")
    ap.add_argument("--ack-stop-rule", action="append", default=[], metavar="RUN_ID",
                    help="marca como revisada la regla de alto de esa corrida (solo tras revisarla)")
    args = ap.parse_args()
    if not args.smoke and (args.epochs or args.subset):
        raise SystemExit("--epochs y --subset solo se permiten con --smoke.")

    device = resolve_device(args.device)
    ctx = E.load_context(device, args.subset if args.smoke else None)
    if not args.smoke:
        E.preflight_final(ctx, args.allow_dirty)
    print(f"Búsqueda de LR: {args.arm}, cuadrícula {ARMS[args.arm].lr_grid}, semilla 0, device={device.type}, "
          f"commit={ctx.env['git_commit'][:7]} dirty={ctx.env['git_dirty']}")
    try:
        sel = E.lr_search(ctx, args.arm, args.extend, args.smoke, args.epochs,
                          acknowledged=tuple(args.ack_stop_rule))
    except E.StopRuleTriggered as exc:
        print(f"\n{exc}\nNo se eligió LR ni se evaluó test.")
        return 3

    print("\nLR | mejor época | val_acc en la mejor época | aciertos | val_loss")
    for lr, row in sel["table"].items():
        mark = "  <- elegida" if float(lr) == sel["chosen_lr"] else ""
        print(f"{lr:>7} | {row['best_epoch']:>11} | {100 * row['best_val_acc']:>25.2f}% | "
              f"{row['best_val_correct']:>8} | {row['best_val_loss']:.4f}{mark}")
    if sel["status"] == "pending_extension":
        print(f"\nALTO: la LR elegida ({sel['chosen_lr']:g}) cae en el extremo '{sel['edge']}' de la cuadrícula. "
              f"No se evaluó test. Extender un paso requiere aprobación: --extend {sel['edge']}.")
        return 2
    if sel["limitation"]:
        print("\nLIMITACIÓN:", sel["limitation"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
