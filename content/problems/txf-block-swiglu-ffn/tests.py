import numpy as np

from _load import load_solution

_module = load_solution(__file__)
swiglu_ffn, swiglu_width = _module.swiglu_ffn, _module.swiglu_width


def _case(*batch, d=3, h=5, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=shape) for shape in ((*batch, d), (h, d), (h, d), (d, h))]


def test_one_word_by_hand():
    # The gates are SiLU of log 3 and of -log 3: 3/4 and 1/4 of the input.
    # The values are 4 and 8.
    x = np.array([[1.0]])
    gate, up = np.array([[np.log(3)], [-np.log(3)]]), np.array([[4.0], [8.0]])
    got = swiglu_ffn(x, gate, up, np.array([[1.0, 1.0]]))
    assert np.allclose(got, [[np.log(3) * (0.75 * 4 - 0.25 * 8)]])


def test_the_length_of_the_vectors_stays():
    assert swiglu_ffn(*_case(2, 4)).shape == (2, 4, 3)


def test_only_the_gate_goes_through_the_silu():
    # SiLU(a) - SiLU(-a) is a. So turning the sign of the gate's matrix leaves
    # a plain product.
    x, gate, up, down = _case(4, seed=1)
    difference = swiglu_ffn(x, gate, up, down) - swiglu_ffn(x, -gate, up, down)
    assert np.allclose(difference, ((x @ gate.T) * (x @ up.T)) @ down.T)


def test_the_values_pass_in_proportion():
    x, gate, up, down = _case(4, seed=2)
    assert np.allclose(
        swiglu_ffn(x, gate, 3 * up, down), 3 * swiglu_ffn(x, gate, up, down)
    )
    assert not np.allclose(
        swiglu_ffn(x, 3 * gate, up, down), 3 * swiglu_ffn(x, gate, up, down)
    )


def test_every_word_is_computed_alone():
    x, *weights = _case(2, 4, seed=3)
    want = swiglu_ffn(x, *weights)
    assert np.allclose(swiglu_ffn(x[1, 2], *weights), want[1, 2])


def test_the_widths_of_two_real_models():
    # "intermediate_size" of Llama 7B and 13B.
    assert swiglu_width(4096) == 11008
    assert swiglu_width(5120) == 13824


def test_a_multiple_stays_and_anything_above_goes_up():
    assert swiglu_width(384) == 1024  # 8 * 384 / 3 is 1024 = 4 * 256
    assert swiglu_width(387) == 1280  # 8 * 387 / 3 is 1032
    assert swiglu_width(3, multiple_of=8) == 8


def test_the_width_is_cut_before_it_is_rounded():
    # 8 * 4 / 3 is 10.67, which is cut to 10.
    assert swiglu_width(4, multiple_of=1) == 10
    assert swiglu_width(4, multiple_of=5) == 10
    assert isinstance(swiglu_width(4, multiple_of=5), int)


def test_the_number_of_weights_is_that_of_a_plain_layer():
    for d in (512, 4096, 8192):
        plain, gated = 2 * d * 4 * d, 3 * d * swiglu_width(d, multiple_of=32)
        assert 0.999 < gated / plain < 1.03


def test_the_arrays_stay_as_they_were():
    arrays = _case(4, seed=4)
    before = [a.copy() for a in arrays]
    swiglu_ffn(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
