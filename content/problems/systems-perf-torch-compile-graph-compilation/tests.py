import random

from _load import load_solution

_module = load_solution(__file__)
graphs = _module.graphs
kernels = _module.kernels

KINDS = {"e": "elementwise", "m": "matmul", "p": "python"}


def program(kinds):
    """'mep' becomes [("m0", "matmul"), ("e1", "elementwise"), ("p2", "python")]."""
    return [(f"{k}{i}", KINDS[k]) for i, k in enumerate(kinds)]


def test_a_chain_of_elementwise_operations_is_one_kernel():
    assert kernels(program("eee")) == [["e0", "e1", "e2"]]


def test_a_matrix_product_stands_alone():
    assert kernels(program("emmee")) == [["e0"], ["m1"], ["m2"], ["e3", "e4"]]


def test_a_break_cuts_the_graph_and_is_left_out():
    p = program("mepe")
    assert graphs(p) == [[p[0], p[1]], [p[3]]]


def test_nothing_is_fused_across_a_break():
    assert kernels(program("eepee")) == [["e0", "e1"], ["e3", "e4"]]


def test_breaks_beside_each_other_and_at_the_ends_add_nothing():
    p = program("ppeppmp")
    assert graphs(p) == [[p[2]], [p[5]]]
    assert kernels(p) == [["e2"], ["m5"]]


def test_a_program_without_operations():
    assert graphs([]) == [] and kernels([]) == []
    assert graphs(program("pp")) == [] and kernels(program("pp")) == []


def test_random_programs_against_a_count_of_borders():
    rng = random.Random(0)
    for _ in range(200):
        kinds = "".join(rng.choices("eeemp", k=rng.randint(1, 30)))
        got = kernels(program(kinds))
        assert [name for kernel in got for name in kernel] == [
            n for n, k in program(kinds) if k != "python"
        ]
        starts = sum(
            k == "m" or (k == "e" and before != "e")
            for before, k in zip("p" + kinds, kinds)
        )
        assert len(got) == starts


def test_the_program_is_left_as_it_was():
    p = program("epm")
    kernels(p)
    graphs(p)[0].append("mine")
    assert p == program("epm")
