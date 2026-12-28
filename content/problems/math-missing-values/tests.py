import warnings

import numpy as np

from _load import load_solution

Filler = load_solution(__file__).Filler

nan = np.nan
TRAIN = np.array(
    [[1.0, 50.0, 7.0], [2.0, nan, 7.0], [3.0, 70.0, nan], [4.0, 90.0, 9.0]]
)


def test_gaps_take_the_median_of_their_column():
    got = Filler().fit(TRAIN).transform(TRAIN)
    assert np.allclose(got[:, :3], [[1, 50, 7], [2, 70, 7], [3, 70, 7], [4, 90, 9]])


def test_a_column_for_each_one_with_gaps():
    got = Filler().fit(TRAIN).transform(TRAIN)
    assert got.shape == (4, 5) and np.allclose(
        got[:, 3:], [[0, 0], [1, 0], [0, 1], [0, 0]]
    )


def test_new_rows_are_filled_with_what_was_learned():
    got = (
        Filler()
        .fit(TRAIN)
        .transform(np.array([[nan, nan, 1000.0], [8.0, 2000.0, nan]]))
    )
    assert np.allclose(got, [[2.5, 70, 1000, 1, 0], [8, 2000, 7, 0, 1]])


def test_the_number_of_columns_never_changes():
    filler = Filler().fit(TRAIN)
    assert filler.transform(np.zeros((2, 3))).shape == (2, 5) and filler.transform(
        np.full((1, 3), nan)
    ).shape == (1, 5)


def test_a_table_without_gaps_stays_as_it_is():
    X = np.arange(6.0).reshape(3, 2)
    assert np.array_equal(Filler().fit(X).transform(X), X)


def test_an_outlier_does_not_move_the_filling():
    X = np.array([[1.0], [2.0], [3.0], [1e9], [nan], [2.0]])
    assert Filler().fit(X).transform(X)[4, 0] == 2.0


def test_a_column_that_is_completely_empty():
    X = np.array([[1.0, nan], [2.0, nan]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = Filler().fit(X).transform(X)
    assert np.allclose(got, [[1, 0, 1], [2, 0, 1]])


def test_fit_returns_the_object_itself():
    filler = Filler()
    assert filler.fit(TRAIN) is filler


def test_two_fillers_do_not_share_what_they_learned():
    a, b = (
        Filler().fit(np.array([[1.0], [nan]])),
        Filler().fit(np.array([[5.0], [nan]])),
    )
    assert (
        a.transform(np.array([[nan]]))[0, 0] == 1
        and b.transform(np.array([[nan]]))[0, 0] == 5
    )


def test_no_table_is_changed():
    X = TRAIN.copy()
    Filler().fit(X).transform(X)
    assert np.array_equal(X, TRAIN, equal_nan=True)
