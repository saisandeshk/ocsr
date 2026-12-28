from _load import load_solution

mod = load_solution(__file__)
convolutions, depth, weights = mod.convolutions, mod.depth, mod.weights


def test_the_names_of_the_networks():
    assert depth((2, 2, 2, 2), False) == 18 and depth((3, 4, 6, 3), False) == 34
    assert depth((3, 4, 6, 3), True) == 50 and depth((3, 4, 23, 3), True) == 101
    assert depth((3, 8, 36, 3), True) == 152


def test_the_plan_of_a_small_network_with_basic_blocks():
    want = [
        (7, 3, 64),
        (3, 64, 64),
        (3, 64, 64),
        (3, 64, 128),
        (3, 128, 128),
        (1, 64, 128),
    ]
    want += [(3, 128, 128), (3, 128, 128)]
    assert [tuple(c) for c in convolutions((1, 2, 0, 0), False)] == want


def test_the_plan_of_a_small_network_with_bottlenecks():
    want = [(7, 3, 64), (1, 64, 64), (3, 64, 64), (1, 64, 256), (1, 64, 256)]
    want += [(1, 256, 64), (3, 64, 64), (1, 64, 256)]
    want += [(1, 256, 128), (3, 128, 128), (1, 128, 512), (1, 256, 512)]
    assert [tuple(c) for c in convolutions((2, 1, 0, 0), True)] == want


def test_every_block_continues_where_the_last_one_ended():
    for bottleneck in (False, True):
        c, shortcuts = 64, 0
        inside = 3 if bottleneck else 2
        plan = [tuple(p) for p in convolutions((3, 4, 6, 3), bottleneck)][1:]
        while plan:
            block, plan = plan[:inside], plan[inside:]
            out = block[-1][2]
            assert block[0][1] == c and all(
                a[2] == b[1] for a, b in zip(block, block[1:])
            )
            if c != out:
                assert plan[0] == (1, c, out)
                plan, shortcuts = plan[1:], shortcuts + 1
            c = out
        assert shortcuts == (4 if bottleneck else 3) and c == (
            2048 if bottleneck else 512
        )


def test_the_published_numbers_of_weights():
    assert weights((2, 2, 2, 2), False) == 11_689_512
    assert weights((3, 4, 6, 3), False) == 21_797_672
    assert weights((3, 4, 6, 3), True) == 25_557_032
    assert weights((3, 4, 23, 3), True) == 44_549_160


def test_the_last_layer_depends_on_the_number_of_classes():
    assert (
        weights((2, 2, 2, 2), False) - weights((2, 2, 2, 2), False, classes=10)
        == 990 * 513
    )
    assert (
        weights((3, 4, 6, 3), True) - weights((3, 4, 6, 3), True, classes=10)
        == 990 * 2049
    )
