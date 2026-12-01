"""Una corrida de EuroSAT (un brazo, una LR, una semilla, un aumento).

Corridas finales (sin --smoke): solo con --device cuda, árbol limpio y la LR elegida por la búsqueda
(--lr-from-selection). La semilla 0 sin aumento la corre lr_search.py, no este script.

Uso:
  uv run python scripts/train_run.py --arm frozen --seed 1 --lr-from-selection --device cuda --test
  uv run python scripts/train_run.py --arm full --seed 2 --aug hue --lr-from-selection --device cuda --test
  uv run python scripts/train_run.py --arm scratch --seed 0 --lr 1e-3 --device cuda --smoke --epochs 2
El smoke nunca evalúa test. Si la regla de alto se dispara, la corrida queda guardada sin test y el
script sale con código 3; después de revisarla, se repite el comando con --ack-stop-rule RUN_ID.
"""
from __future__ import annotations

import argparse
import sys

from eurosat_tl import experiment as E
from eurosat_tl import results as R
from eurosat_tl.augment import AUG_CONDITIONS
from eurosat_tl.models import ARMS
from eurosat_tl.repro import resolve_device


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", required=True, choices=list(ARMS))
    ap.add_argument("--seed", required=True, type=int)
    ap.add_argument("--device", required=True, choices=["cuda", "mps", "cpu"])
    lr = ap.add_mutually_exclusive_group(required=True)
    lr.add_argument("--lr", type=float, help="solo con --smoke")
    lr.add_argument("--lr-from-selection", action="store_true", help="LR elegida por lr_search.py (semilla 0)")
    ap.add_argument("--aug", default="none", choices=list(AUG_CONDITIONS))
    ap.add_argument("--test", action="store_true", help="evaluar el test al terminar (nunca con --smoke)")
    ap.add_argument("--ack-stop-rule", action="append", default=[], metavar="RUN_ID",
                    help="marca como revisada la regla de alto de esa corrida (solo tras revisarla)")
    ap.add_argument("--smoke", action="store_true", help="corrida de prueba: salida en runs/smoke/")
    ap.add_argument("--epochs", type=int, help="tope de épocas (solo con --smoke)")
    ap.add_argument("--subset", type=int, help="imágenes por clase en train/val/test (solo con --smoke)")
    ap.add_argument("--allow-dirty", action="store_true", help="solo para pruebas; queda registrado")
    args = ap.parse_args()

    if args.smoke and args.test:
        raise SystemExit("El smoke nunca evalúa test.")
    if not args.smoke:
        if args.lr is not None or args.epochs or args.subset:
            raise SystemExit("--lr, --epochs y --subset solo se permiten con --smoke.")
        if args.seed == 0 and args.aug == "none":
            raise SystemExit("La semilla 0 sin aumento es la corrida de la búsqueda: usa lr_search.py.")
    device = resolve_device(args.device)
    ctx = E.load_context(device, args.subset if args.smoke else None)
    if not args.smoke:
        E.preflight_final(ctx, args.allow_dirty)

    if args.lr_from_selection:
        chosen = E._chosen_lr(args.arm, smoke=args.smoke)
        if chosen is None:
            raise SystemExit(f"No hay selección final de LR para {args.arm}.")
        lr_value = chosen
    else:
        lr_value = args.lr

    print(f"{args.arm} lr={lr_value:g} seed={args.seed} aug={args.aug} device={device.type} "
          f"smoke={args.smoke} commit={ctx.env['git_commit'][:7]} dirty={ctx.env['git_dirty']}")
    path = R.run_path(args.arm, lr_value, args.seed, args.aug, args.smoke)
    existing = R.read_json(path) if path.exists() else None
    try:
        if existing and existing["status"] == "completed" and args.ack_stop_rule:
            # Corrida ya entrenada que se detuvo por la regla de alto: se marca como revisada y se sigue.
            E.enforce_stop_rule(path, tuple(args.ack_stop_rule))
            run = R.read_json(path)
        else:
            run = E.execute_run(ctx, args.arm, lr_value, args.seed, args.aug, args.smoke, args.epochs)
            report(run)
        if args.test:  # nunca con --smoke (se rechazó arriba)
            E.evaluate_test(ctx, path)
    except E.StopRuleTriggered as exc:
        report(R.read_json(path))
        print(f"\n{exc}")
        return 3
    return 0


def report(run: dict) -> None:
    h, s = run["history"], run["summary"]
    print(f"\nMejor época {s['best_epoch']} de {s['epochs_run']}: val_acc={100 * s['best_val_acc']:.2f}% "
          f"val_loss={s['best_val_loss']:.4f}  (parada temprana: {s['stopped_early']})")
    print("época | s/época (train+val) | preprocesamiento (s) | % prepro | train en modo eval (s)")
    for e, (dt, dd, de) in enumerate(zip(h["epoch_time_s"], h["data_time_s"], h["train_eval_time_s"]), 1):
        print(f"{e:>5} | {dt:>19.2f} | {dd:>20.2f} | {100 * dd / dt:>7.1f}% | {de:>22.2f}")
    print(f"mediana de s/época (train+val): {s['median_epoch_time_s']:.2f}")
    if s["flags"]:
        print("Épocas con val_acc > train_acc_eval (registro):", *s["flags"], sep="\n  ")


if __name__ == "__main__":
    sys.exit(main())
