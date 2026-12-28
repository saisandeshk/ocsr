import numpy as np

from _load import load_solution

Pipeline = load_solution(__file__).Pipeline


class Center:
    def __init__(self):
        self.learned = 0

    def fit(self, X, y=None):
        self.mean = X.mean(axis=0)
        self.learned += 1

    def transform(self, X):
        return X - self.mean


class Times:
    def __init__(self, factor):
        self.factor, self.saw = factor, None

    def fit(self, X, y=None):
        self.saw = X.copy()

    def transform(self, X):
        return X * self.factor


class Remember:
    """A model that says the sum of each row, and remembers what it was trained on."""

    learned = 0

    def fit(self, X, y):
        self.X, self.y = X.copy(), y.copy()
        self.learned += 1

    def predict(self, X):
        return X.sum(axis=1)


X, Y = np.array([[1.0, 2.0], [3.0, 6.0]]), np.array([0, 1])


def test_the_model_learns_from_what_the_steps_have_made():
    model = Remember()
    Pipeline([Center(), Times(10), model]).fit(X, Y)
    assert model.X.tolist() == [[-10, -20], [10, 20]] and model.y.tolist() == [0, 1]


def test_each_step_learns_from_the_one_before_it():
    second = Times(2)
    Pipeline([Center(), second, Remember()]).fit(X, Y)
    assert second.saw.tolist() == [[-1, -2], [1, 2]]


def test_new_rows_go_through_the_same_steps():
    pipe = Pipeline([Center(), Times(10), Remember()]).fit(X, Y)
    # The training mean is (2, 4).
    assert pipe.predict(np.array([[3.0, 4.0], [2.0, 5.0], [0.0, 0.0]])).tolist() == [
        10,
        10,
        -60,
    ]


def test_predicting_learns_nothing():
    center, model = Center(), Remember()
    pipe = Pipeline([center, model]).fit(X, Y)
    pipe.predict(np.full((5, 2), 1000.0))
    pipe.predict(np.zeros((1, 2)))
    assert center.learned == 1 and model.learned == 1 and center.mean.tolist() == [2, 4]


def test_a_single_new_row():
    pipe = Pipeline([Center(), Remember()]).fit(X, Y)
    assert pipe.predict(np.array([[2.0, 7.0]])).tolist() == [3]


def test_the_order_of_the_steps_matters():
    class Plus:
        def fit(self, X, y=None): ...

        def transform(self, X):
            return X + 1

    a = Pipeline([Plus(), Times(2), Remember()]).fit(X, Y).predict(np.ones((1, 1)))
    b = Pipeline([Times(2), Plus(), Remember()]).fit(X, Y).predict(np.ones((1, 1)))
    assert (a[0], b[0]) == (4, 3)


def test_only_a_model():
    assert Pipeline([Remember()]).fit(X, Y).predict(X).tolist() == [3, 9]


def test_a_pipeline_is_a_model_itself():
    inner = Pipeline([Times(2), Remember()])
    assert Pipeline([Times(3), inner]).fit(X, Y).predict(np.ones((1, 2))).tolist() == [
        12
    ]


def test_fit_returns_the_pipeline_and_the_list_stays():
    steps = [Center(), Remember()]
    pipe = Pipeline(steps)
    assert pipe.fit(X, Y) is pipe and len(steps) == 2


def test_a_second_training_replaces_the_first():
    pipe = Pipeline([Center(), Remember()]).fit(X, Y)
    pipe.fit(X + 100, Y)
    assert pipe.predict(np.array([[102.0, 104.0]])).tolist() == [0]


def test_the_tables_are_left_as_they_were():
    before = X.copy()
    Pipeline([Center(), Times(5), Remember()]).fit(X, Y).predict(X)
    assert np.array_equal(X, before)
