import random
import time
import weakref

from _load import load_solution

Store = load_solution(__file__).Store


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


def new():
    clock = Clock()
    return Store(clock), clock


def test_a_value_without_an_end_stays():
    store, clock = new()
    store.set("a", 1)
    clock.now = 1e9
    assert (
        store.get("a") == 1
        and store.get("b") is None
        and store.get("b", 7) == 7
        and len(store) == 1
    )


def test_a_value_is_gone_when_its_time_is_over():
    store, clock = new()
    clock.now = 100
    store.set("a", 1, seconds=10)
    clock.now = 109.9
    assert store.get("a") == 1
    clock.now = 110
    assert store.get("a", "gone") == "gone" and len(store) == 0


def test_a_new_value_has_a_new_end():
    store, clock = new()
    store.set("a", "old", seconds=10)
    clock.now = 6
    store.set("a", "new", seconds=10)
    clock.now = 12
    assert store.get("a") == "new", (
        "the end of the old value has taken the new one along"
    )
    clock.now = 16
    assert store.get("a") is None


def test_a_new_value_can_end_earlier_or_never():
    store, clock = new()
    store.set("a", 1, seconds=10), store.set("b", 1, seconds=10)
    store.set("a", 2, seconds=3), store.set("b", 2)
    clock.now = 5
    assert (store.get("a"), store.get("b")) == (None, 2)
    clock.now = 50
    assert (store.get("a"), store.get("b"), len(store)) == (None, 2, 1)


def test_a_key_can_come_back_after_its_end():
    store, clock = new()
    store.set("a", 1, seconds=1)
    clock.now = 5
    store.set("a", None, seconds=1)
    assert store.get("a", "gone") is None and len(store) == 1


def test_an_expired_value_is_let_go_without_being_asked_for():
    class Large:
        pass

    for call in (lambda s: s.get("other"), lambda s: s.set("other", 1), len):
        store, clock = new()
        value = Large()
        store.set("a", value, seconds=5)
        watched = weakref.ref(value)
        del value
        clock.now = 4
        call(store)
        assert watched() is not None
        clock.now = 5
        call(store)
        assert watched() is None, "the expired value is still in memory"


def test_it_agrees_with_a_store_that_looks_at_everything():
    rng = random.Random(3)
    store, clock = new()
    plain = {}
    for _ in range(4000):
        clock.now += rng.randrange(3)
        key = rng.choice("abcdefgh")
        if rng.random() < 0.5:
            seconds = rng.choice([None, 1, 2, 5, 20])
            store.set(key, clock.now, seconds)
            plain[key] = (
                clock.now,
                float("inf") if seconds is None else clock.now + seconds,
            )
        plain = {k: (v, end) for k, (v, end) in plain.items() if end > clock.now}
        assert store.get(key) == plain.get(key, (None,))[0] and len(store) == len(plain)


def test_many_living_values_do_not_slow_it_down():
    store, _ = new()
    for n in range(20_000):
        store.set(str(n), n, seconds=1000 + n)
    began = time.thread_time()
    assert all(store.get(str(n)) == n for n in range(3000))
    assert time.thread_time() - began < 0.5, "does every call look at all values?"
