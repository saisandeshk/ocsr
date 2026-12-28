from solution import count, inner_width, widest


def test_the_inner_width_of_well_known_models():
    assert inner_width(4096) == 11008
    assert inner_width(5120) == 13824
    assert inner_width(768) == 2048


def test_a_multiple_is_not_rounded_any_further():
    # 8 * 96 / 3 is 256 already
    assert inner_width(96) == 256
    assert inner_width(97) == 512


def test_another_step_can_be_chosen():
    assert inner_width(10, step=1) == 26
    assert inner_width(10, step=8) == 32


def test_the_count_is_the_sum_of_its_parts():
    # 100 * 6, twice (4 * 36 + 3 * 6 * 256 + 12), and 6
    assert count(6, 2, 100) == 600 + 2 * (144 + 4608 + 12) + 6


def test_the_seven_billion_model_with_its_tied_table():
    # The real one has a table of its own for the output, 32000 * 4096 weights more
    assert count(4096, 32, 32_000) == 6_738_415_616 - 32_000 * 4096


def test_the_next_step_would_be_too_wide():
    for budget, blocks, vocab in (
        (125_000_000, 12, 32_000),
        (10**9, 24, 50_000),
        (7 * 10**6, 3, 5000),
    ):
        d = widest(budget, blocks, vocab)
        assert d % 64 == 0
        assert count(d, blocks, vocab) <= budget < count(d + 64, blocks, vocab)


def test_a_budget_that_is_met_exactly_is_enough():
    exact = count(512, 8, 1000)
    assert widest(exact, 8, 1000) == 512
    assert widest(exact - 1, 8, 1000) == 448


def test_a_budget_that_is_too_small_gives_zero():
    assert widest(1000, 2, 32_000) == 0


def test_a_huge_budget_is_counted_exactly():
    d = widest(10**12, 100, 100_000, step=8)
    assert type(d) is int
    assert count(d, 100, 100_000) <= 10**12 < count(d + 8, 100, 100_000)
