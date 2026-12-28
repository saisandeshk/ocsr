import pytest
from _load import load_solution

_module = load_solution(__file__)
zero_memory_per_gpu = _module.zero_memory_per_gpu
lowest_stage = _module.lowest_stage


def test_without_zero_every_gpu_holds_16_bytes_for_each_weight():
    assert zero_memory_per_gpu(1000, 1, 0) == 16000
    assert zero_memory_per_gpu(1000, 50, 0) == 16000


def test_each_stage_spreads_one_thing_more():
    # On 2 GPUs, 12, then 14, then 16 of the 16 bytes are halved.
    assert [zero_memory_per_gpu(100, 2, stage) for stage in range(4)] == [
        1600,
        1000,
        900,
        800,
    ]


def test_on_one_gpu_all_stages_are_the_same():
    assert [zero_memory_per_gpu(77, 1, stage) for stage in range(4)] == [16 * 77] * 4


def test_the_table_of_the_paper_for_a_trillion_weights():
    # Rajbhandari and others, "ZeRO", table 1, in GB for each GPU,
    # without the digits after the point.
    table = {
        4: (7000, 5500, 4000),
        16: (4750, 2875, 1000),
        64: (4187, 2218, 250),
        1024: (4011, 2013, 15),
    }
    for N, row in table.items():
        assert (
            tuple(int(zero_memory_per_gpu(1e12, N, stage) / 1e9) for stage in (1, 2, 3))
            == row
        )


def test_the_lowest_stage_and_not_the_smallest_memory():
    # 1600, 1000, 900 and 800 bytes.
    assert [lowest_stage(100, 2, m) for m in (5000, 1599, 999, 899)] == [0, 1, 2, 3]


def test_exactly_as_much_as_there_is_room_for():
    assert [lowest_stage(100, 2, m) for m in (1600, 1000, 900, 800)] == [0, 1, 2, 3]


def test_a_model_that_fits_at_no_stage():
    assert lowest_stage(100, 2, 799) is None


def test_more_gpus_allow_a_lower_stage():
    assert [lowest_stage(10e9, N, 48e9) for N in (2, 4, 8, 16)] == [None, 3, 2, 1]


def test_the_result_is_not_rounded():
    assert zero_memory_per_gpu(10, 3, 1) == pytest.approx(80.0)
    assert zero_memory_per_gpu(10, 7, 3) == pytest.approx(160 / 7)
