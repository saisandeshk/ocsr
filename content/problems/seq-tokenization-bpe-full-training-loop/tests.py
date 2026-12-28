from _load import load_solution

_module = load_solution(__file__)
train_bpe, apply_merges = _module.train_bpe, _module.apply_merges

HUGS = (
    [list("hug")] * 10
    + [list("pug")] * 5
    + [list("pun")] * 12
    + [list("bun")] * 4
    + [list("hugs")] * 5
)


def test_the_merges_of_a_well_known_example():
    # From the course of Hugging Face: ug 20 times, un 16, h + ug 15.
    corpus, merges = train_bpe(HUGS, 3)
    assert merges == [("u", "g"), ("u", "n"), ("h", "ug")]
    assert corpus[0] == ["hug"]
    assert corpus[-1] == ["hug", "s"]
    assert corpus[10] == ["p", "ug"]


def test_a_later_merge_uses_what_an_earlier_one_has_made():
    _, merges = train_bpe([list("abc")] * 2 + [list("ab")], 2)
    assert merges == [("a", "b"), ("ab", "c")]


def test_no_merges_leave_the_corpus():
    assert train_bpe([["a", "b"]], 0) == ([["a", "b"]], [])


def test_it_ends_when_every_word_is_one_piece():
    corpus, merges = train_bpe([list("abc"), ["x"], []], 100)
    assert corpus == [["abc"], ["x"], []]
    assert len(merges) == 2


def test_a_new_word_is_cut_with_the_merges():
    _, merges = train_bpe(HUGS, 3)
    assert apply_merges(list("bug"), merges) == ["b", "ug"]
    assert apply_merges(list("thugs"), merges) == ["t", "hug", "s"]
    assert apply_merges(list("mat"), merges) == ["m", "a", "t"]


def test_the_order_of_the_merges_decides():
    assert apply_merges(list("abc"), [("a", "b"), ("b", "c")]) == ["ab", "c"]
    assert apply_merges(list("abc"), [("b", "c"), ("a", "b")]) == ["a", "bc"]
    assert apply_merges(list("low"), [("lo", "w"), ("l", "o")]) == ["lo", "w"]


def test_a_word_from_the_training_is_cut_as_it_was_there():
    words = [list(w) for w in ("banana", "bandana", "cabana", "anna", "ban")]
    corpus, merges = train_bpe(words, 5)
    assert [apply_merges(w, merges) for w in words] == corpus


def test_what_was_passed_in_stays():
    corpus, word = [["a", "b"], ["a", "b"]], ["a", "b"]
    _, merges = train_bpe(corpus, 1)
    apply_merges(word, merges)
    assert corpus == [["a", "b"], ["a", "b"]]
    assert word == ["a", "b"]
