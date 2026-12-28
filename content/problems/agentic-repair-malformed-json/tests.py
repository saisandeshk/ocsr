import json
import random

from _load import load_solution

complete = load_solution(__file__).complete


def test_a_whole_text_is_read_as_it_is():
    for text in ('{"a": [1, 2.5, null], "b": {}}', "[]", '["x"] ', '{"k": "v"}'):
        assert complete(text) == json.loads(text)


def test_open_lists_and_objects_are_closed():
    assert complete("[1, [2, 3], [4, ") == [1, [2, 3], [4]] and complete(
        '{"a": {"b": ['
    ) == {"a": {"b": []}}
    assert complete("{") == {} and complete("[") == [] and complete("") is None


def test_an_open_text_keeps_what_it_has():
    assert (
        complete('["he') == ["he"]
        and complete('{"a": "') == {"a": ""}
        and complete('["a, ]b') == ["a, ]b"]
    )


def test_a_key_without_a_value_is_left_out():
    for end in ('"b', '"b"', '"b" ', '"b":', '"b" : '):
        assert complete('{"a": 1, ' + end) == {"a": 1}
    assert complete('{"a') == {}


def test_what_may_be_unfinished_waits():
    assert (
        complete("[1, 23") == [1]
        and complete("[1, 23 ") == [1, 23]
        and complete("[tru") == []
        and complete("[true,") == [True]
    )
    assert (
        complete('{"a": 5') == {}
        and complete('{"a": -') == {}
        and complete('{"a": 5}') == {"a": 5}
    )


def test_quotes_and_backslashes_inside_of_a_text():
    assert complete(r'["say \"hi\"", "x\\') == ['say "hi"', "x\\"]
    assert complete(r'["a\\"') == ["a\\"] and complete(r'["a\"b') == ['a"b']


def test_an_unfinished_sign_is_cut_off():
    assert (
        complete('["a\\') == ["a"]
        and complete('["a\\u00e') == ["a"]
        and complete('["a\\u00e9') == ["aé"]
    )
    assert complete('["a\\\\\\') == ["a\\"] and complete('["\\u') == [""]


def grows(old, new):
    """Whether what was known before is still there."""
    if isinstance(old, dict):
        return isinstance(new, dict) and all(
            k in new and grows(v, new[k]) for k, v in old.items()
        )
    if isinstance(old, list):
        return (
            isinstance(new, list)
            and len(new) >= len(old)
            and all(grows(a, b) for a, b in zip(old, new))
        )
    return (
        new.startswith(old)
        if isinstance(old, str) and isinstance(new, str)
        else old == new
    )


def test_what_is_known_only_grows():
    def some(rng, depth):
        kind = rng.randint(0, 6 if depth else 3)
        if kind < 2:
            return "".join(
                rng.choice('ab"\\\n[{,:}]é') for _ in range(rng.randint(0, 6))
            )
        if kind < 4:
            return rng.choice([True, False, None, 0, -12.5, 370])
        if kind < 6:
            return [some(rng, depth - 1) for _ in range(rng.randint(0, 4))]
        return {
            f"k{i}" + rng.choice(["", '"', "\\"]): some(rng, depth - 1)
            for i in range(rng.randint(0, 4))
        }

    rng = random.Random(0)
    for _ in range(150):
        value = [some(rng, 3)] if rng.random() < 0.5 else {"top": some(rng, 3)}
        text = json.dumps(
            value, indent=rng.choice([None, 1]), ensure_ascii=rng.random() < 0.5
        )
        known = None
        for cut in range(1, len(text) + 1):
            now = complete(text[:cut])
            assert known is None or grows(known, now), text[:cut]
            known = now
        assert known == value
