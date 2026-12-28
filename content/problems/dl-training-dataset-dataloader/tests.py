import numpy as np

from _load import load_solution

_module = load_solution(__file__)
ArrayDataset, DataLoader = _module.ArrayDataset, _module.DataLoader


def numbered(n):
    """n examples whose features are ten times the target,
    so that a mixed-up pair is noticed."""
    return ArrayDataset(
        np.stack([np.arange(n) * 10.0, -np.arange(n)], axis=1), np.arange(n)
    )


def order(loader):
    """The targets of one pass, in the order in which they came."""
    return [int(y) for _, batch_y in loader for y in batch_y]


def test_a_dataset_returns_one_example():
    data = ArrayDataset(
        np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]), np.array([7, 8, 9])
    )
    x, y = data[1]
    assert len(data) == 3
    assert np.array_equal(x, [3, 4])
    assert y == 8


def test_batches_come_in_order_and_the_last_is_smaller():
    batches = list(DataLoader(numbered(5), batch_size=2))
    assert [y.tolist() for _, y in batches] == [[0, 1], [2, 3], [4]]
    assert [x.shape for x, _ in batches] == [(2, 2), (2, 2), (1, 2)]
    assert np.array_equal(batches[1][0], [[20, -2], [30, -3]])


def test_the_length_is_the_number_of_batches():
    for n, size, want in [(10, 3, 4), (10, 5, 2), (10, 1, 10), (3, 8, 1)]:
        loader = DataLoader(numbered(n), size)
        assert len(loader) == want
        assert len(list(loader)) == want


def test_shuffling_keeps_every_example_and_its_target():
    loader = DataLoader(numbered(23), 4, shuffle=True, seed=1)
    assert sorted(order(loader)) == list(range(23))
    for x, y in loader:
        assert np.array_equal(x[:, 0], y * 10)


def test_every_pass_has_a_new_order():
    loader = DataLoader(numbered(50), 8, shuffle=True, seed=2)
    first, second, third = (order(loader) for _ in range(3))
    assert first != list(range(50))
    assert first != second and second != third and first != third


def test_a_seed_repeats_all_the_passes():
    first, second = (
        DataLoader(numbered(50), 8, shuffle=True, seed=3) for _ in range(2)
    )
    assert [order(first) for _ in range(3)] == [order(second) for _ in range(3)]
    assert order(first) != order(DataLoader(numbered(50), 8, shuffle=True, seed=4))


def test_the_global_random_numbers_are_left_alone():
    np.random.seed(0)
    want = np.random.random()
    np.random.seed(0)
    order(DataLoader(numbered(20), 4, shuffle=True, seed=5))
    order(DataLoader(numbered(20), 4, shuffle=True))
    assert np.random.random() == want


def test_without_shuffling_every_pass_is_the_same():
    loader = DataLoader(numbered(7), 3, seed=6)
    assert order(loader) == order(loader) == list(range(7))


def test_examples_are_fetched_when_their_batch_is_due():
    class Slow:
        fetched = []

        def __len__(self):
            return 6

        def __getitem__(self, i):
            self.fetched.append(int(i))
            return np.zeros(3), i

    data = Slow()
    batches = iter(DataLoader(data, 2))
    next(batches)
    assert data.fetched == [0, 1]
    next(batches)
    assert data.fetched == [0, 1, 2, 3]
