from _load import load_solution

HashTable = load_solution(__file__).HashTable


class Key:
    """A key with a hash of our choice that counts how often it is compared."""

    compared = 0

    def __init__(self, name, number):
        self.name, self.number = name, number

    def __hash__(self):
        return self.number

    def __eq__(self, other):
        Key.compared += 1
        return isinstance(other, Key) and self.name == other.name


def filled(keys, capacity=8):
    table = HashTable(capacity)
    for key in keys:
        table.put(key, f"value of {key}")
    return table


def test_what_was_put_in_comes_out():
    table = filled(["tea", "salt", (1, 2)])
    assert (
        table.get("salt") == "value of salt" and table.get((1, 2)) == "value of (1, 2)"
    )


def test_a_missing_key_gives_the_default():
    table = filled([1, 2])
    assert table.get(99) is None and table.get(99, "nothing") == "nothing"


def test_a_second_put_replaces_the_value():
    table = HashTable()
    table.put("a", 1)
    table.put("a", 2)
    assert table.get("a") == 2 and len(table) == 1


def test_a_value_may_be_none_or_zero():
    table = HashTable()
    table.put("a", None)
    table.put("b", 0)
    assert table.get("a", "missing") is None and table.get("b", "missing") == 0


def test_keys_that_share_a_bucket_stay_apart():
    table = filled([3, 11, 19])
    assert [len(b) for b in table.buckets] == [0, 0, 0, 3, 0, 0, 0, 0]
    table.put(11, "new")
    assert [table.get(k) for k in (3, 11, 19, 27)] == [
        "value of 3",
        "new",
        "value of 19",
        None,
    ]


def test_keys_with_the_same_hash_stay_apart():
    a, b = Key("a", 5), Key("b", 5)
    table = HashTable()
    table.put(a, 1)
    assert table.get(b) is None
    table.put(b, 2)
    assert (table.get(Key("a", 5)), table.get(Key("b", 5)), len(table)) == (1, 2, 2)


def test_it_grows_when_there_are_more_keys_than_buckets():
    table = filled(range(4), capacity=4)
    assert table.capacity == 4 and len(table.buckets) == 4
    table.put(4, "one more")
    assert table.capacity == 8 and len(table.buckets) == 8 and len(table) == 5


def test_replacing_a_value_does_not_make_it_grow():
    table = filled(range(4), capacity=4)
    for _ in range(10):
        table.put(2, "again")
    assert table.capacity == 4 and len(table) == 4


def test_every_pair_is_in_its_bucket_after_growing():
    keys = [k * 7 - 300 for k in range(100)]
    table = filled(keys, capacity=1)
    assert table.capacity == 128
    for number, bucket in enumerate(table.buckets):
        assert all(hash(key) % 128 == number for key, _ in bucket)
    assert sorted(key for bucket in table.buckets for key, _ in bucket) == keys


def test_a_look_meets_only_a_few_other_keys():
    table = HashTable()
    for n in range(2000):
        table.put(Key(str(n), n * 31), n)
    Key.compared = 0
    assert all(table.get(Key(str(n), n * 31)) == n for n in range(2000))
    assert Key.compared < 5000, "how many buckets does get() search?"
