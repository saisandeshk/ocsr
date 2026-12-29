import copy
import random

from _load import load_solution

mod = load_solution(__file__)
live_after, removable = mod.live_after, mod.removable


def line(*steps):
    """A program without jumps, from (target, reads) for each instruction."""
    last = len(steps) - 1
    return [(t, r, (i + 1,) if i < last else ()) for i, (t, r) in enumerate(steps)]


def by_paths(program):
    """The same answer, by walking: a variable is live after an instruction if some way
    from there meets a read of it before it meets a new value."""
    names = {n for t, r, _ in program for n in (t, *r) if n is not None}
    result = []
    for _, _, following in program:
        live = set()
        for name in names:
            todo, seen = list(following), set()
            while todo:
                i = todo.pop()
                if i in seen:
                    continue
                seen.add(i)
                target, reads, more = program[i]
                if name in reads:
                    live.add(name)
                    break
                if target != name:
                    todo += more
        result.append(live)
    return result


def random_program(rng, n):
    names = "abcd"
    return [
        (
            rng.choice([None, *names]),
            tuple(rng.sample(names, rng.choice([0, 1, 1, 2]))),
            tuple(rng.sample(range(n), rng.choice([0, 1, 1, 2]))),
        )
        for _ in range(n)
    ]


def test_a_value_is_live_until_its_last_read():
    program = line(("a", ()), ("b", ("a",)), ("c", ("a", "b")), (None, ("c",)))
    assert live_after(program) == [{"a"}, {"a", "b"}, {"c"}, set()]


def test_a_new_value_ends_the_life_of_the_old_one():
    program = line(("a", ()), ("a", ()), (None, ("a",)))
    assert live_after(program) == [set(), {"a"}, set()]
    assert removable(program) == [0]


def test_an_instruction_reads_before_it_writes():
    program = line(("a", ()), ("a", ("a",)), (None, ("a",)))
    assert live_after(program) == [{"a"}, {"a"}, set()]
    assert removable(program) == []


def test_one_of_two_ways_is_enough():
    # 0 sets a, 1 goes to 2 or 3, only 3 reads a.
    program = [
        ("a", (), (1,)),
        (None, ("c",), (2, 3)),
        (None, (), ()),
        (None, ("a",), ()),
    ]
    assert live_after(program) == [{"a", "c"}, {"a"}, set(), set()]


def test_a_loop_reads_in_its_next_round():
    # The value that instruction 2 makes is read by instruction 1,
    # which stands above it.
    program = [
        ("i", (), (1,)),
        ("s", ("s", "i"), (2,)),
        ("i", ("i",), (3,)),
        (None, ("i", "n"), (1, 4)),
        (None, ("s",), ()),
    ]
    assert live_after(program) == [
        {"i", "n", "s"},
        {"i", "n", "s"},
        {"i", "n", "s"},
        {"i", "n", "s"},
        set(),
    ]


def test_what_only_served_a_removed_one_goes_as_well():
    program = line(("a", ()), ("b", ("a",)), ("c", ("b",)), ("d", ()), (None, ("d",)))
    assert removable(program) == [0, 1, 2]


def test_a_counter_that_feeds_only_itself_stays():
    # 1 adds one to k in each round, and nobody else ever reads it.
    program = [
        ("k", (), (1,)),
        ("k", ("k",), (2,)),
        (None, ("go",), (1, 3)),
        (None, (), ()),
    ]
    assert live_after(program)[1] == {"k", "go"}
    assert removable(program) == []


def test_an_instruction_without_a_target_is_never_removed():
    assert removable(line((None, ()), (None, ("a",)))) == []
    assert live_after([]) == [] and removable([]) == []


def test_random_programs_agree_with_walking_every_way():
    rng = random.Random(0)
    for _ in range(300):
        program = random_program(rng, rng.randint(2, 12))
        assert live_after(program) == by_paths(program)


def test_after_removing_nothing_more_can_go():
    rng = random.Random(1)
    for _ in range(200):
        program = random_program(rng, 10)
        want, left = set(), copy.deepcopy(program)
        while True:
            live = by_paths(left)
            i = next(
                (i for i, x in enumerate(left) if x[0] and x[0] not in live[i]), None
            )
            if i is None:
                break
            want.add(i)
            left[i] = (None, (), left[i][2])
        assert removable(program) == sorted(want)


def test_the_program_is_not_changed():
    program = line(("a", ()), ("b", ("a",)), (None, ()))
    before = copy.deepcopy(program)
    live_after(program)
    assert removable(program) == [0, 1] and program == before
