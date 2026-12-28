import numpy as np

from _load import load_solution

_module = load_solution(__file__)
Module = _module.Module


def module(*parameters, **children):
    """A module with these arrays and these children."""
    m = Module()
    for i, p in enumerate(parameters):
        m.register_parameter(f"p{i}", p)
    for name, child in children.items():
        m.register_module(name, child)
    return m


def same(got, want):
    """Whether these are the same arrays, in the same order."""
    return (
        isinstance(got, list)
        and len(got) == len(want)
        and all(g is w for g, w in zip(got, want))
    )


def test_a_new_module_has_none():
    assert same(Module().parameters(), [])


def test_its_own_come_in_the_order_they_were_registered():
    w, b = np.ones((2, 3)), np.zeros(2)
    assert same(module(w, b).parameters(), [w, b])


def test_the_children_come_after_its_own():
    a, b, c, d = (np.array([float(i)]) for i in range(4))
    # The children are registered before the module's own parameter.
    m = module(first=module(b, c), second=module(d))
    m.register_parameter("own", a)
    assert same(m.parameters(), [a, b, c, d])


def test_any_depth_is_reached():
    deep = np.array([42.0])
    m = module(deep)
    for _ in range(20):
        m = module(inner=m)
    assert same(m.parameters(), [deep])


def test_a_child_between_two_others_brings_its_whole_tree():
    a, b, c, d = (np.array([float(i)]) for i in range(4))
    m = module(one=module(a), two=module(b, inner=module(c)), three=module(d))
    assert same(m.parameters(), [a, b, c, d])


def test_a_shared_array_counts_once():
    shared, other = np.ones((4, 2)), np.zeros(3)
    m = module(embed=module(shared), block=module(other), head=module(shared))
    assert same(m.parameters(), [shared, other])


def test_a_shared_layer_counts_once():
    w, b = np.ones((2, 2)), np.zeros(2)
    layer = module(w, b)
    assert same(module(first=layer, again=layer).parameters(), [w, b])


def test_equal_numbers_in_two_arrays_are_two_parameters():
    a, b = np.zeros(3), np.zeros(3)
    assert same(module(a, layer=module(b)).parameters(), [a, b])


def test_a_name_that_is_registered_again_is_replaced():
    old, new = np.zeros(1), np.ones(1)
    m = module(old)
    m.register_parameter("p0", new)
    assert same(m.parameters(), [new])


def test_two_modules_do_not_share_their_stores():
    a, b = module(np.zeros(1)), Module()
    assert same(b.parameters(), [])
    b.register_module("a", a)
    assert len(a.parameters()) == 1


def test_asking_does_not_change_the_answer():
    m = module(np.zeros(1), layer=module(np.ones(1)))
    first = m.parameters()
    first.clear()
    assert len(m.parameters()) == 2
