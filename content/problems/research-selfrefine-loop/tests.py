from _load import load_solution

refine = load_solution(__file__).refine


def play(scores, rounds=99, patience=99, silent=()):
    """A writer whose drafts are "0", "1", … with these scores.

    The judge has nothing to say about those in `silent`.
    """
    asked, judged = [], []

    def write(task, draft, criticism):
        asked.append((draft, criticism))
        return str(len(asked) - 1)

    def judge(task, draft):
        assert task == "the task"
        judged.append(draft)
        return scores[int(draft)], None if int(draft) in silent else f"about {draft}"

    result = refine("the task", write, judge, rounds, patience)
    assert judged == [str(i) for i in range(len(asked))], "each draft is judged once"
    return result, asked


def test_the_criticism_goes_back_with_its_draft():
    _, asked = play([1, 2, 3], rounds=3)
    assert asked == [(None, None), ("0", "about 0"), ("1", "about 1")]


def test_nothing_to_say_ends_it_at_once():
    assert play([5], silent=[0])[0] == ("0", 5, 1)


def test_the_rounds_are_a_limit():
    assert play([1, 2, 3, 4, 5], rounds=4)[0] == ("3", 4, 4)


def test_the_best_one_is_returned_and_not_the_last():
    assert play([3, 9, 1, 2], rounds=4)[0] == ("1", 9, 4)


def test_patience_counts_drafts_in_a_row():
    # 5, then two worse ones, then a better one, and after it three that are not better.
    result, asked = play([5, 4, 4, 6, 6, 5, 1, 9], patience=3)
    assert result == ("3", 6, 7) and len(asked) == 7


def test_an_equal_score_is_not_better():
    assert play([7, 7, 7, 7], patience=2)[0] == ("0", 7, 3)


def test_a_silent_judge_ends_it_even_if_the_draft_is_worse():
    assert play([8, 2, 9], silent=[1])[0] == ("0", 8, 2)


def test_scores_can_be_below_zero():
    assert play([-5, -3, -4], rounds=3)[0] == ("1", -3, 3)
