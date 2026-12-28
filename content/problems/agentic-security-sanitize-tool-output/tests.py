import random

from _load import load_solution

sanitize_tool_output = load_solution(__file__).sanitize_tool_output

X = "[REDACTED]"


def test_a_text_without_secrets():
    assert (
        sanitize_tool_output("the weather is sunny", ["password", "rain"])
        == "the weather is sunny"
    )
    assert sanitize_tool_output("nothing to hide", []) == "nothing to hide"
    assert sanitize_tool_output("", ["a"]) == ""


def test_a_secret_at_the_start_in_the_middle_and_at_the_end():
    assert sanitize_tool_output("key=sk-12 is on", ["sk-12"]) == f"key={X} is on"
    assert sanitize_tool_output("sk-12 is on", ["sk-12"]) == f"{X} is on"
    assert sanitize_tool_output("key=sk-12", ["sk-12"]) == f"key={X}"


def test_every_occurrence_of_every_secret():
    got = sanitize_tool_output("ana, bob, ana and eve", ["bob", "ana"])
    assert got == f"{X}, {X}, {X} and eve"


def test_a_secret_inside_another_one():
    for secrets in (["ana", "ana-7431"], ["ana-7431", "ana"]):
        assert sanitize_tool_output("ana: ana-7431.", secrets) == f"{X}: {X}."


def test_secrets_that_overlap():
    for secrets in (["abc", "bcd"], ["bcd", "abc"]):
        assert sanitize_tool_output("-abcd-", secrets) == f"-{X}-"


def test_a_secret_that_overlaps_itself():
    assert sanitize_tool_output("xababax", ["aba"]) == f"x{X}x"
    assert sanitize_tool_output("aaa b", ["aa"]) == f"{X} b"


def test_secrets_that_touch_become_one_stretch():
    assert sanitize_tool_output("<onetwo>", ["one", "two"]) == f"<{X}>"
    assert sanitize_tool_output("<oneone>", ["one"]) == f"<{X}>"


def test_the_marker_is_not_searched():
    assert (
        sanitize_tool_output("key 77 of ED", ["77", "ED", "RED", "["])
        == f"key {X} of {X}"
    )


def test_signs_with_a_meaning_elsewhere():
    assert (
        sanitize_tool_output("a.c abc (x*) \\1", ["a.c", "(x*)"]) == f"{X} abc {X} \\1"
    )


def test_upper_and_lower_case_differ():
    assert sanitize_tool_output("Ana ana", ["ana"]) == f"Ana {X}"


def test_an_empty_secret_is_ignored():
    assert sanitize_tool_output("abc", ["", "b"]) == f"a{X}c"


def test_line_breaks_and_other_alphabets():
    assert (
        sanitize_tool_output("naïve\nkey: ключ\n", ["ключ", "e\nk"])
        == f"naïv{X}ey: {X}\n"
    )


def test_random_texts_against_the_definition():
    rng = random.Random(0)
    for _ in range(300):
        text = "".join(rng.choices("abc", k=12))
        secrets = ["".join(rng.choices("abc", k=rng.randint(1, 4))) for _ in range(3)]
        marked = set()
        for s in secrets:
            for i in range(len(text) - len(s) + 1):
                if text[i : i + len(s)] == s:
                    marked |= set(range(i, i + len(s)))
        want = "".join("#" if i in marked else c for i, c in enumerate(text))
        while "##" in want:
            want = want.replace("##", "#")
        assert sanitize_tool_output(text, secrets) == want.replace("#", X)


def test_the_list_of_secrets_stays_as_it_was():
    secrets = ["b", "", "aa"]
    sanitize_tool_output("aab", secrets)
    assert secrets == ["b", "", "aa"]
