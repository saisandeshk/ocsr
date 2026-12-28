from _load import load_solution

_module = load_solution(__file__)
schedule = _module.schedule
most_kept = _module.most_kept


def passes(text):
    return [(p[0], int(p[1:])) for p in text.split()]


def test_a_single_stage_turns_around_at_once():
    assert schedule(1, 3) == [passes("F0 B0 F1 B1 F2 B2")]


def test_two_stages_and_three_micro_batches():
    assert schedule(2, 3) == [passes("F0 F1 B0 F2 B1 B2"), passes("F0 B0 F1 B1 F2 B2")]


def test_fewer_micro_batches_than_stages():
    got = schedule(4, 2)
    assert got[0] == got[1] == passes("F0 F1 B0 B1")
    assert got[2] == passes("F0 F1 B0 B1") and got[3] == passes("F0 B0 F1 B1")


def test_what_is_kept_by_hand():
    assert most_kept(passes("F0 F1 F2 B0 B1 B2")) == 3
    assert most_kept(passes("F0 B0 F1 F2 B2 B1 F3 B3")) == 2
    assert most_kept([]) == 0


def test_every_pass_is_done_once_and_in_order():
    for stages in range(1, 7):
        for micro in range(1, 9):
            got = schedule(stages, micro)
            assert len(got) == stages
            for done in got:
                assert [i for kind, i in done if kind == "F"] == list(range(micro))
                assert [i for kind, i in done if kind == "B"] == list(range(micro))
                assert all(
                    done.index(("F", i)) < done.index(("B", i)) for i in range(micro)
                )


def test_a_stage_keeps_as_many_as_there_are_stages_to_the_end():
    kept = [most_kept(done) for done in schedule(8, 64)]
    assert kept == [8, 7, 6, 5, 4, 3, 2, 1]
    assert [most_kept(done) for done in schedule(8, 3)] == [3, 3, 3, 3, 3, 3, 2, 1]


def test_no_stage_waits_forever_and_the_time_is_that_of_a_pipeline():
    for stages in range(1, 6):
        for micro in range(1, 8):
            todo, done, steps = [list(p) for p in schedule(stages, micro)], set(), 0
            while any(todo):
                now = []
                for s, rest in enumerate(todo):
                    if rest:
                        kind, i = rest[0]
                        before = ("F", s - 1, i) if kind == "F" else ("B", s + 1, i)
                        if before in done or before[1] in (-1, stages):
                            now.append((kind, s, i))
                assert now, "every stage waits for another"
                for kind, s, i in now:
                    todo[s].pop(0)
                    done.add((kind, s, i))
                steps += 1
            assert steps == 2 * (micro + stages - 1)
