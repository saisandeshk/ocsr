import pytest
from _load import load_solution

_module = load_solution(__file__)
Matrix, Dense, Diagonal, Product = (
    _module.Matrix,
    _module.Dense,
    _module.Diagonal,
    _module.Product,
)

A = [[1, 2, 0], [3, 4, 5]]


def full(m):
    """All entries, asked for one by one."""
    return [[m.entry(i, j) for j in range(m.shape[1])] for i in range(m.shape[0])]


def test_a_dense_matrix():
    a = Dense(A)
    assert a.shape == (2, 3) and full(a) == A and a.times([1, 10, 100]) == [21, 543]


def test_a_diagonal_matrix():
    d = Diagonal([2, 3])
    assert (
        d.shape == (2, 2)
        and full(d) == [[2, 0], [0, 3]]
        and d.times([10, 100]) == [20, 300]
    )


def test_a_product_of_two():
    p = Product(Diagonal([10, 100]), Dense(A))
    assert p.shape == (2, 3) and full(p) == [[10, 20, 0], [300, 400, 500]]
    assert p.times([1, 1, 1]) == [30, 1200]


def test_a_product_of_products():
    p = Product(Product(Dense([[1, 1]]), Dense(A)), Diagonal([1, 2, 3]))
    assert p.shape == (1, 3) and full(p) == [[4, 12, 15]] and p.times([1, 1, 1]) == [31]


def test_all_of_them_are_matrices():
    for m in (Dense(A), Diagonal([1]), Product(Diagonal([1]), Diagonal([2]))):
        assert isinstance(m, Matrix)


def test_times_says_the_same_as_the_entries():
    for m in (Dense(A), Diagonal([4, 5, 6]), Product(Dense(A), Diagonal([4, 5, 6]))):
        x = [2, 3, 5]
        assert m.times(x) == Matrix.times(m, x)


def test_a_place_that_does_not_exist_is_an_error_everywhere():
    for m in (
        Dense([[1, 2], [3, 4]]),
        Diagonal([1, 2]),
        Product(Diagonal([1, 2]), Diagonal([1, 2])),
    ):
        for i, j in ((2, 0), (0, 2), (-1, 0), (0, -1), (5, 5)):
            with pytest.raises(IndexError):
                m.entry(i, j)


def test_a_vector_of_the_wrong_length_is_an_error_everywhere():
    for m in (
        Dense([[1, 2], [3, 4]]),
        Diagonal([1, 2]),
        Product(Diagonal([1, 2]), Diagonal([1, 2])),
    ):
        for x in ([1], [1, 2, 3]):
            with pytest.raises(ValueError):
                m.times(x)


def test_parts_that_do_not_fit_together():
    with pytest.raises(ValueError):
        Product(Dense(A), Dense(A))


def test_a_diagonal_with_a_million_rows():
    got = Diagonal(range(1_000_000)).times([2] * 1_000_000)
    assert len(got) == 1_000_000 and got[-1] == 1_999_998


def test_a_product_multiplies_vectors_only():
    class Watched(Dense):
        asked = 0

        def entry(self, i, j):
            Watched.asked += 1
            return super().entry(i, j)

    n = 60
    square = Watched([[1] * n for _ in range(n)])
    assert Product(square, square).times([1] * n) == [n * n] * n
    assert Watched.asked <= 2 * n * n
