"""Early stopping (paciencia 5 sobre val_loss, restaura la mejor época) y regla de selección de LR."""
import pytest
import torch
from torch import nn

from eurosat_tl.train import EarlyStopping, evaluate, fit, select_lr


class Tagged(nn.Module):
    def __init__(self):
        super().__init__()
        self.w = nn.Parameter(torch.zeros(1))


def _run(losses):
    m, es = Tagged(), EarlyStopping(patience=5)
    stopped_at = None
    for epoch, loss in enumerate(losses, start=1):
        m.w.data.fill_(epoch)  # la "época" queda grabada en el peso
        if es.step(epoch, loss, m):
            stopped_at = epoch
            break
    return es, stopped_at


def test_stops_after_five_epochs_without_improvement():
    es, stopped = _run([1.0, 0.8, 0.9, 0.85, 0.81, 0.82, 0.83, 0.1])
    assert es.best_epoch == 2 and stopped == 7  # épocas 3-7 sin mejora; la 8 nunca se corre
    assert es.best_state["w"].item() == 2.0


def test_tie_is_not_improvement():
    es, _ = _run([1.0, 0.8, 0.8, 0.9])
    assert es.best_epoch == 2 and es.bad_epochs == 2


def test_runs_to_max_when_improving():
    es, stopped = _run([1.0 - 0.01 * i for i in range(30)])
    assert stopped is None and es.best_epoch == 30


def _summary(correct, loss):
    return {"best_val_correct": correct, "best_val_acc": correct / 3000, "best_val_loss": loss, "best_epoch": 5}


def test_select_lr_rule():
    grid = (3e-5, 1e-4, 3e-4)
    r = select_lr({3e-5: _summary(2800, 0.30), 1e-4: _summary(2850, 0.40), 3e-4: _summary(2820, 0.20)}, grid)
    assert r["chosen_lr"] == 1e-4 and not r["at_edge"]
    # empate en aciertos: gana la menor val_loss
    r = select_lr({3e-5: _summary(2850, 0.30), 1e-4: _summary(2850, 0.25), 3e-4: _summary(2800, 0.1)}, grid)
    assert r["chosen_lr"] == 1e-4
    # extremos
    r = select_lr({3e-5: _summary(2900, 0.3), 1e-4: _summary(2850, 0.2), 3e-4: _summary(2800, 0.1)}, grid)
    assert r["at_edge"] and r["edge"] == "low"
    r = select_lr({3e-5: _summary(2700, 0.3), 1e-4: _summary(2850, 0.2), 3e-4: _summary(2860, 0.4)}, grid)
    assert r["at_edge"] and r["edge"] == "high"
    with pytest.raises(ValueError):
        select_lr({3e-5: _summary(1, 1.0)}, grid)


def _tiny(n, seed):
    g = torch.Generator().manual_seed(seed)
    return (torch.randint(0, 256, (n, 3, 64, 64), generator=g, dtype=torch.uint8),
            torch.randint(0, 10, (n,), generator=g))


def test_fit_restores_best_epoch_and_is_reproducible():
    tr, va = _tiny(16, 0), _tiny(8, 1)
    stats = ((0.5, 0.5, 0.5), (0.25, 0.25, 0.25))
    a = fit("scratch", 3e-3, 0, tr, va, *stats, max_epochs=4, log=lambda *_: None)
    b = fit("scratch", 3e-3, 0, tr, va, *stats, max_epochs=4, log=lambda *_: None)
    assert a["history"]["val_loss"] == b["history"]["val_loss"]
    s = a["summary"]
    assert s["best_val_loss"] == min(a["history"]["val_loss"])
    # el modelo devuelto es el de la mejor época: re-evaluarlo da su val_loss
    assert evaluate(a["model"], *va, *stats)["loss"] == pytest.approx(s["best_val_loss"], rel=1e-6)
    assert s["n_params_total"] == 422_218 and s["n_params_trainable"] == 422_218


def test_fit_requires_head_init_for_finetuning():
    tr = _tiny(4, 0)
    with pytest.raises(ValueError):
        fit("full", 1e-4, 0, tr, tr, (0, 0, 0), (1, 1, 1), max_epochs=1)
    with pytest.raises(ValueError):
        fit("scratch", 1e-3, 0, tr, tr, (0, 0, 0), (1, 1, 1), head_init={}, max_epochs=1)
