import random

from _load import load_solution

mod = load_solution(__file__)
Copy = mod.Copy


def test_a_writer_who_has_seen_the_value_replaces_it():
    a = Copy("A")
    assert a.get() == ([], {})
    a.put("one", {})
    a.put("two", a.get()[1])
    assert a.get() == (["two"], {"A": 2})


def test_two_who_know_nothing_of_each_other():
    a = Copy("A")
    a.put("one", {})
    a.put("two", {})
    assert a.get() == (["one", "two"], {"A": 2})
    # Somebody who has only seen the first one replaces the first one.
    a.put("three", {"A": 1})
    assert a.get() == (["two", "three"], {"A": 3})
    a.put("all", a.get()[1])
    assert a.get() == (["all"], {"A": 4})


def test_copies_that_meet_keep_both():
    a, b = Copy("A"), Copy("B")
    a.put("x", {})
    b.put("y", {})
    a.merge(b)
    assert a.get() == (["x", "y"], {"A": 1, "B": 1})
    assert b.get() == (["y"], {"B": 1})
    a.merge(b)
    a.merge(a)
    assert a.get()[0] == ["x", "y"]


def test_what_was_replaced_does_not_come_back():
    a, b = Copy("A"), Copy("B")
    a.put("old", {})
    b.merge(a)
    a.put("new", a.get()[1])
    a.merge(b)
    assert a.get()[0] == ["new"]
    b.merge(a)
    assert b.get() == (["new"], {"A": 2})


def test_a_context_from_somewhere_else():
    a, b = Copy("A"), Copy("B")
    b.put("early", {})
    _, context = b.get()
    # The write goes to a copy that has never heard of "early".
    a.put("late", context)
    assert a.get() == (["late"], {"A": 1, "B": 1})
    a.merge(b)
    assert a.get()[0] == ["late"]
    b.merge(a)
    assert b.get()[0] == ["late"]


def test_equal_values_and_lists_as_values():
    a, b = Copy("A"), Copy("B")
    a.put([1], {})
    b.put([1], {})
    a.merge(b)
    assert a.get()[0] == [[1], [1]]


def test_the_context_belongs_to_the_reader():
    a = Copy("A")
    a.put("x", {})
    values, context = a.get()
    context["A"] = 99
    values.clear()
    assert a.get() == (["x"], {"A": 1})
    mine = {}
    a.put("y", mine)
    assert mine == {}


def test_it_does_not_matter_who_meets_whom_first():
    def three():
        copies = [Copy(name) for name in "ABC"]
        for copy in copies:
            copy.put(copy.name, {})
            copy.put(copy.name * 2, {})
        copies[2].put("CCC", copies[2].get()[1])
        return copies

    results = []
    for order in ("ABC", "CAB", "BCA", "CBA"):
        copies = dict(zip("ABC", three()))
        first, *rest = (copies[name] for name in order)
        for other in rest:
            first.merge(other)
        results.append(first.get())
    assert all(r == results[0] for r in results)
    assert results[0][0] == ["A", "AA", "B", "BB", "CCC"]


def test_random_lives_against_a_complete_history():
    """Each write remembers the whole set of writes that its writer had seen."""
    rng = random.Random(9)
    most = 0
    for _ in range(60):
        copies = [Copy(name) for name in "ABC"]
        known = [set() for _ in copies]
        replaced, readers, number = {}, [({}, frozenset())], 0
        for _ in range(60):
            i, what = rng.randrange(3), rng.random()
            if what < 0.35:
                context, had_seen = rng.choice(readers)
                number += 1
                copies[i].put(number, dict(context))
                replaced[number] = had_seen
                known[i] |= had_seen | {number}
            elif what < 0.65:
                readers.append((copies[i].get()[1], frozenset(known[i])))
                readers = readers[-4:]
            else:
                j = rng.randrange(3)
                copies[i].merge(copies[j])
                known[i] |= known[j]
            gone = set().union(*(replaced[w] for w in known[i]), set())
            values = copies[i].get()[0]
            assert sorted(values) == sorted(known[i] - gone)
            most = max(most, len(values))
    assert most > 4
