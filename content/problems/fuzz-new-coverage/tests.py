import time

from _load import load_solution

mod = load_solution(__file__)
bucket, features, interesting = mod.bucket, mod.features, mod.interesting


def test_small_counts_have_classes_of_their_own():
    assert [bucket(n) for n in (1, 2, 3, 4)] == [1, 2, 3, 4]


def test_the_borders_of_the_large_classes():
    counts = (4, 7, 8, 15, 16, 31, 32, 64, 127, 128, 255, 10**6)
    assert [bucket(n) for n in counts] == [
        4,
        4,
        8,
        8,
        16,
        16,
        32,
        32,
        32,
        128,
        128,
        128,
    ]


def test_every_step_is_an_edge_and_the_first_one_too():
    assert features(["a", "b", "c"]) == {(None, "a", 1), ("a", "b", 1), ("b", "c", 1)}
    assert features(["a"]) == {(None, "a", 1)} and features([]) == set()


def test_an_edge_has_a_direction():
    assert features([1, 2]) != features([2, 1])
    assert features([1, 2, 1]) == {(None, 1, 1), (1, 2, 1), (2, 1, 1)}


def test_edges_are_counted_and_put_into_classes():
    # 9 times "x" in a row are 8 steps from x to x.
    assert features(["x"] * 9) == {(None, "x", 1), ("x", "x", 8)}
    assert features(["a", "b"] * 6) == {(None, "a", 1), ("a", "b", 4), ("b", "a", 4)}


def test_the_same_run_is_interesting_once():
    assert interesting([["a", "b"], ["a", "b"], ["a", "b"]]) == [0]
    assert interesting([]) == []


def test_a_new_way_between_known_blocks_is_interesting():
    # The third one jumps over b. All its blocks were seen.
    assert interesting([["a", "b", "c"], ["a", "b"], ["a", "c"]]) == [0, 2]


def test_a_loop_is_interesting_when_its_class_changes():
    runs = [["s"] + ["x"] * n for n in range(1, 41)]
    # n rounds are n - 1 steps from x to x.
    assert [i + 1 for i in interesting(runs)] == [1, 2, 3, 4, 5, 9, 17, 33]
    # From the long ones to the short ones, the shortest brings nothing new.
    assert [40 - i for i in interesting(runs[::-1])] == [40, 32, 16, 8, 4, 3, 2]


def test_parts_that_were_seen_in_different_runs_are_not_new():
    assert interesting([["a", "b"], ["b", "c"], ["a", "b", "c"]]) == [0, 1]


def test_empty_runs_are_never_kept():
    assert interesting([[], ["a"], [], ["a"], ["b"]]) == [1, 4]


def test_the_traces_are_not_changed():
    runs = [["a", "b"], ["b"]]
    interesting(runs)
    features(runs[0])
    assert runs == [["a", "b"], ["b"]]


def test_many_runs_are_not_compared_with_each_other():
    runs = [[i, i + 1, i + 2] for i in range(20_000)]
    start = time.thread_time()
    assert len(interesting(runs)) == 20_000
    assert time.thread_time() - start < 3
