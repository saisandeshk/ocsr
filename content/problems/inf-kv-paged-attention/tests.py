import random

from _load import load_solution

paged_attention_allocate = load_solution(__file__).paged_attention_allocate


def _run(block_size, total_blocks, events):
    got = paged_attention_allocate(block_size, total_blocks, events)
    assert set(got) == {"block_tables", "free_blocks_remaining", "out_of_memory_at_event"}
    return got["block_tables"], got["free_blocks_remaining"], got["out_of_memory_at_event"]


def _append(name, n=1):
    return [("append", name)] * n


def test_a_block_is_taken_only_when_a_word_needs_it():
    want = {0: {}, 1: {"a": [0]}, 3: {"a": [0]}, 4: {"a": [0, 1]}, 6: {"a": [0, 1]}, 7: {"a": [0, 1, 2]}}
    for n, tables in want.items():
        assert _run(3, 5, _append("a", n)) == (tables, 5 - len(tables.get("a", [])), None)


def test_two_sequences_mix_their_blocks():
    assert _run(2, 4, _append("a", 2) + _append("b") + _append("a")) == ({"a": [0, 2], "b": [1]}, 1, None)


def test_freed_blocks_are_used_again_from_the_lowest():
    events = _append("a", 2) + _append("b", 2) + _append("c") + [("free", "b"), ("free", "a")] + _append("d", 2)
    assert _run(1, 6, events[:5]) == ({"a": [0, 1], "b": [2, 3], "c": [4]}, 1, None)
    assert _run(1, 6, events) == ({"c": [4], "d": [0, 1]}, 3, None)


def test_a_name_that_ended_can_start_again():
    assert _run(2, 3, _append("a", 3) + [("free", "a")] + _append("a")) == ({"a": [0]}, 2, None)
    assert _run(2, 3, [("free", "nobody")]) == ({}, 3, None)


def test_running_out_of_memory():
    assert _run(2, 1, _append("a", 5)) == ({"a": [0]}, 0, 2)


def test_the_event_that_failed_changes_nothing():
    # c never got a block, so it does not exist, and nothing after it is handled.
    events = _append("a") + _append("b") + _append("c") + [("free", "a")]
    assert _run(4, 2, events) == ({"a": [0], "b": [1]}, 0, 2)


def test_a_fork_takes_no_block():
    assert _run(4, 3, _append("a", 6) + [("fork", ("a", "b"))]) == ({"a": [0, 1], "b": [0, 1]}, 1, None)


def test_writing_into_a_shared_block_copies_it():
    events = _append("a", 6) + [("fork", ("a", "b"))]
    assert _run(4, 5, events + _append("b")) == ({"a": [0, 1], "b": [0, 2]}, 2, None)
    assert _run(4, 5, events + _append("a")) == ({"a": [0, 2], "b": [0, 1]}, 2, None)


def test_only_the_first_write_copies():
    # After b has its own block, a is alone in block 1 and may go on writing there.
    events = _append("a", 6) + [("fork", ("a", "b"))] + _append("b", 2) + _append("a", 2)
    assert _run(4, 5, events) == ({"a": [0, 1], "b": [0, 2]}, 2, None)


def test_a_full_block_is_never_copied():
    events = _append("a", 4) + [("fork", ("a", "b"))] + _append("b") + _append("a")
    assert _run(4, 5, events) == ({"a": [0, 2], "b": [0, 1]}, 2, None)


def test_a_shared_block_lives_as_long_as_one_owner():
    events = _append("a", 3) + [("fork", ("a", "b")), ("fork", ("a", "c")), ("free", "a")]
    assert _run(2, 4, events) == ({"b": [0, 1], "c": [0, 1]}, 2, None)
    assert _run(2, 4, events + [("free", "b")]) == ({"c": [0, 1]}, 2, None)
    assert _run(2, 4, events + [("free", "b"), ("free", "c")]) == ({}, 4, None)


def test_a_copy_needs_memory_too():
    events = _append("a") + [("fork", ("a", "b"))] + _append("b")
    assert _run(4, 1, events) == ({"a": [0], "b": [0]}, 0, 2)
    # Alone in its block again, b can write.
    assert _run(4, 1, events[:2] + [("free", "a")] + _append("b")) == ({"b": [0]}, 0, None)


def test_a_long_random_day_loses_no_block():
    rng = random.Random(0)
    events, names, lengths = [], [], {}
    for step in range(3000):
        kind = rng.random()
        if kind < 0.8 or not names:
            name = rng.choice(names) if names and rng.random() < 0.95 else f"s{step}"
            events.append(("append", name))
            lengths[name] = lengths.get(name, 0) + 1
        elif kind < 0.9:
            name = rng.choice(names)
            events.append(("fork", (name, f"s{step}")))
            lengths[f"s{step}"] = lengths[name]
        else:
            name = rng.choice(names)
            events.append(("free", name))
            del lengths[name]
        names = list(lengths)
    tables, free, failed = _run(4, 5000, events)
    assert failed is None and {name: len(table) for name, table in tables.items()} == {
        name: -(-n // 4) for name, n in lengths.items()
    }
    used = {block for table in tables.values() for block in table}
    assert free == 5000 - len(used)
