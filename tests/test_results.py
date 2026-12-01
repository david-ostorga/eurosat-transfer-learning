"""Resultados: nombres, escritura atómica con LF, validación para el análisis, YAML y extensión de LR."""
import yaml

from eurosat_tl import experiment as E
from eurosat_tl import results as R

SHA = "a" * 64


def _good_run():
    return {"schema_version": R.SCHEMA_VERSION, "smoke": False, "status": "completed",
            "environment": {"device": "cuda", "git_dirty": False}, "data": {"splits_sha256": SHA}}


def test_final_run_problems():
    assert R.final_run_problems(_good_run(), SHA) == []
    for change, expected in [({"smoke": True}, "es smoke"), ({"status": "failed_nan"}, "status failed_nan"),
                             ({"environment": {"device": "mps", "git_dirty": False}}, "dispositivo mps"),
                             ({"environment": {"device": "cuda", "git_dirty": True}}, "árbol de git sucio o desconocido"),
                             ({"data": {"splits_sha256": "b" * 64}}, "otro splits.json")]:
        run = {**_good_run(), **change}
        assert R.final_run_problems(run, SHA) == [expected]


def test_names_and_paths():
    assert R.run_id("full", 1e-4, 2, "hue") == "full__lr0.0001__s2__hue"
    assert R.run_path("full", 1e-4, 2, "hue", False).parent == R.RESULTS_ROOT / "b"
    assert R.run_path("frozen", 3e-3, 0, "none", True).parent == R.SMOKE_ROOT / "a"
    assert "checkpoints" in R.checkpoint_path("frozen", 3e-3, 0, "none", False).parts


def test_write_json_atomic_lf(tmp_path):
    p = tmp_path / "x" / "run.json"
    R.write_json(p, {"á": 1})
    raw = p.read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n") and R.read_json(p) == {"á": 1}
    assert not list(p.parent.glob("*.tmp"))


def test_yaml_matches_code():
    cfg = yaml.safe_load(E.CONFIG_PATH.read_text(encoding="utf-8"))
    assert E.config_mismatches(cfg) == []
    cfg["arms"]["full"]["lr_grid"] = [1e-5, 1e-4, 3e-4]
    cfg["augmentations"]["hue"]["hue"] = 0.4
    assert len(E.config_mismatches(cfg)) == 2


def test_extend_grid_one_log_step():
    assert E.extend_grid((3e-5, 1e-4, 3e-4), "low") == 1e-5
    assert E.extend_grid((3e-5, 1e-4, 3e-4), "high") == 1e-3
    assert E.extend_grid((3e-4, 1e-3, 3e-3), "low") == 1e-4
    assert E.extend_grid((3e-4, 1e-3, 3e-3), "high") == 1e-2
    assert E.extend_grid((1e-3, 3e-3, 1e-2), "low") == 3e-4
    assert E.extend_grid((1e-3, 3e-3, 1e-2), "high") == 3e-2
