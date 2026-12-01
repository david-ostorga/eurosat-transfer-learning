"""Evaluación: modo eval, sin gradientes, todo el conjunto y predicciones alineadas con las etiquetas."""
import inspect

import torch
from torch import nn

from eurosat_tl import models as M
from eurosat_tl.preprocess import IMAGENET_MEAN, IMAGENET_STD
from eurosat_tl.train import evaluate

ZERO_ONE = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))  # normalización identidad: la red ve [0,1]


class Oracle(nn.Module):
    """Lee la etiqueta codificada en el brillo de la imagen (valor = 20*clase/255)."""

    def forward(self, x):
        assert not torch.is_grad_enabled() and not self.training
        level = x.mean(dim=(1, 2, 3), keepdim=False)[:, None]
        centers = torch.arange(10, dtype=x.dtype)[None, :] * 20 / 255
        return -(level - centers) ** 2


def _encoded(labels):
    x = (torch.as_tensor(labels, dtype=torch.uint8) * 20).view(-1, 1, 1, 1).expand(-1, 3, 64, 64).contiguous()
    return x, torch.as_tensor(labels, dtype=torch.int64)


def test_oracle_alignment_and_full_pass():
    labels = [3, 1, 4, 1, 5, 9, 2, 6, 5, 3, 5]  # 11 imágenes con batch de 4: el último lote es parcial
    x, y = _encoded(labels)
    out = evaluate(Oracle(), x, y, *ZERO_ONE, batch_size=4)
    assert out["n"] == 11 and out["correct"] == 11 and out["acc"] == 1.0
    assert out["pred"].tolist() == labels
    shuffled = y[torch.tensor([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0])]
    assert evaluate(Oracle(), x, shuffled, *ZERO_ONE, batch_size=4)["acc"] < 0.5


def test_evaluate_is_deterministic_with_dropout_and_leaves_eval():
    torch.manual_seed(0)
    m = M.build_model("scratch")
    x = torch.randint(0, 256, (6, 3, 64, 64), dtype=torch.uint8)
    y = torch.zeros(6, dtype=torch.int64)
    a = evaluate(m, x, y, IMAGENET_MEAN, IMAGENET_STD)
    b = evaluate(m, x, y, IMAGENET_MEAN, IMAGENET_STD)
    assert a["loss"] == b["loss"] and (a["pred"] == b["pred"]).all()
    assert not m.training


def test_evaluate_does_not_touch_batchnorm_stats():
    torch.manual_seed(0)
    m = M.build_model("resnet_random")
    m.train()
    before = {k: v.clone() for k, v in m.state_dict().items()}
    x = torch.randint(0, 256, (4, 3, 64, 64), dtype=torch.uint8)
    evaluate(m, x, torch.zeros(4, dtype=torch.int64), IMAGENET_MEAN, IMAGENET_STD)
    assert all(torch.equal(before[k], v) for k, v in m.state_dict().items())


def test_evaluate_has_no_augmentation_parameter():
    assert "augmentation" not in inspect.signature(evaluate).parameters
