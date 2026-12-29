import random
import time

import pytest

from _load import load_solution

Memory = load_solution(__file__).Memory


def contents(memory, pid, n):
    return [memory.read(pid, page) for page in range(n)]


def test_a_process_has_a_frame_for_each_page():
    memory = Memory(10)
    values = ["a", "b", "a"]
    assert memory.start(values) == 0
    assert memory.start([]) == 1
    assert memory.used == 3
    values[0] = "changed"
    assert contents(memory, 0, 3) == ["a", "b", "a"]


def test_writing_alone_changes_the_value_in_place():
    memory = Memory(2)
    pid = memory.start([1, 2])
    memory.write(pid, 1, 20)
    memory.write(pid, 1, 21)
    assert contents(memory, pid, 2) == [1, 21]
    assert memory.used == 2 and memory.copies == 0


def test_a_fork_uses_no_frame_and_sees_the_same():
    memory = Memory(3)
    parent = memory.start("xyz")
    children = [memory.fork(parent) for _ in range(4)]
    assert children == [1, 2, 3, 4]
    assert memory.used == 3 and memory.copies == 0
    assert all(contents(memory, pid, 3) == ["x", "y", "z"] for pid in children)


def test_a_write_is_seen_by_the_writer_alone():
    for writer, other in ((0, 1), (1, 0)):
        memory = Memory(5)
        memory.fork(memory.start([1, 2]))
        memory.write(writer, 0, 9)
        assert contents(memory, writer, 2) == [9, 2]
        assert contents(memory, other, 2) == [1, 2]
        assert memory.used == 3 and memory.copies == 1


def test_the_last_user_of_a_frame_does_not_copy():
    memory = Memory(5)
    memory.fork(memory.start([1]))
    memory.write(1, 0, 2)
    memory.write(0, 0, 3)
    memory.write(1, 0, 4)
    assert memory.copies == 1 and memory.used == 2
    memory.fork(0)
    memory.exit(0)
    memory.write(2, 0, 5)
    assert memory.copies == 1
    assert [memory.read(1, 0), memory.read(2, 0)] == [4, 5]


def test_an_equal_value_is_copied_too():
    memory = Memory(5)
    memory.fork(memory.start([1]))
    memory.write(1, 0, 1)
    assert memory.copies == 1 and memory.used == 2


def test_exit_frees_only_what_nobody_uses():
    memory = Memory(4)
    memory.fork(memory.start([1, 2, 3]))
    memory.write(1, 0, 10)
    memory.exit(0)
    assert memory.used == 3
    assert contents(memory, 1, 3) == [10, 2, 3]
    assert memory.start([7]) == 2
    memory.exit(1)
    assert memory.used == 1
    assert contents(memory, memory.start([8, 9, 8]), 3) == [8, 9, 8]
    assert memory.read(2, 0) == 7


def test_without_a_free_frame_nothing_changes():
    memory = Memory(3)
    memory.fork(memory.start([1, 2]))
    with pytest.raises(MemoryError):
        memory.start([5, 6])
    assert memory.used == 2
    memory.write(1, 0, 10)
    with pytest.raises(MemoryError):
        memory.write(1, 1, 20)
    assert contents(memory, 0, 2) == [1, 2] and contents(memory, 1, 2) == [10, 2]
    assert memory.copies == 1 and memory.used == 3
    memory.write(1, 0, 11)
    memory.exit(0)
    memory.write(1, 1, 20)
    assert contents(memory, 1, 2) == [11, 20]
    assert memory.start([]) == 2


def test_random_steps_agree_with_real_copies():
    rng = random.Random(1)
    memory, real = Memory(1000), {}
    real[memory.start([0] * 6)] = [0] * 6
    for step in range(3000):
        pid = rng.choice(list(real))
        what = rng.random()
        if what < 0.1 and len(real) < 20:
            real[memory.fork(pid)] = list(real[pid])
        elif what < 0.15 and len(real) > 1:
            memory.exit(pid)
            del real[pid]
        else:
            page = rng.randrange(6)
            memory.write(pid, page, step)
            real[pid][page] = step
        assert all(contents(memory, p, 6) == real[p] for p in real)
        assert memory.used == len(
            {(page, v[page]) for v in real.values() for page in range(6)}
        )


def test_a_write_does_not_ask_all_processes():
    memory = Memory(10_000)
    parent = memory.start([0] * 100)
    children = [memory.fork(parent) for _ in range(3000)]
    begin = time.thread_time()
    for child in children:
        for _ in range(10):
            memory.write(child, 5, child)
    assert time.thread_time() - begin < 1
    assert memory.copies == 3000
