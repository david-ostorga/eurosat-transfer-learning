"""Resultados: nombres, escritura atómica con LF, validación para el análisis, YAML y extensión de LR."""
import subprocess

import yaml

from eurosat_tl import experiment as E
from eurosat_tl import results as R

SHA = "a" * 64


def _good_run():
    return {"schema_version": R.SCHEMA_VERSION, "smoke": False, "status": "completed",
            "environment": {"device": "cuda", "git_dirty": False}, "data": {"splits_sha256": SHA}}


def test_final_run_problems():
    dirty = "cambios sin commit fuera de results/ (o estado de git desconocido)"
    assert R.final_run_problems(_good_run(), SHA) == []
    for change, expected in [({"smoke": True}, ["es smoke"]), ({"status": "failed_nan"}, ["status failed_nan"]),
                             ({"environment": {"device": "mps", "git_dirty": False}}, ["dispositivo mps"]),
                             # corrida sin git_code_dirty (anterior al cambio): se usa git_dirty
                             ({"environment": {"device": "cuda", "git_dirty": True}}, [dirty]),
                             # solo results/ cambió: git_dirty True pero git_code_dirty False -> válida
                             ({"environment": {"device": "cuda", "git_dirty": True, "git_code_dirty": False}}, []),
                             ({"environment": {"device": "cuda", "git_dirty": True, "git_code_dirty": True}}, [dirty]),
                             ({"environment": {"device": "cuda", "git_dirty": False, "git_code_dirty": None}}, [dirty]),
                             ({"data": {"splits_sha256": "b" * 64}}, ["otro splits.json"])]:
        run = {**_good_run(), **change}
        assert R.final_run_problems(run, SHA) == expected


def _git(repo, *args):
    # identidad genérica solo para este repositorio temporal
    subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *args],
                   cwd=repo, check=True, capture_output=True)


def test_git_code_dirty_ignores_only_results(tmp_path):
    repo = tmp_path / "repo"
    for rel in ("src/m.py", "scripts/s.py", "configs/c.yaml", "tests/t.py", "results/eurosat/a/old.json"):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text("x\n", encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    assert R.git_code_dirty(repo) is False

    # Un archivo nuevo en results/ (y modificar uno existente ahí) NO bloquea.
    (repo / "results/eurosat/a/new_run.json").write_text("{}\n", encoding="utf-8")
    (repo / "results/eurosat/a/old.json").write_text("y\n", encoding="utf-8")
    assert R.git_code_dirty(repo) is False

    # Cualquier cambio fuera de results/ SÍ bloquea.
    for rel, kind in [("src/m.py", "modificado"), ("src/nuevo.py", "nuevo"), ("scripts/s.py", "modificado"),
                      ("configs/c.yaml", "modificado"), ("tests/t.py", "modificado"),
                      ("results_falso.txt", "nuevo fuera de results/")]:
        (repo / rel).write_text("cambio\n", encoding="utf-8")
        assert R.git_code_dirty(repo) is True, f"{rel} ({kind}) debería bloquear"
        _git(repo, "checkout", "-q", "--", ".") if kind == "modificado" else (repo / rel).unlink()
        assert R.git_code_dirty(repo) is False
    (repo / "src/m.py").unlink()  # borrado también bloquea
    assert R.git_code_dirty(repo) is True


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
