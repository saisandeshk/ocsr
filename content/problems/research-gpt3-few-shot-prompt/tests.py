from _load import load_solution

_module = load_solution(__file__)
build_few_shot_prompt, read_answer = _module.build_few_shot_prompt, _module.read_answer


def test_without_examples_only_the_query():
    assert build_few_shot_prompt([], "cat") == "cat =>"


def test_one_example_and_the_query():
    assert (
        build_few_shot_prompt([("dog", "chien")], "cat", sep=" | ")
        == "dog => chien | cat =>"
    )


def test_the_examples_keep_their_order():
    assert (
        build_few_shot_prompt([("b", "2"), ("a", "1"), ("c", "3")], "d", sep=";")
        == "b => 2;a => 1;c => 3;d =>"
    )


def test_a_blank_line_is_the_usual_separator():
    assert build_few_shot_prompt([("a", "1")], "b") == "a => 1\n\nb =>"


def test_the_answer_ends_at_the_first_separator():
    assert read_answer(" 4\n\n3 + 3 => 6\n\n5 + 1 => 6") == "4"
    assert read_answer(" 4; 5 => 6; 7", sep=";") == "4"


def test_an_answer_without_a_separator_is_whole():
    assert read_answer(" a small\nblack cat") == "a small\nblack cat"
    assert read_answer(" chat \n") == "chat"
    assert read_answer("") == ""


def test_the_pattern_answers_its_own_examples():
    # Cut the prompt after the second arrow.
    # What follows is what a model has to write there.
    examples = [("2 + 2", "4"), ("3 + 5", "8"), ("1 + 6", "7")]
    prompt = build_few_shot_prompt(examples, "4 + 5")
    start = build_few_shot_prompt(examples[:1], "3 + 5")
    assert prompt.startswith(start)
    assert read_answer(prompt[len(start) :]) == "8"


def test_the_list_stays_as_it_was():
    examples = [("a", "1")]
    build_few_shot_prompt(examples, "b")
    assert examples == [("a", "1")]
