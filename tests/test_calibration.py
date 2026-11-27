"""Calibración en MNIST: el código es copia literal del notebook de la Tarea 6 y el split es el mismo."""
import ast
import json

import pytest
import torch
import yaml
from torch.utils.data import DataLoader, TensorDataset

from eurosat_tl import calibration as C
from eurosat_tl.repro import REPO_ROOT

NOTEBOOK = REPO_ROOT / "reference" / "Tarea6_Solucion.ipynb"
CONFIG = REPO_ROOT / "configs" / "calibration_mnist.yaml"


def _notebook_defs():
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    defs = {}
    for cell in code[:3]:  # celdas de código 0..2 = celdas [2], [3] y [4] del notebook
        for node in ast.parse("".join(cell["source"])).body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                defs[node.name] = node
    return defs


def _module_defs():
    tree = ast.parse((REPO_ROOT / "src" / "eurosat_tl" / "calibration.py").read_text(encoding="utf-8"))
    return {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


# ---------- copia literal del notebook ----------

@pytest.mark.parametrize("name", ["set_seed", "sync", "count_params", "SimpleCNN", "train_one_epoch", "evaluate"])
def test_copied_verbatim_from_notebook(name):
    """Mismo árbol sintáctico que el notebook (los comentarios no cuentan; los docstrings sí)."""
    assert ast.dump(_module_defs()[name]) == ast.dump(_notebook_defs()[name])


def test_run_experiment_differs_only_in_explicit_device():
    nb, mine = _notebook_defs()["run_experiment"], _module_defs()["run_experiment"]
    assert [a.arg for a in nb.args.args] == [a.arg for a in mine.args.args]
    nb_defaults = [ast.dump(d) for d in nb.args.defaults]
    my_defaults = [ast.dump(d) for d in mine.args.defaults]
    i_dev = [a.arg for a in nb.args.args][-len(nb.args.defaults):].index("device")
    assert nb_defaults[i_dev] == ast.dump(ast.Name("DEVICE", ast.Load()))
    assert my_defaults[i_dev] == ast.dump(ast.Constant(None))
    assert nb_defaults[:i_dev] + nb_defaults[i_dev + 1:] == my_defaults[:i_dev] + my_defaults[i_dev + 1:]
    # Cuerpo: docstring + (guardia de device) + resto idéntico.
    assert isinstance(mine.body[1], ast.If)
    assert ast.dump(ast.Module([mine.body[0], *mine.body[2:]], [])) == ast.dump(ast.Module(nb.body, []))


def test_run_experiment_requires_device():
    with pytest.raises(ValueError):
        C.run_experiment(C.SimpleCNN, {}, [], [], epochs=1)


# ---------- receta ----------

def test_config_matches_module():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert C.config_mismatches(cfg) == []
    assert cfg["check"] == {"dropout_p": 0.5, "weight_decay": 0.001, "expected_val_acc": 96.77, "tolerance_pp": 0.5}
    for ref in cfg["references"].values():
        assert len(ref["val_acc_final"]) == 9
    assert cfg["references"]["mps"]["val_acc_final"][8] == 96.767
    assert cfg["references"]["cuda"]["val_acc_final"][8] == 96.617


def test_recipe_values():
    assert (C.SEED, C.LR, C.MOMENTUM, C.OPTIMIZER_NAME) == (1234, 1e-2, 0.9, "SGD_mom")
    assert (C.BATCH_SMALL, C.EPOCHS_SMALL, C.N_SMALL, C.VAL_BATCH) == (64, 40, 2000, 256)
    assert C.grid_cells() == [(p, wd) for p in (0.0, 0.2, 0.5) for wd in (0.0, 1e-4, 1e-3)]


@pytest.mark.parametrize("p", C.DROPOUTS)
def test_param_count(p):
    assert C.count_params(C.SimpleCNN(dropout_p=p)) == 421_642


def test_run_experiment_reproducible_and_independent_of_prior_rng():
    """set_seed dentro de run_experiment: misma semilla = misma historia, aunque antes se consuma el RNG."""
    g = torch.Generator().manual_seed(0)
    ds = TensorDataset(torch.randn(96, 1, 28, 28, generator=g), torch.randint(0, 10, (96,), generator=g))
    cpu = torch.device("cpu")

    def run(seed):
        train = DataLoader(ds, batch_size=32, shuffle=True, num_workers=0)
        val = DataLoader(ds, batch_size=64, shuffle=False, num_workers=0)
        _, h = C.run_experiment(C.SimpleCNN, {"dropout_p": 0.5}, train, val, epochs=2, device=cpu,
                                seed=seed, log_every=100)
        return h["train_loss"] + h["val_loss"]

    a = run(1234)
    torch.rand(1000)  # consumir el RNG global entre corridas
    b = run(1234)
    c = run(1235)
    assert a == b and a != c


# ---------- split real (requiere data/mnist/) ----------

@pytest.fixture(scope="module")
def mnist():
    if not (C.MNIST_ROOT / "MNIST" / "raw" / "train-images-idx3-ubyte").exists():
        pytest.skip("No existe data/mnist/ (corre scripts/calibrate_mnist.py, que lo descarga)")
    return C.build_small_data(download=False)


def test_split_sizes_and_disjoint(mnist):
    assert (len(mnist["train_full"]), len(mnist["train_split"]), len(mnist["val_split"])) == (60000, 54000, 6000)
    small, val = set(mnist["small_idx"]), set(mnist["val_split"].indices)
    assert len(small) == 2000 and not (small & val)
    assert mnist["small_idx"] == list(mnist["train_split"].indices[:2000])


def test_small_data_class_counts_match_notebook(mnist):
    """La salida de la celda [6] en las dos ejecuciones del notebook."""
    assert C.small_data_class_counts(mnist) == [205, 222, 214, 195, 201, 179, 206, 191, 187, 200]


def test_loaders(mnist):
    small, val = mnist["small_loader"], mnist["val_loader"]
    assert (small.batch_size, val.batch_size) == (64, 256)
    assert (small.num_workers, val.num_workers) == (0, 0)
    assert isinstance(small.sampler, torch.utils.data.RandomSampler)
    assert isinstance(val.sampler, torch.utils.data.SequentialSampler)
    x, _ = mnist["train_full"][0]
    assert x.shape == (1, 28, 28) and x.dtype == torch.float32
