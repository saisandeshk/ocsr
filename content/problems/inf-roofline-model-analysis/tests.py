import pytest

from _load import load_solution

_module = load_solution(__file__)
gemm_intensity, attainable, layer_times = (
    _module.gemm_intensity,
    _module.attainable,
    _module.layer_times,
)

PEAK, BANDWIDTH = 100e12, 2e12


def test_a_small_product_by_hand():
    # (2, 5) @ (5, 3): 2 * 30 = 60 operations. 10 + 15 + 6 = 31 numbers of 4 bytes.
    got = gemm_intensity(2, 3, 5, 4)
    assert got == pytest.approx(60 / 124) and isinstance(got, float)


def test_square_products_get_denser_with_their_size():
    # 2 n^3 operations for 3 n^2 numbers.
    for n in (8, 64, 4096):
        assert gemm_intensity(n, n, n, 2) == pytest.approx(n / 3)


def test_one_vector_uses_each_number_once():
    assert gemm_intensity(1, 4096, 4096, 2) == pytest.approx(1, abs=1e-3)


def test_half_the_bytes_double_the_intensity():
    assert gemm_intensity(30, 40, 50, 1) == pytest.approx(
        4 * gemm_intensity(30, 40, 50, 4)
    )


def test_the_roof_rises_and_is_then_flat():
    got = [attainable(i, PEAK, BANDWIDTH) for i in (0, 1, 25, 50, 51, 1000)]
    assert got == pytest.approx([0, 2e12, 50e12, 100e12, 100e12, 100e12])
    assert all(isinstance(x, float) for x in got)


def test_two_layers_with_different_limits():
    got = layer_times([("matmul", 1e12, 1e9), ("norm", 1e9, 1e9)], PEAK, BANDWIDTH)
    assert [(name, limit) for name, limit, _ in got] == [
        ("matmul", "compute"),
        ("norm", "memory"),
    ]
    assert [seconds for _, _, seconds in got] == pytest.approx([0.01, 0.0005])


def test_both_happen_at_the_same_time():
    # 0.3 s of arithmetic and 0.2 s of memory are 0.3 s, not 0.5.
    assert layer_times([("x", 30.0, 2.0)], 100.0, 10.0) == [
        ("x", "compute", pytest.approx(0.3))
    ]


def test_a_tie_counts_as_compute():
    assert layer_times([("x", 50.0, 1.0)], PEAK, BANDWIDTH)[0][1] == "compute"


def test_the_time_fits_the_roof():
    for flops, size in ((1e12, 1e9), (1e9, 1e9), (5e11, 1e10)):
        ((_, _, seconds),) = layer_times([("x", flops, size)], PEAK, BANDWIDTH)
        assert flops / seconds == pytest.approx(
            attainable(flops / size, PEAK, BANDWIDTH)
        )


def test_a_faster_chip_does_not_help_against_slow_memory():
    layers = [("norm", 1e9, 1e9)]
    assert layer_times(layers, 10 * PEAK, BANDWIDTH) == layer_times(
        layers, PEAK, BANDWIDTH
    )


def test_layers_without_data_and_no_layers():
    assert layer_times([("x", 1e9, 0)], PEAK, BANDWIDTH)[0][1] == "compute"
    assert layer_times([], PEAK, BANDWIDTH) == []
