"""Evalúa el test UNA vez sobre la mejor época guardada de una corrida.

Se niega si la corrida es smoke, si ya tiene test, si no está completa, si no es una corrida final
válida, si su LR no es la elegida por la búsqueda o si tiene la regla de alto sin revisar. Normalmente no hace falta llamarlo a mano: lr_search.py y train_run.py
--test lo usan.

Uso:  uv run python scripts/evaluate_test.py --run results/eurosat/a/frozen__lr0.003__s1__none.json --device cuda
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from eurosat_tl import experiment as E
from eurosat_tl import results as R
from eurosat_tl.repro import REPO_ROOT, resolve_device


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True, type=Path)
    ap.add_argument("--device", required=True, choices=["cuda", "mps", "cpu"])
    args = ap.parse_args()
    path = args.run if args.run.is_absolute() else REPO_ROOT / args.run
    run = R.read_json(path)
    ctx = E.load_context(resolve_device(args.device), run["config"].get("subset_per_class"))
    try:
        E.evaluate_test(ctx, path)
    except E.StopRuleTriggered as exc:
        print(exc)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
