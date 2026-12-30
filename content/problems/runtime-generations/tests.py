import random

from _load import load_solution

mod = load_solution(__file__)
Heap, Ref, evacuate = mod.Heap, mod.Ref, mod.evacuate


def a(at):
    return Ref("a", at)


def b(at):
    return Ref("b", at)


def test_evacuate_copies_only_what_is_reached():
    spaces = {"a": [1, 7, 2, 8, 9, 0], "b": [5, 5]}
    assert evacuate("a", "b", [a(2), 3], spaces) == [b(2), 3]
    assert spaces["b"] == [5, 5, 2, 8, 9]
    assert evacuate("a", "c", [], {"a": [1, 7], "c": []}) == []


def test_evacuate_follows_fields_in_the_order_of_the_copies():
    spaces = {"a": [1, 10, 2, a(8), a(5), 2, 50, a(0), 1, 80], "b": []}
    assert evacuate("a", "b", [a(2)], spaces) == [b(0)]
    assert spaces["b"] == [2, b(3), b(5), 1, 80, 2, 50, b(8), 1, 10]


def test_an_object_that_is_reached_twice_is_copied_once():
    spaces = {"a": [2, a(3), a(3), 1, a(0)], "b": []}
    assert evacuate("a", "b", [a(3), a(0), a(3)], spaces) == [b(0), b(2), b(0)]
    assert spaces["b"] == [1, b(2), 2, b(0), b(0)]


def test_refs_to_other_spaces_stay_as_they_are():
    other = Ref("c", 77)
    spaces = {"a": [2, other, a(0)], "b": [1, a(0)]}
    assert evacuate("a", "b", [other, a(0)], spaces) == [other, b(2)]
    assert spaces["b"] == [1, a(0), 2, other, b(2)]


def test_a_new_object_is_young_and_can_be_changed():
    heap = Heap(100)
    first = heap.new([1, 2])
    second = heap.new([first, 5])
    empty = heap.new([])
    assert [heap.get(second, 1), heap.get(heap.get(second, 0), 1)] == [5, 2]
    heap.set(first, 0, empty)
    assert heap.get(first, 0) == empty
    assert heap.spaces["old"] == [] and len(heap.spaces["young"]) == 7


def test_a_minor_collection_moves_what_the_roots_reach():
    heap = Heap(100)
    lost, kept = heap.new([1]), heap.new([2])
    heap.roots = [7, heap.new([kept, 3]), kept]
    assert lost != kept
    heap.minor()
    assert heap.spaces["young"] == [] and len(heap.spaces["old"]) == heap.copied == 5
    number, pair, single = heap.roots
    assert number == 7 and heap.get(pair, 0) == single and heap.get(single, 0) == 2


def test_new_collects_when_the_space_is_full():
    heap = Heap(6)
    heap.roots = [heap.new([1, 1])]
    heap.new([2, 2])
    assert heap.copied == 0
    last = heap.new([3])
    assert heap.copied == 3 and heap.spaces["young"] == [1, 3]
    assert heap.get(last, 0) == 3 and heap.get(heap.roots[0], 0) == 1


def test_the_number_of_fields_takes_a_word_too():
    heap = Heap(5)
    heap.roots = [heap.new([1, 1])]
    heap.new([2, 2])
    assert heap.copied == 3 and heap.spaces["young"] == [2, 2, 2]


def test_the_fields_of_a_new_object_survive_its_own_collection():
    heap = Heap(6)
    child = heap.new([42, 43])
    parent = heap.new([child, child])
    parent = heap.new([parent, child, 9])
    assert heap.get(heap.get(parent, 1), 0) == 42
    assert heap.get(heap.get(heap.get(parent, 0), 1), 1) == 43
    assert heap.copied == 6


def test_a_young_object_known_only_to_an_old_one_survives():
    heap = Heap(20)
    heap.roots = [heap.new([0, 0])]
    heap.minor()
    old = heap.roots[0]
    heap.set(old, 1, heap.new([heap.new([5])]))
    heap.set(old, 0, heap.get(old, 1))
    heap.minor()
    assert heap.get(heap.get(heap.get(old, 1), 0), 0) == 5
    assert heap.get(old, 0) == heap.get(old, 1)
    heap.minor()
    assert heap.copied == 3 + 4


def test_a_field_that_was_written_again_is_read_as_it_is_now():
    heap = Heap(20)
    heap.roots = [heap.new([0])]
    heap.minor()
    old = heap.roots[0]
    heap.set(old, 0, heap.new([5]))
    heap.set(old, 0, 8)
    heap.minor()
    assert heap.get(old, 0) == 8 and heap.copied == 2


def test_the_old_space_is_not_read_by_a_minor_collection():
    class Watched(list):
        reads = 0

        def __getitem__(self, i):
            self.reads += (
                len(range(*i.indices(len(self)))) if isinstance(i, slice) else 1
            )
            return super().__getitem__(i)

        def __iter__(self):
            self.reads += len(self)
            return super().__iter__()

    heap = Heap(100)
    heap.roots = [0]
    for i in range(3000):
        heap.roots[0] = heap.new([i, heap.roots[0]])
    heap.minor()
    heap.spaces["old"] = old = Watched(heap.spaces["old"])
    heap.roots.append(heap.new([1, 2]))
    heap.minor()
    assert old.reads < 60 and len(heap.spaces["old"]) == 9003


def test_a_major_collection_leaves_only_what_is_in_use():
    heap = Heap(10)
    heap.roots = [heap.new([i]) for i in range(3)]
    heap.minor()
    heap.set(heap.roots[2], 0, heap.roots[2])
    heap.roots = [heap.roots[2], heap.new([heap.roots[1], 6]), 4]
    heap.major()
    assert heap.spaces["young"] == [] and len(heap.spaces["old"]) == 7
    circle, pair, number = heap.roots
    assert heap.get(circle, 0) == circle and number == 4
    assert heap.get(heap.get(pair, 0), 0) == 1 and heap.get(pair, 1) == 6
    assert heap.get(heap.new([circle]), 0) == circle


def test_a_long_list_and_random_changes_agree_with_python_objects():
    rng = random.Random(3)
    heap, real = Heap(40), [0] * 6
    heap.roots = [0] * 6
    for step in range(4000):
        i, j, k = rng.randrange(6), rng.randrange(6), rng.randrange(2)
        what = rng.random()
        if what < 0.5:
            heap.roots[i] = heap.new([heap.roots[j], step])
            real[i] = [real[j], step]
        elif what < 0.9 and isinstance(real[i], list):
            heap.set(heap.roots[i], k, heap.roots[j])
            real[i][k] = real[j]
        elif what > 0.995:
            heap.major()
        x, y = heap.roots[j], real[j]
        for _ in range(5):
            assert isinstance(x, Ref) == isinstance(y, list)
            if not isinstance(y, list):
                assert x == y
                break
            k = rng.randrange(2)
            x, y = heap.get(x, k), y[k]


def test_a_hundred_thousand_nodes_survive_without_recursion():
    heap = Heap(1000)
    heap.roots = [0]
    for i in range(100_000):
        heap.roots[0] = heap.new([i, heap.roots[0]])
    heap.major()
    assert len(heap.spaces["old"]) == 300_000
    node, length = heap.roots[0], 0
    while node:
        node, length = heap.get(node, 1), length + 1
    assert length == 100_000
