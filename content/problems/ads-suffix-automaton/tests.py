import random
import time

from _load import load_solution

mod = load_solution(__file__)
classes, Automaton = mod.classes, mod.Automaton


def texts(count, letters, longest):
    rng = random.Random(5)
    return [
        "".join(rng.choices(letters, k=rng.randint(1, longest))) for _ in range(count)
    ]


def substrings(text):
    return {text[i:j] for i in range(len(text)) for j in range(i + 1, len(text) + 1)}


def test_classes_of_a_short_text_by_hand():
    assert classes("abb") == {
        (1,): ["a"],
        (2,): ["ab"],
        (3,): ["bb", "abb"],
        (2, 3): ["b"],
    }
    assert list(classes("abb")) == [(1,), (2,), (3,), (2, 3)]
    assert classes("aaa") == {(1, 2, 3): ["a"], (2, 3): ["aa"], (3,): ["aaa"]}
    assert classes("") == {}


def test_every_class_has_suffixes_without_a_gap():
    for text in texts(20, "ab", 14):
        found = classes(text)
        assert sorted(w for words in found.values() for w in words) == sorted(
            substrings(text)
        )
        for words in found.values():
            assert [len(w) for w in words] == list(
                range(len(words[0]), len(words[-1]) + 1)
            )
            assert all(words[-1].endswith(w) for w in words)


def test_the_walks_are_exactly_the_substrings():
    for text in ["", "a", "abcbc", *texts(20, "ab", 12)]:
        automaton, found = Automaton(text), []
        work = [(0, "")]
        while work:
            state, word = work.pop()
            found.append(word)
            work += [(there, word + c) for c, there in automaton.next[state].items()]
        assert sorted(found) == sorted(substrings(text) | {""})


def test_there_is_one_state_for_each_class_and_the_root():
    for text in [*texts(30, "ab", 14), *texts(10, "abc", 16)]:
        automaton = Automaton(text)
        found = classes(text)
        assert len(automaton.length) == len(automaton.link) == len(automaton.next)
        assert len(automaton.length) == len(found) + 1
        lengths = sorted(len(words[-1]) for words in found.values())
        assert sorted(automaton.length) == [0, *lengths]


def test_links_lead_to_the_suffix_with_more_ends():
    for text in texts(30, "ab", 14):
        automaton, found = Automaton(text), classes(text)
        assert automaton.link[0] == -1
        for words in found.values():
            state = 0
            for letter in words[-1]:
                state = automaton.next[state][letter]
            parent = automaton.link[state]
            assert automaton.length[parent] == len(words[0]) - 1
            suffix, there = words[0][1:], 0
            for letter in suffix:
                there = automaton.next[there][letter]
            assert parent == there


def test_count_finds_overlapping_occurrences():
    automaton = Automaton("aaaaab")
    assert [automaton.count("a" * n) for n in range(1, 7)] == [5, 4, 3, 2, 1, 0]
    assert (
        automaton.count("ab") == 1
        and automaton.count("ba") == automaton.count("x") == 0
    )
    for text in texts(20, "ab", 40):
        automaton = Automaton(text)
        for word in texts(20, "ab", 5):
            right = sum(text.startswith(word, i) for i in range(len(text)))
            assert automaton.count(word) == right


def test_distinct_counts_every_substring_once():
    assert Automaton("").distinct() == 0
    assert Automaton("abcde").distinct() == 15
    assert Automaton("a" * 1000).distinct() == 1000
    for text in texts(20, "abc", 40):
        assert Automaton(text).distinct() == len(substrings(text))


def test_the_longest_common_substring_that_ends_first():
    assert Automaton("abc").longest_common("xyz") == ""
    assert Automaton("abcxdef").longest_common("zdefabc") == "def"
    assert Automaton("abab").longest_common("") == ""
    for a, b in zip(texts(80, "ab", 30), reversed(texts(80, "ab", 30))):
        common = substrings(a) & substrings(b)
        longest = max(map(len, common), default=0)
        best = min((w for w in common if len(w) == longest), key=b.find, default="")
        assert Automaton(a).longest_common(b) == best


def test_the_greatest_numbers_of_states_and_transitions():
    for n in (3, 10, 200):
        assert len(Automaton("a" + "b" * (n - 1)).length) == 2 * n - 1
        transitions = sum(map(len, Automaton("a" + "b" * (n - 2) + "c").next))
        assert transitions == 3 * n - 4


def test_fifty_thousand_letters_take_linear_time():
    begin = time.thread_time()
    text = "ab" * 12_500 + "b" * 25_000
    automaton = Automaton(text)
    assert automaton.count("ab" * 12_000) == 501
    assert len(automaton.longest_common("b" * 20_000 + "ab" * 100)) == 20_000
    assert time.thread_time() - begin < 2
