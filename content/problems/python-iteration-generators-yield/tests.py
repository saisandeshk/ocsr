import itertools

from _load import load_solution

batches = load_solution(__file__).batches


def test_full_batches_and_the_rest():
    assert list(batches([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]


def test_the_rest_can_be_dropped():
    assert list(batches([1, 2, 3, 4, 5], 2, drop_last=True)) == [[1, 2], [3, 4]]


def test_no_empty_batch_at_the_end():
    assert list(batches([1, 2, 3, 4], 2)) == [[1, 2], [3, 4]]
    assert list(batches([], 3)) == [] and list(batches([], 3, drop_last=True)) == []


def test_a_batch_larger_than_everything():
    assert (
        list(batches("ab", 5)) == [["a", "b"]]
        and list(batches("ab", 5, drop_last=True)) == []
    )


def test_a_source_without_an_end():
    got = batches(itertools.count(), 3)
    assert next(got) == [0, 1, 2] and next(got) == [3, 4, 5]


def test_it_reads_no_further_than_it_has_to():
    taken = []

    def source():
        for n in range(10):
            taken.append(n)
            yield n

    got = batches(source(), 3)
    assert taken == []
    next(got)
    assert taken == [0, 1, 2]
    next(got)
    assert taken == [0, 1, 2, 3, 4, 5]


def test_an_earlier_batch_stays_as_it_was():
    got = batches(range(6), 2)
    first = next(got)
    second = next(got)
    assert first == [0, 1] and second == [2, 3] and first is not second


def test_batches_are_lists():
    assert all(type(b) is list for b in batches("abcde", 2))


def test_items_that_look_like_nothing():
    assert list(batches([None, 0, "", False, []], 2)) == [[None, 0], ["", False], [[]]]


def test_batches_of_one():
    assert list(batches("abc", 1)) == [["a"], ["b"], ["c"]]
