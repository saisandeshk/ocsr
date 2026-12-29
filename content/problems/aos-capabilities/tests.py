import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Kernel, Denied = mod.Kernel, mod.Denied


def allowed(kernel, process, number, right):
    try:
        kernel.use(process, number, right)
        return True
    except Denied:
        return False


def test_a_process_can_do_what_its_capability_says():
    kernel, file = Kernel(), object()
    number = kernel.create("shell", file, "rw")
    assert number == 0
    assert kernel.use("shell", 0, "r") is file and kernel.use("shell", 0, "w") is file
    with pytest.raises(Denied):
        kernel.use("shell", 0, "g")


def test_a_number_means_nothing_in_another_process():
    kernel = Kernel()
    kernel.create("shell", "file", "rw")
    for process, number in (("editor", 0), ("shell", 1), ("shell", -1)):
        with pytest.raises(Denied):
            kernel.use(process, number, "r")


def test_the_numbers_count_up_in_each_process_and_never_return():
    kernel = Kernel()
    assert [kernel.create("a", "x", "r") for _ in range(3)] == [0, 1, 2]
    assert kernel.create("b", "x", "rg") == 0
    kernel.delete("a", 2)
    assert kernel.create("a", "y", "r") == 3
    assert kernel.grant("b", 0, "a", "r") == 4


def test_a_copy_can_have_fewer_rights_and_never_more():
    kernel = Kernel()
    kernel.create("shell", "file", "rwg")
    assert kernel.grant("shell", 0, "editor", "rg") == 0
    assert kernel.use("editor", 0, "r") == "file"
    assert not allowed(kernel, "editor", 0, "w")
    with pytest.raises(Denied):
        kernel.grant("editor", 0, "plugin", "rw")
    assert kernel.grant("editor", 0, "plugin", "r") == 0


def test_without_the_right_to_grant_nothing_is_passed_on():
    kernel = Kernel()
    kernel.create("shell", "file", "rw")
    with pytest.raises(Denied):
        kernel.grant("shell", 0, "editor", "r")
    # What was refused has left nothing behind.
    assert kernel.create("editor", "other", "r") == 0


def test_taking_back_reaches_the_copies_of_the_copies():
    kernel = Kernel()
    kernel.create("shell", "file", "rwg")
    kernel.grant("shell", 0, "editor", "rg")
    kernel.grant("editor", 0, "plugin", "r")
    kernel.grant("shell", 0, "shell", "r")
    kernel.create("plugin", "own file", "r")
    kernel.revoke("shell", 0)
    assert allowed(kernel, "shell", 0, "w")
    for process, number in (("editor", 0), ("plugin", 0), ("shell", 1)):
        assert not allowed(kernel, process, number, "r")
    assert kernel.use("plugin", 1, "r") == "own file"


def test_taking_back_in_the_middle_leaves_what_is_above_and_beside():
    kernel = Kernel()
    kernel.create("a", "x", "rg")
    kernel.grant("a", 0, "b", "rg")
    kernel.grant("a", 0, "c", "r")
    kernel.grant("b", 0, "d", "r")
    kernel.revoke("b", 0)
    alive = [allowed(kernel, p, 0, "r") for p in "abcd"]
    assert alive == [True, True, True, False]


def test_two_capabilities_for_one_thing_are_independent():
    kernel = Kernel()
    for _ in range(2):
        kernel.create("a", "x", "rg")
    kernel.grant("a", 0, "b", "r")
    kernel.grant("a", 1, "b", "r")
    kernel.revoke("a", 0)
    assert not allowed(kernel, "b", 0, "r") and allowed(kernel, "b", 1, "r")


def test_giving_up_a_capability_does_not_free_its_copies():
    kernel = Kernel()
    kernel.create("a", "x", "rg")
    kernel.grant("a", 0, "b", "rg")
    kernel.grant("b", 0, "c", "r")
    kernel.delete("b", 0)
    assert not allowed(kernel, "b", 0, "r") and allowed(kernel, "c", 0, "r")
    kernel.revoke("a", 0)
    assert not allowed(kernel, "c", 0, "r")


def test_what_is_gone_can_do_nothing_at_all():
    kernel = Kernel()
    kernel.create("a", "x", "rwg")
    kernel.delete("a", 0)
    calls = (
        lambda: kernel.use("a", 0, "r"),
        lambda: kernel.grant("a", 0, "b", "r"),
        lambda: kernel.revoke("a", 0),
        lambda: kernel.delete("a", 0),
    )
    for call in calls:
        with pytest.raises(Denied):
            call()


def test_a_chain_of_many_copies_goes_at_once():
    kernel = Kernel()
    kernel.create("p0", "x", "rg")
    for i in range(5000):
        kernel.grant(f"p{i}", 0, f"p{i + 1}", "rg")
    kernel.revoke("p0", 0)
    assert allowed(kernel, "p0", 0, "r")
    assert not any(allowed(kernel, f"p{i + 1}", 0, "r") for i in range(5000))


def test_random_traffic_agrees_with_sets_of_ancestors():
    # Each capability knows all those that it comes from. Taking back one of them
    # ends every capability that has it among its ancestors.
    rng, kernel, alive = random.Random(0), Kernel(), {}
    for step in range(1500):
        action = rng.random()
        if action < 0.1 or not alive:
            process = rng.choice("abc")
            alive[process, kernel.create(process, step, "rg")] = (step, frozenset())
            continue
        place = rng.choice(sorted(alive))
        thing, above = alive[place]
        if action < 0.8:
            to = rng.choice("abc")
            alive[to, kernel.grant(*place, to, "rg")] = (thing, above | {place})
        elif action < 0.9:
            kernel.revoke(*place)
            alive = {p: v for p, v in alive.items() if place not in v[1]}
        else:
            kernel.delete(*place)
            del alive[place]
        if step % 50 == 0:
            for process in "abc":
                for number in range(step):
                    known = (process, number) in alive
                    assert allowed(kernel, process, number, "r") == known
    assert len(alive) > 10
    assert all(kernel.use(*place, "r") == v[0] for place, v in alive.items())
