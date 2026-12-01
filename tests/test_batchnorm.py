"""Modo de BatchNorm por brazo, probado con el loop real de train_one_epoch (no solo con el setter)."""
import pytest
import torch
from torch import nn

from eurosat_tl import models as M
from eurosat_tl.preprocess import IMAGENET_MEAN, IMAGENET_STD
from eurosat_tl.train import train_one_epoch

FROZEN_PARTIAL = ("conv1", "bn1", "layer1", "layer2", "layer3")


def _data(n=8, seed=0):
    g = torch.Generator().manual_seed(seed)
    return (torch.randint(0, 256, (n, 3, 64, 64), generator=g, dtype=torch.uint8),
            torch.randint(0, 10, (n,), generator=g))


def _snapshot(model):
    return {k: v.detach().clone() for k, v in model.state_dict().items()}


def _one_epoch(arm):
    torch.manual_seed(0)
    model = M.build_model(arm, load_pretrained=False)
    before = _snapshot(model)
    opt = torch.optim.AdamW(M.param_groups(model, arm, 1e-3), weight_decay=1e-4)
    x, y = _data()
    out = train_one_epoch(model, arm, x, y, IMAGENET_MEAN, IMAGENET_STD, opt, nn.CrossEntropyLoss(),
                          epoch=1, batch_size=4)
    return model, before, _snapshot(model), out


def _changed(before, after, prefix):
    keys = [k for k in before if k.split(".")[0] in prefix]
    return {k: not torch.equal(before[k], after[k]) for k in keys}


def test_frozen_backbone_bit_identical_after_training():
    model, before, after, out = _one_epoch("frozen")
    backbone = [k for k in before if not k.startswith("fc.")]
    assert all(torch.equal(before[k], after[k]) for k in backbone), "el backbone congelado cambió"
    assert any(k.endswith("running_mean") for k in backbone)  # sí incluye estadísticas de BatchNorm
    assert all(_changed(before, after, ("fc",)).values())
    assert out["batchnorm"] == {"n_batchnorm": 20, "n_train_mode": 0}


def test_partial_only_layer4_and_fc_change():
    model, before, after, out = _one_epoch("partial")
    assert not any(_changed(before, after, FROZEN_PARTIAL).values()), "cambió algo fuera de layer4/fc"
    l4 = _changed(before, after, ("layer4",))
    assert all(v for k, v in l4.items() if k.endswith(("running_mean", "running_var", "num_batches_tracked")))
    assert any(v for k, v in l4.items() if k.endswith("conv1.weight"))
    assert all(_changed(before, after, ("fc",)).values())
    assert out["batchnorm"] == {"n_batchnorm": 20, "n_train_mode": 5}  # layer4 tiene 5 BatchNorm


@pytest.mark.parametrize("arm", ["full", "resnet_random"])
def test_full_and_random_all_batchnorm_train(arm):
    model, before, after, out = _one_epoch(arm)
    stats = [k for k in before if k.endswith(("running_mean", "num_batches_tracked"))]
    assert all(not torch.equal(before[k], after[k]) for k in stats)
    assert out["batchnorm"] == {"n_batchnorm": 20, "n_train_mode": 20}


def test_scratch_trains_everything():
    model, before, after, out = _one_epoch("scratch")
    assert all(not torch.equal(before[k], after[k]) for k in before)
    assert out["batchnorm"] == {"n_batchnorm": 0, "n_train_mode": 0}


def test_check_detects_plain_model_train_on_frozen():
    """Si alguien usa model.train() en el brazo congelado, la verificación falla."""
    torch.manual_seed(0)
    model = M.build_model("frozen", load_pretrained=False)
    model.train()
    with pytest.raises(AssertionError):
        M.check_batchnorm_modes(model, "frozen")
    M.set_train_mode(model, "frozen")
    assert M.check_batchnorm_modes(model, "frozen")["n_train_mode"] == 0


def test_set_train_mode_partial_modules():
    torch.manual_seed(0)
    model = M.build_model("partial", load_pretrained=False)
    M.set_train_mode(model, "partial")
    assert model.layer4.training and model.fc.training
    assert not any(getattr(model, n).training for n in FROZEN_PARTIAL)
