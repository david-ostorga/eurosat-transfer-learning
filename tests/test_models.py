"""Modelos por brazo: parámetros, qué se entrena, grupos de LR y capa lineal inicial."""
import re
from pathlib import Path

import pytest
import torch
from torch import nn

from eurosat_tl import models as M
from eurosat_tl.repro import REPO_ROOT

RESNET_ARMS = ["resnet_random", "frozen", "partial", "full"]


def _build(arm):
    torch.manual_seed(0)
    return M.build_model(arm, load_pretrained=False)


def test_param_counts():
    assert M.count_params(_build("scratch")) == 422_218
    for arm in RESNET_ARMS:
        assert M.count_params(_build(arm)) == 11_181_642


def test_simplecnn3_shapes_and_head_like_tarea6():
    m = _build("scratch")
    assert m.conv_layers[0].in_channels == 3
    assert isinstance(m.pool, nn.AdaptiveAvgPool2d) and m.pool.output_size == 7
    assert m.classifier[1].in_features == 3136 and m.classifier[1].out_features == 128
    assert m.classifier[3].p == 0.5
    assert m(torch.zeros(2, 3, 224, 224)).shape == (2, 10)


@pytest.mark.parametrize("arm", ["scratch", *RESNET_ARMS])
def test_last_layer_is_linear_logits(arm):
    """CrossEntropyLoss recibe logits: la última capa es Linear, sin softmax."""
    last = [m for m in _build(arm).modules() if not list(m.children())][-1]
    assert isinstance(last, nn.Linear) and last.out_features == 10


def test_trainable_parameters_per_arm():
    def trainable_children(m):
        return {n.split(".")[0] for n, p in m.named_parameters() if p.requires_grad}

    def all_children(m):
        return {n.split(".")[0] for n, _ in m.named_parameters()}

    assert trainable_children(_build("frozen")) == {"fc"}
    assert trainable_children(_build("partial")) == {"layer4", "fc"}
    for arm in ("full", "resnet_random", "scratch"):
        m = _build(arm)
        assert trainable_children(m) == all_children(m)
    m = _build("frozen")
    assert M.count_params(m, trainable_only=True) == 512 * 10 + 10
    m = _build("partial")
    expected = sum(p.numel() for p in m.layer4.parameters()) + 5130
    assert M.count_params(m, trainable_only=True) == expected


def test_param_groups_lr():
    lr = 1e-4
    for arm in ("partial", "full"):
        m = _build(arm)
        g = {x["name"]: x for x in M.param_groups(m, arm, lr)}
        assert set(g) == {"backbone", "head"}
        assert g["backbone"]["lr"] == lr and g["head"]["lr"] == pytest.approx(10 * lr)
        assert {id(p) for p in g["head"]["params"]} == {id(p) for p in m.fc.parameters()}
    g = M.param_groups(_build("frozen"), "frozen", 3e-3)
    assert [x["name"] for x in g] == ["head"] and g[0]["lr"] == 3e-3 and len(g[0]["params"]) == 2
    for arm in ("scratch", "resnet_random"):
        g = M.param_groups(_build(arm), arm, 1e-3)
        assert [x["name"] for x in g] == ["all"] and g[0]["lr"] == 1e-3


@pytest.mark.parametrize("arm", ["scratch", *RESNET_ARMS])
def test_param_groups_contain_only_trainable(arm):
    m = _build(arm)
    grouped = {id(p) for g in M.param_groups(m, arm, 1e-3) for p in g["params"]}
    assert grouped == {id(p) for p in m.parameters() if p.requires_grad}


def test_load_head_copies_frozen_head():
    src, dst = _build("frozen"), _build("full")
    torch.nn.init.normal_(src.fc.weight)
    M.load_head(dst, M.head_state(src))
    assert torch.equal(dst.fc.weight, src.fc.weight) and torch.equal(dst.fc.bias, src.fc.bias)
    with pytest.raises(RuntimeError):
        M.load_head(dst, {"weight": src.fc.weight.detach()})  # strict: falta bias


def test_arm_specs_match_spec():
    assert M.ARMS["scratch"].lr_grid == (3e-4, 1e-3, 3e-3)
    assert M.ARMS["resnet_random"].lr_grid == (3e-4, 1e-3, 3e-3)
    assert M.ARMS["frozen"].lr_grid == (1e-3, 3e-3, 1e-2)
    assert M.ARMS["partial"].lr_grid == M.ARMS["full"].lr_grid == (3e-5, 1e-4, 3e-4)
    assert [a for a, s in M.ARMS.items() if s.head_init_from] == ["partial", "full"]
    assert {a: s.norm for a, s in M.ARMS.items()} == {
        "scratch": "train_stats", "resnet_random": "imagenet", "frozen": "imagenet",
        "partial": "imagenet", "full": "imagenet"}
    assert [a for a, s in M.ARMS.items() if s.pretrained] == ["frozen", "partial", "full"]
    assert M.PRETRAINED_WEIGHTS.name == "IMAGENET1K_V1"


def test_no_mixed_precision_in_src():
    """fp32 en todo: nada de autocast, GradScaler, half o bfloat16 en el código del proyecto."""
    pattern = re.compile(r"autocast|GradScaler|\.half\(|bfloat16|float16")
    offenders = [str(p.relative_to(REPO_ROOT)) for folder in ("src", "scripts")
                 for p in (REPO_ROOT / folder).rglob("*.py") if pattern.search(p.read_text(encoding="utf-8"))]
    assert offenders == []


def test_pretrained_weights_loaded_when_cached():
    path = Path(torch.hub.get_dir()) / "checkpoints" / Path(M.PRETRAINED_WEIGHTS.url).name
    if not path.exists():
        pytest.skip("Pesos de ImageNet no descargados todavía")
    torch.manual_seed(0)
    m = M.build_model("frozen")
    ref = torch.load(path, map_location="cpu")
    assert torch.equal(m.conv1.weight, ref["conv1.weight"])
    assert torch.equal(m.layer4[1].bn2.running_var, ref["layer4.1.bn2.running_var"])
