import time

from _load import load_solution

mod = load_solution(__file__)
first_difference = mod.first_difference


class Shelf:
    """The truth: a dictionary with a few methods."""

    def __init__(self):
        self.d = {}

    def put(self, key, value):
        self.d[key] = value

    def get(self, key):
        return self.d[key]

    def drop(self, key):
        del self.d[key]

    def size(self):
        return len(self.d)


CALLS = [("put", "a", 1), ("put", "b", 2), ("get", "a"), ("drop", "a"), ("size",)]


def test_the_same_class_has_no_difference():
    assert first_difference(Shelf, Shelf, CALLS, 4) is None
    assert first_difference(Shelf, Shelf, [], 3) is None


def test_an_error_must_not_become_a_value():
    class Friendly(Shelf):
        def get(self, key):
            return self.d.get(key)

    assert first_difference(Friendly, Shelf, CALLS, 3) == [("get", "a")]
    assert first_difference(Friendly, Shelf, CALLS[:2] + CALLS[3:], 3) is None


def test_errors_may_be_more_special_but_not_more_general():
    class Special(KeyError):
        pass

    class Polite(Shelf):
        def get(self, key):
            if key not in self.d:
                raise Special(key)
            return self.d[key]

    assert first_difference(Polite, Shelf, CALLS, 3) is None
    assert first_difference(Shelf, Polite, CALLS, 3) == [("get", "a")]


def test_a_missing_method_is_found():
    class Poor:
        def put(self, key, value):
            pass

    assert first_difference(Poor, Shelf, [("put", "a", 1), ("size",)], 2) == [("size",)]


def test_the_shortest_sequence_in_the_order_of_the_calls():
    class Forgetful(Shelf):
        """Forgets the oldest entry if a third one comes."""

        def put(self, key, value):
            super().put(key, value)
            if len(self.d) > 2:
                del self.d[next(iter(self.d))]

    calls = [("size",), ("put", "a", 1), ("put", "b", 2), ("put", "c", 3)]
    assert first_difference(Forgetful, Shelf, calls, 3) is None
    want = [calls[1], calls[2], calls[3], calls[0]]
    assert first_difference(Forgetful, Shelf, calls, 5) == want


def test_a_sequence_goes_on_after_an_error():
    class Offended(Shelf):
        """Does not answer anymore after a wrong question."""

        def get(self, key):
            if key not in self.d:
                self.d = {"hidden": 0}
                raise KeyError(key)
            return self.d[key]

    assert first_difference(Offended, Shelf, CALLS, 3) == [("get", "a"), ("size",)]


def test_a_returned_error_is_a_value():
    class Raises:
        def ask(self):
            raise ValueError("no")

    class Returns:
        def ask(self):
            return ValueError("no")

    assert first_difference(Returns, Raises, [("ask",)], 1) == [("ask",)]
    assert first_difference(Raises, Returns, [("ask",)], 1) == [("ask",)]


def test_each_sequence_begins_with_fresh_objects():
    made = []

    class Counted(Shelf):
        def __init__(self):
            super().__init__()
            made.append(self)

    assert first_difference(Counted, Shelf, CALLS[:2], 3) is None
    assert len(made) == 2 + 4 + 8


def test_a_result_is_compared_before_the_next_call():
    class Growing:
        def __init__(self):
            self.items = []

        def add(self):
            self.items.append(1)
            return self.items

    class Copying(Growing):
        def add(self):
            return list(super().add())

    assert first_difference(Growing, Copying, [("add",)], 4) is None


def test_many_sequences_in_a_short_time():
    began = time.thread_time()
    assert first_difference(Shelf, Shelf, CALLS, 6) is None
    assert time.thread_time() - began < 1.5
