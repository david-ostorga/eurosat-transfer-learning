"""El test se evalúa una sola vez, solo con la LR elegida, nunca en smoke; y la regla de alto detiene."""
from types import SimpleNamespace

import pytest
import torch

from eurosat_tl import experiment as E
from eurosat_tl import results as R

SHA = "c" * 64


@pytest.fixture
def tmp_results(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "RESULTS_ROOT", tmp_path / "results")
    monkeypatch.setattr(R, "SMOKE_ROOT", tmp_path / "smoke")
    return tmp_path


def _ctx():
    return SimpleNamespace(splits_sha256=SHA, device=torch.device("cuda"))


def _run(arm="frozen", lr=3e-3, seed=1, smoke=False, **extra):
    run = {"schema_version": R.SCHEMA_VERSION, "run_id": R.run_id(arm, lr, seed, "none"), "smoke": smoke,
           "status": "completed", "test": None, "config": {"arm": arm, "lr": lr},
           "environment": {"device": "cuda", "git_dirty": False}, "data": {"splits_sha256": SHA},
           "stop_rule": {"triggered": [], "acknowledged": False}}
    run.update(extra)
    path = R.run_path(arm, lr, seed, "none", smoke)
    R.write_json(path, run)
    return path


def _select(arm="frozen", lr=3e-3, status="final"):
    R.write_json(R.selection_path(arm), {"status": status, "chosen_lr": lr})


def test_refuses_smoke(tmp_results):
    _select()
    with pytest.raises(SystemExit, match="smoke"):
        E.evaluate_test(_ctx(), _run(smoke=True))


def test_refuses_second_evaluation(tmp_results):
    _select()
    with pytest.raises(SystemExit, match="una sola vez"):
        E.evaluate_test(_ctx(), _run(test={"acc": 0.9}))
    path = _run(seed=2)
    path.with_name(f"{path.stem}__test_pred.npz").write_bytes(b"x")  # predicciones ya escritas
    with pytest.raises(SystemExit, match="una sola vez"):
        E.evaluate_test(_ctx(), path)


def test_refuses_non_chosen_or_pending_lr(tmp_results):
    with pytest.raises(SystemExit, match="LR elegida"):
        E.evaluate_test(_ctx(), _run())                      # sin selección
    _select(status="pending_extension")
    with pytest.raises(SystemExit, match="LR elegida"):
        E.evaluate_test(_ctx(), _run(seed=2))                # selección no final
    _select(lr=1e-2)
    with pytest.raises(SystemExit, match="LR elegida"):
        E.evaluate_test(_ctx(), _run(seed=0, lr=3e-3))       # otra LR de la búsqueda


def test_refuses_invalid_final_run(tmp_results):
    _select()
    with pytest.raises(SystemExit, match="no es una corrida final"):
        E.evaluate_test(_ctx(), _run(environment={"device": "cuda", "git_dirty": True}))


def test_stop_rule_blocks_test_until_acknowledged(tmp_results):
    _select()
    trig = [{"epoch": 4, "val_acc": 0.9, "train_acc_eval": 0.88, "gap_pp": 2.0, "is_best_epoch": True}]
    path = _run(stop_rule={"triggered": trig, "acknowledged": False})
    with pytest.raises(E.StopRuleTriggered):
        E.evaluate_test(_ctx(), path)
    E.enforce_stop_rule(path, acknowledged=(R.read_json(path)["run_id"],))
    assert R.read_json(path)["stop_rule"]["acknowledged"] is True
    E.enforce_stop_rule(path)  # ya revisada: no lanza


def test_stop_rule_epochs():
    h = {"val_acc": [0.3333, 0.60, 2400 / 3000, 0.85], "train_acc_eval": [0.3300, 0.58, 1580 / 2000, 0.90]}
    # época 1: +0.33 pp, no es la mejor -> solo registro; época 2: +2 pp -> alto;
    # época 3: exactamente +1 pp -> alto solo si es la mejor época
    got = E.stop_rule_epochs(h, best_epoch=3)
    assert [t["epoch"] for t in got] == [2, 3]
    assert got[1]["is_best_epoch"] and not got[0]["is_best_epoch"]
    assert E.stop_rule_epochs(h, best_epoch=4) == [{"epoch": 2, "val_acc": 0.60, "train_acc_eval": 0.58,
                                                    "gap_pp": pytest.approx(2.0), "is_best_epoch": False}]
