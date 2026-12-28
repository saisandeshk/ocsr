import numpy as np

from _load import load_solution

nested_cross_validation = load_solution(__file__).nested_cross_validation


def right(labels, predictions):
    return float(np.mean(labels == predictions))


def threshold(params, X_train, y_train, X_test):
    """Says 1 above a fixed number. Nothing is learned."""
    return (X_test[:, 0] > params["at"]).astype(int)


def rows_of(X):
    return set(X[:, 0].astype(int).tolist())


X = np.arange(30.0)[:, None]
Y = (X[:, 0] > 14).astype(int)


def test_a_score_for_each_outer_part():
    for k in (2, 3, 5):
        got = nested_cross_validation(
            X, Y, {"at": [14.5]}, k, 2, threshold, right, seed=0
        )
        assert len(got) == k and all(score == 1.0 for score in got)


def test_the_best_setting_is_found_inside():
    got = nested_cross_validation(
        X, Y, {"at": [2.5, 14.5, 25.5]}, 5, 3, threshold, right, seed=1
    )
    assert got == [1.0] * 5


def test_the_outer_test_rows_are_seen_once():
    calls = []

    def watch(params, X_train, y_train, X_test):
        calls.append((rows_of(X_train), rows_of(X_test)))
        return np.zeros(len(X_test))

    nested_cross_validation(X, Y, {"at": [1, 2]}, 3, 2, watch, right, seed=0)
    # Two settings in two inner parts, and then the final model:
    # five calls for each outer part.
    assert len(calls) == 15
    for i in range(0, 15, 5):
        *inner, (train, test) = calls[i : i + 5]
        assert len(test) == 10 and train | test == set(range(30)) and not train & test
        for a, b in inner:
            assert not (a | b) & test, "rows of the outer test were used for the choice"
            assert a | b == train and not a & b


def test_the_final_model_is_trained_on_all_training_rows():
    sizes = []

    def watch(params, X_train, y_train, X_test):
        sizes.append((len(X_train), len(X_test)))
        return np.zeros(len(X_test))

    nested_cross_validation(X, Y, {"at": [1]}, 5, 4, watch, right, seed=0)
    assert sizes == [(18, 6)] * 4 + [(24, 6)] + ([(18, 6)] * 4 + [(24, 6)]) * 4


def test_rows_and_labels_stay_together():
    def look_up(params, X_train, y_train, X_test):
        assert np.array_equal(y_train, X_train[:, 0] % 7)
        return X_test[:, 0] % 7

    assert (
        nested_cross_validation(
            X, X[:, 0] % 7, {"at": [0]}, 3, 3, look_up, right, seed=2
        )
        == [1.0] * 3
    )


def test_the_scores_of_the_inner_parts_are_averaged():
    # Setting 1 is right on half of everything, setting 2 on all rows below 15.
    # The mean decides, not the best part.
    def model(params, X_train, y_train, X_test):
        x = X_test[:, 0]
        return Y[x.astype(int)] ^ (
            (x % 2 == 0) if params["at"] == 1 else (x > 11)
        ).astype(int)

    got = nested_cross_validation(X, Y, {"at": [1, 2]}, 3, 3, model, right, seed=3)
    inner_choice_is_1 = np.mean(X[:, 0] % 2 == 1) > np.mean(X[:, 0] <= 11)
    assert inner_choice_is_1 and abs(np.mean(got) - 0.5) < 0.01


def test_noise_gives_an_honest_one_half():
    rng = np.random.default_rng(4)
    y = rng.integers(0, 2, size=200)

    def guess(params, X_train, y_train, X_test):
        return np.random.default_rng(params["seed"]).integers(0, 2, size=len(X_test))

    grid = {"seed": list(range(30))}
    naive = max(right(y, guess({"seed": s}, None, None, y)) for s in range(30))
    honest = np.mean(
        nested_cross_validation(np.zeros((200, 1)), y, grid, 5, 3, guess, right, seed=0)
    )
    assert naive > 0.55 and abs(honest - 0.5) < 0.08
