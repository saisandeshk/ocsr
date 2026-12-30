from _load import load_solution

_module = load_solution(__file__)
largest_model = _module.largest_model
fewest_gpus = _module.fewest_gpus

PARTS = [(16, 0), (4, 12), (2, 14), (0, 16)]


def fits(psi, memory, stage, gpus):
    whole, spread = PARTS[stage]
    return whole * psi * gpus + spread * psi <= memory * gpus


def test_one_gpu_holds_a_sixteenth_at_every_stage():
    assert [largest_model(1600, stage, 1) for stage in range(4)] == [100] * 4
    assert [largest_model(1615, stage, 1) for stage in range(4)] == [100] * 4


def test_the_largest_models_in_the_paper():
    # Rajbhandari and others, "ZeRO", table 2: 64 GPUs with 32 GB,
    # in billions of weights.
    sizes = [largest_model(32 * 10**9, stage, 64) / 1e9 for stage in range(4)]
    assert [round(s, 1) for s in sizes] == [2.0, 7.6, 14.4, 128.0]


def test_the_fewest_gpus_by_hand():
    # Stage 2: 200 of 480 bytes are taken, and 1400 are to be spread over GPUs with 280
    # left. Stage 3: 1600 / 480.
    assert fewest_gpus(100, 480, 2) == 5
    assert fewest_gpus(100, 480, 3) == 4


def test_without_spreading_one_gpu_or_none():
    assert fewest_gpus(100, 1600, 0) == 1
    assert fewest_gpus(100, 1599, 0) is None


def test_no_number_of_gpus_is_enough():
    assert fewest_gpus(100, 399, 1) is None
    assert (
        fewest_gpus(100, 400, 1) is None
    )  # filled to the last byte by what stays whole
    assert fewest_gpus(100, 401, 1) == 1200


def test_much_room_still_takes_one_gpu():
    assert [fewest_gpus(1, 10**12, stage) for stage in range(4)] == [1, 1, 1, 1]


def test_one_weight_more_does_not_fit():
    for stage in range(4):
        for gpus in (1, 2, 7, 64):
            for memory in (17, 1000, 4097):
                psi = largest_model(memory, stage, gpus)
                assert fits(psi, memory, stage, gpus) and not fits(
                    psi + 1, memory, stage, gpus
                )


def test_one_gpu_less_is_not_enough():
    for stage in range(4):
        for psi in range(1, 60):
            got = fewest_gpus(psi, 200, stage)
            tried = next((n for n in range(1, 1000) if fits(psi, 200, stage, n)), None)
            assert got == tried, (stage, psi)


def test_sizes_that_a_float_cannot_hold():
    memory = 80 * 2**30
    psi = largest_model(memory, 3, 2**20 + 1)
    assert psi == memory * (2**20 + 1) // 16
    assert (
        fewest_gpus(psi, memory, 3) == 2**20 + 1
        and fewest_gpus(psi + 1, memory, 3) == 2**20 + 2
    )
