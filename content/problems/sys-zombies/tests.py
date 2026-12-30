import pytest

from _load import load_solution

Kernel = load_solution(__file__).Kernel


def test_numbers_are_given_one_after_the_other():
    kernel = Kernel(10)
    assert [kernel.fork(1), kernel.fork(1), kernel.fork(2)] == [2, 3, 4]
    assert kernel.zombies() == []


def test_an_ended_child_stays_until_its_parent_waits():
    kernel = Kernel(10)
    parent = kernel.fork(1)
    child = kernel.fork(parent)
    assert kernel.wait(parent) is None
    kernel.exit(child, 3)
    assert kernel.zombies() == [child]
    assert kernel.wait(parent) == (child, 3 << 8)
    assert kernel.zombies() == []
    with pytest.raises(ChildProcessError):
        kernel.wait(parent)


def test_the_status_keeps_eight_bits_or_the_signal():
    kernel = Kernel(50)
    parent = kernel.fork(1)
    for code, status in (
        (0, 0),
        (1, 256),
        (255, 65280),
        (256, 0),
        (-1, 65280),
        (513, 256),
    ):
        kernel.exit(kernel.fork(parent), code)
        assert kernel.wait(parent)[1] == status
    kernel.kill(kernel.fork(parent), 11)
    assert kernel.wait(parent)[1] == 11


def test_wait_returns_the_child_that_ended_first():
    kernel = Kernel(20)
    parent = kernel.fork(1)
    a, b, c, d = (kernel.fork(parent) for _ in range(4))
    for child in (c, a, d):
        kernel.exit(child, child)
    assert kernel.zombies() == [a, c, d]
    assert [kernel.wait(parent)[0] for _ in range(3)] == [c, a, d]
    assert kernel.wait(parent) is None
    kernel.kill(b, 15)
    assert kernel.wait(parent) == (b, 15)


def test_a_zombie_cannot_be_killed():
    kernel = Kernel(10)
    parent = kernel.fork(1)
    child = kernel.fork(parent)
    kernel.exit(child, 7)
    kernel.kill(child, 9)
    assert kernel.zombies() == [child]
    assert kernel.wait(parent) == (child, 7 << 8)


def test_children_of_the_first_process_are_gone_at_once():
    kernel = Kernel(10)
    child = kernel.fork(1)
    kernel.exit(child, 1)
    assert kernel.zombies() == []


def test_orphans_go_on_and_leave_no_zombie():
    kernel = Kernel(10)
    parent = kernel.fork(1)
    a, b, c = (kernel.fork(parent) for _ in range(3))
    grandchild = kernel.fork(b)
    kernel.exit(a, 0)
    kernel.kill(parent, 9)
    assert kernel.zombies() == []
    kernel.exit(grandchild, 0)
    assert kernel.zombies() == [grandchild]
    kernel.exit(c, 0)
    assert kernel.zombies() == [grandchild]
    kernel.exit(b, 0)
    assert kernel.zombies() == []


def test_nobody_gets_the_child_of_another_process():
    kernel = Kernel(10)
    a, b = kernel.fork(1), kernel.fork(1)
    of_a, of_b = kernel.fork(a), kernel.fork(b)
    kernel.exit(of_a, 0)
    assert kernel.wait(b) is None
    kernel.exit(of_b, 0)
    assert kernel.wait(b)[0] == of_b
    assert kernel.wait(a)[0] == of_a


def test_a_free_number_is_used_again_only_after_a_round():
    kernel = Kernel(6)
    parent = kernel.fork(1)
    first = kernel.fork(parent)
    kernel.exit(first, 0)
    kernel.wait(parent)
    assert [kernel.fork(parent) for _ in range(4)] == [4, 5, 6, 3]


def test_the_last_number_can_be_the_only_free_one():
    kernel = Kernel(3)
    assert [kernel.fork(1), kernel.fork(1), kernel.fork(1)] == [2, 3, -1]
    kernel.exit(3, 0)
    assert kernel.fork(1) == 3


def test_without_wait_the_numbers_run_out():
    kernel = Kernel(6)
    parent = kernel.fork(1)
    for child in (3, 4, 5, 6):
        assert kernel.fork(parent) == child
        kernel.exit(child, 0)
    assert kernel.fork(parent) == kernel.fork(1) == -1
    assert kernel.wait(parent)[0] == 3
    assert kernel.fork(1) == 3
    assert kernel.fork(1) == -1
    kernel.exit(3, 0)
    assert kernel.wait(parent)[0] == 4
    assert [kernel.fork(1), kernel.fork(1), kernel.fork(1)] == [4, 3, -1]
