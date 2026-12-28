import copy
import math

from _load import load_solution

_module = load_solution(__file__)
cosine, memory_scores = _module.cosine, _module.memory_scores
top_memories, recall = _module.top_memories, _module.recall

FRESH, IMPORTANT, SIMILAR = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


def _memory(embedding=(1.0,), importance=5, last_access=0.0):
    return {
        "embedding": list(embedding),
        "importance": importance,
        "last_access": last_access,
    }


def test_the_cosine_by_hand():
    assert math.isclose(cosine([3.0, 4.0], [2.0, 0.0]), 0.6)
    assert math.isclose(cosine([1.0, 2.0], [-2.0, -4.0]), -1)
    assert cosine([1.0, 0.0], [0.0, 5.0]) == 0


def test_the_cosine_without_a_direction():
    assert cosine([0.0, 0.0], [1.0, 2.0]) == 0 and cosine([1.0, 2.0], [0.0, 0.0]) == 0


def test_a_whole_score_by_hand():
    # 2 * 1/2^3 + 3 * 4/10 + 5 * 0.6 = 0.25 + 1.2 + 3.
    got = memory_scores(
        [_memory([3.0, 4.0], 4, 7.0)], [1.0, 0.0], 10.0, 0.5, (2.0, 3.0, 5.0)
    )
    assert isinstance(got, list) and math.isclose(got[0], 4.45)


def test_each_weight_belongs_to_its_signal():
    memories = [_memory([3.0, 4.0], 4, 8.0)]
    args = memories, [1.0, 0.0], 10.0, 0.5
    assert math.isclose(memory_scores(*args, FRESH)[0], 0.25)
    assert math.isclose(memory_scores(*args, IMPORTANT)[0], 0.4)
    assert math.isclose(memory_scores(*args, SIMILAR)[0], 0.6)


def test_fresh_memories_win_by_freshness():
    memories = [_memory(last_access=t) for t in (3.0, 9.0, 1.0)]
    assert top_memories(memories, [1.0], 10.0, 3, 0.9, FRESH) == [1, 0, 2]


def test_the_best_one_comes_first():
    memories = [_memory(importance=i) for i in (3, 9, 1, 7)]
    assert top_memories(memories, [1.0], 0.0, 2, 0.9, IMPORTANT) == [1, 3]


def test_equal_scores_keep_the_order():
    memories = [_memory(importance=i) for i in (5, 2, 5, 9, 5)]
    assert top_memories(memories, [1.0], 0.0, 4, 0.9, IMPORTANT) == [3, 0, 2, 4]


def test_few_memories_and_none():
    assert top_memories([_memory()], [1.0], 0.0, 5, 0.9, (1.0, 1.0, 1.0)) == [0]
    assert top_memories([], [1.0], 0.0, 5, 0.9, (1.0, 1.0, 1.0)) == []
    assert recall([], [1.0], 0.0, 5, 0.9, (1.0, 1.0, 1.0)) == []


def test_looking_changes_nothing():
    memories = [_memory(importance=i) for i in (3, 9)]
    keep = copy.deepcopy(memories)
    memory_scores(memories, [1.0], 5.0, 0.9, FRESH)
    top_memories(memories, [1.0], 5.0, 1, 0.9, IMPORTANT)
    assert memories == keep


def test_recalling_refreshes_the_chosen_ones_only():
    memories = [_memory(importance=i, last_access=1.0) for i in (3, 9, 6)]
    assert recall(memories, [1.0], 7.0, 2, 0.9, IMPORTANT) == [1, 2]
    assert [m["last_access"] for m in memories] == [1.0, 7.0, 7.0]
    assert [m["importance"] for m in memories] == [3, 9, 6]


def test_what_is_recalled_stays_ahead():
    # Both are equally old. The second fits better once,
    # and is then fresher for a question that fits none.
    memories = [_memory([1.0, 0.0, 0.0]), _memory([0.0, 1.0, 0.0])]
    recall(memories, [0.0, 1.0, 0.0], 50.0, 1, 0.9, (1.0, 1.0, 1.0))
    assert top_memories(memories, [0.0, 0.0, 1.0], 51.0, 2, 0.9, (1.0, 1.0, 1.0)) == [
        1,
        0,
    ]
