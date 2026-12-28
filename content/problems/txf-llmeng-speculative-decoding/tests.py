from solution import generate, lookup_draft


def round_and_round(tokens):
    """A model whose next token depends on the last three.

    After a while it repeats itself.
    """
    return [
        (3 * tokens[i] + 5 * tokens[max(i - 1, 0)] + tokens[max(i - 2, 0)] + 1) % 7
        for i in range(len(tokens))
    ]


def alone(model, prompt, new):
    text = list(prompt)
    for _ in range(new):
        text.append(model(text)[-1])
    return text


def test_the_draft_is_what_followed_the_key():
    assert lookup_draft(["x", "a", "b", "c", "d", "a", "b"], 2, 3) == ["c", "d", "a"]


def test_of_several_places_the_latest_one_counts():
    assert lookup_draft([1, 9, 1, 8, 1, 7, 1], 1, 1) == [7]


def test_the_end_itself_is_no_earlier_place():
    assert lookup_draft([4, 5, 6], 1, 3) == []
    assert lookup_draft([4, 5, 6], 3, 3) == []
    assert lookup_draft([4], 2, 3) == []


def test_the_earlier_place_may_overlap_with_the_end():
    assert lookup_draft(["a", "a", "a"], 2, 5) == ["a"]


def test_the_text_is_the_one_that_the_model_writes_alone():
    for prompt in ([1], [2, 3], [5, 0, 6, 1, 1]):
        for n in (1, 2, 3):
            for most in (1, 4, 9):
                text, _ = generate(round_and_round, prompt, 60, n, most)
                assert text == alone(round_and_round, prompt, 60)


def test_exactly_as_many_new_tokens_as_asked_for():
    copy = lambda tokens: [tokens[0]] * len(tokens)
    assert generate(copy, [3], 0, 1, 4) == ([3], 0)
    text, _ = generate(copy, [3], 7, 1, 4)
    assert text == [3] * 8


def test_a_good_draft_saves_runs():
    # One token in the first run, then five in each.
    count = lambda tokens: [(t + 1) % 5 for t in tokens]
    text, runs = generate(count, [0, 1, 2, 3, 4, 0], 30, 2, 4)
    assert text == [i % 5 for i in range(5)] + [i % 5 for i in range(31)]
    assert runs <= 7


def test_without_a_draft_every_token_takes_a_run():
    up = lambda tokens: [t + 1 for t in tokens]
    assert generate(up, [0], 12, 1, 5) == (list(range(13)), 12)


def test_a_wrong_token_ends_the_draft_there():
    # After 1 2 the draft is 3 4, but the model wants 3 5 here.
    answer = [1, 2, 3, 4, 1, 2, 3, 5]
    model = lambda tokens: [
        answer[i + 1] if i + 1 < len(answer) else 0 for i in range(len(tokens))
    ]
    text, runs = generate(model, answer[:6], 2, 2, 2)
    assert text == answer
    assert runs == 1


def test_the_prompt_is_not_changed():
    prompt = [1, 2, 1]
    generate(round_and_round, prompt, 5, 1, 2)
    assert prompt == [1, 2, 1]
