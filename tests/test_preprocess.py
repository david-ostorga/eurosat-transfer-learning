"""Preprocesamiento y aumentos: 224x224, orden aumento -> resize, y aumentos POR MUESTRA."""
import numpy as np
import pytest
import torch
from torchvision.transforms import v2

from eurosat_tl import augment as A
from eurosat_tl.augment import AUG_CONDITIONS, PerSampleAugment, RandomSwapRB, build_transform
from eurosat_tl.preprocess import (IMAGENET_MEAN, IMAGENET_STD, assign_tercile, eval_input, luminance,
                                   normalize, resize_to_model, to_float01, train_input)
from eurosat_tl.repro import set_seed

B = 64


def _img(seed=0):
    """Imagen 64x64 sin simetrías (aleatoria), en [0,1]."""
    g = torch.Generator().manual_seed(seed)
    return torch.randint(0, 256, (1, 3, 64, 64), generator=g, dtype=torch.uint8)


def _same_batch(seed=0):
    return to_float01(_img(seed)).repeat(B, 1, 1, 1)


def _n_distinct(x):
    return len({hash(t.numpy().tobytes()) for t in x})


# ---------- forma, tipo y normalización ----------

@pytest.mark.parametrize("cond", AUG_CONDITIONS)
@pytest.mark.parametrize("stats", [(IMAGENET_MEAN, IMAGENET_STD), ((0.3, 0.4, 0.5), (0.1, 0.2, 0.3))])
def test_train_input_is_224(cond, stats):
    set_seed(0)
    xb = _img().repeat(4, 1, 1, 1)
    aug = None if cond == "none" else PerSampleAugment(cond)
    out = train_input(xb, *stats, augmentation=aug)
    assert out.shape == (4, 3, 224, 224) and out.dtype == torch.float32


def test_eval_input_is_224_and_rejects_float():
    out = eval_input(_img(), IMAGENET_MEAN, IMAGENET_STD)
    assert out.shape == (1, 3, 224, 224)
    with pytest.raises(TypeError):
        eval_input(_img().float(), IMAGENET_MEAN, IMAGENET_STD)


def test_normalize_matches_manual():
    x = torch.rand(2, 3, 5, 5)
    out = normalize(x, IMAGENET_MEAN, IMAGENET_STD)
    for c in range(3):
        assert torch.allclose(out[:, c], (x[:, c] - IMAGENET_MEAN[c]) / IMAGENET_STD[c])


# ---------- orden: aumento en 64x64, después resize ----------

def test_augment_before_resize():
    """El tono se aplica sobre la imagen de 64x64 y luego se redimensiona (no al revés)."""
    x = to_float01(_img())
    set_seed(5)
    out = PerSampleAugment("hue")(x)
    set_seed(5)
    expected = resize_to_model(v2.ColorJitter(hue=0.5)(x[0]).unsqueeze(0))
    set_seed(5)
    wrong_order = v2.ColorJitter(hue=0.5)(resize_to_model(x)[0]).unsqueeze(0)
    assert torch.allclose(out, expected, atol=1e-6)
    assert not torch.allclose(out, wrong_order, atol=1e-4)


# ---------- aumentos POR MUESTRA (corrección A) ----------

def test_batched_v2_shares_params_negative_control():
    """Control: v2 aplicado al lote completo usa los mismos parámetros para todas las muestras.
    Por eso PerSampleAugment aplica la transformación imagen por imagen."""
    set_seed(0)
    out = v2.ColorJitter(hue=0.5)(_same_batch())
    assert _n_distinct(out) == 1


def test_flip_rot_per_sample():
    set_seed(0)
    x = _same_batch()
    out = PerSampleAugment("flip_rot")(x)
    base = x[0]
    d4 = []
    for flip in (False, True):
        b = torch.flip(base, dims=(-1,)) if flip else base
        for k in range(4):
            d4.append(resize_to_model(torch.rot90(b, k, dims=(-2, -1)).unsqueeze(0))[0])
    hits = []
    for o in out:
        matches = [j for j, t in enumerate(d4) if torch.allclose(o, t, atol=1e-6)]
        assert matches, "La salida no es ninguna de las 8 simetrías del cuadrado"
        hits.append(matches[0])
    # Muestras idénticas reciben flips/rotaciones distintos dentro del mismo lote.
    assert len(set(hits)) >= 6, f"Solo {len(set(hits))} de 8 simetrías en un lote de {B}"


def test_channel_swap_per_sample():
    set_seed(0)
    x = _same_batch()
    out = PerSampleAugment("channel_swap")(x)
    plain = resize_to_model(x[:1])[0]
    swapped = resize_to_model(x[:1, [2, 1, 0]])[0]
    is_swapped = []
    for o in out:
        if torch.allclose(o, plain):
            is_swapped.append(False)
        elif torch.allclose(o, swapped):
            is_swapped.append(True)
        else:
            raise AssertionError("Salida que no es ni la original ni R/B intercambiados")
    assert 0 < sum(is_swapped) < B  # ambos casos aparecen en el mismo lote


def test_hue_per_sample():
    set_seed(0)
    out = PerSampleAugment("hue")(_same_batch())
    assert _n_distinct(out) == B


def test_crop_per_sample():
    set_seed(0)
    out = PerSampleAugment("crop")(_same_batch())
    assert out.shape == (B, 3, 224, 224)
    assert _n_distinct(out) == B


def test_seed_controls_augmentation():
    x = _same_batch()
    set_seed(3); a = PerSampleAugment("crop")(x)
    set_seed(3); b = PerSampleAugment("crop")(x)
    set_seed(4); c = PerSampleAugment("crop")(x)
    assert torch.equal(a, b) and not torch.equal(a, c)


# ---------- parámetros de la especificación ----------

def test_spec_parameters():
    crop = build_transform("crop")
    assert tuple(crop.size) == (224, 224)
    assert tuple(crop.scale) == (0.05, 0.15)
    assert np.allclose(crop.ratio, (3 / 4, 4 / 3))
    hue = build_transform("hue")
    assert tuple(hue.hue) == (-0.5, 0.5) and hue.brightness is None and hue.saturation is None
    assert build_transform("flip_rot").p == 0.5
    assert A.CHANNEL_SWAP_P == 0.5
    with pytest.raises(ValueError):
        PerSampleAugment("none")


@pytest.mark.parametrize("cond", [c for c in AUG_CONDITIONS if c != "none"])
def test_params_path_equals_training_path(cond):
    """La figura usa apply_with_params; el entrenamiento usa __call__. Deben ser idénticos."""
    x = _same_batch()[:8]
    set_seed(11); a = PerSampleAugment(cond)(x)
    set_seed(11); b, params = PerSampleAugment(cond).apply_with_params(x)
    assert torch.equal(a, b) and len(params) == 8


def test_flip_rot_matches_v2_rng_consumption():
    """RandomFlipRot90 consume el RNG igual que v2 HFlip + VFlip + randint(4)."""
    x = to_float01(_img())[0]
    for s in range(20):
        set_seed(s)
        out, p = build_transform("flip_rot").sample_and_apply(x)
        set_seed(s)
        h = torch.rand(1).item() < 0.5
        v = torch.rand(1).item() < 0.5
        k = int(torch.randint(0, 4, (1,)).item())
        assert (p["hflip"], p["vflip"], p["rot90_k"]) == (h, v, k)
        set_seed(s)
        manual = torch.rot90(v2.RandomVerticalFlip(0.5)(v2.RandomHorizontalFlip(0.5)(x)),
                             int(torch.randint(0, 4, (1,)).item()), dims=(-2, -1))
        assert torch.equal(out, manual)


def test_d4_elements_distinct_and_named():
    probe = torch.arange(9).view(3, 3)
    outs = [fn(probe) for _, fn in A.D4_ELEMENTS]
    assert len({tuple(o.flatten().tolist()) for o in outs}) == 8
    # 16 combinaciones de sorteos cubren las 8 simetrías, 2 veces cada una (distribución uniforme).
    names = [A.d4_name(h, v, k) for h in (False, True) for v in (False, True) for k in range(4)]
    assert sorted(names.count(n) for n, _ in A.D4_ELEMENTS) == [2] * 8
    assert A.d4_name(False, False, 1) == "rot. 90° antihorario"
    assert A.d4_name(True, False, 0) == "flip H (espejo izq.-der.)"


def test_flip_rot_params_describe_output():
    x = _same_batch()
    set_seed(0)
    out, params = PerSampleAugment("flip_rot").apply_with_params(x)
    d4 = dict(A.D4_ELEMENTS)
    for o, p in zip(out, params):
        expected = resize_to_model(d4[A.d4_name(p["hflip"], p["vflip"], p["rot90_k"])](x[0]).unsqueeze(0))[0]
        assert torch.allclose(o, expected, atol=1e-6)


def test_swap_rb_exact():
    x = torch.rand(3, 8, 8)
    assert torch.equal(RandomSwapRB(p=1.0)(x), x[[2, 1, 0]])
    assert torch.equal(RandomSwapRB(p=0.0)(x), x)


def test_crop_area_within_spec_bounds():
    """Las cajas muestreadas por RandomResizedCrop caen en 5-15% del área y razón 3/4-4/3."""
    set_seed(0)
    crop = build_transform("crop")
    img = torch.zeros(3, 64, 64)
    for _ in range(500):
        params = crop.make_params([img])
        area = params["height"] * params["width"] / (64 * 64)
        ratio = params["width"] / params["height"]
        # tolerancia por el redondeo a píxeles enteros
        assert 0.04 <= area <= 0.16, area
        assert 0.6 <= ratio <= 1.5, ratio


# ---------- brillo ----------

def test_luminance_definition():
    gray = np.full((1, 3, 64, 64), 100, dtype=np.uint8)
    red = np.zeros((1, 3, 64, 64), dtype=np.uint8); red[:, 0] = 255
    assert np.allclose(luminance(gray), 100.0)
    assert np.allclose(luminance(red), 0.299 * 255)


def test_assign_tercile_boundaries():
    th = {0: (10.0, 20.0)}
    lum = np.array([5.0, 10.0, 15.0, 20.0, 25.0])
    assert assign_tercile(lum, np.zeros(5, dtype=int), th).tolist() == [0, 0, 1, 1, 2]
