from solution import chance, make_pairs, split

ROWS = [{"city": "Oslo", "country": "Norway"}, {"city": "Lima", "country": "Peru"}]


def test_every_template_meets_every_row():
    pairs = make_pairs(
        ROWS,
        [("Where is {city}?", "In {country}."), ("Capital of {country}?", "{city}")],
    )
    assert pairs == [
        {"question": "Where is Oslo?", "answer": "In Norway.", "row": 0},
        {"question": "Where is Lima?", "answer": "In Peru.", "row": 1},
        {"question": "Capital of Norway?", "answer": "Oslo", "row": 0},
        {"question": "Capital of Peru?", "answer": "Lima", "row": 1},
    ]


def test_a_question_with_two_answers_is_left_out_entirely():
    rows = [*ROWS, {"city": "Lima", "country": "Ohio"}]
    pairs = make_pairs(rows, [("Where is {city}?", "{country}")])
    assert [p["question"] for p in pairs] == ["Where is Oslo?"]


def test_the_same_pair_is_kept_once():
    rows = [ROWS[0], dict(ROWS[0]), ROWS[1]]
    pairs = make_pairs(rows, [("Where is {city}?", "{country}")])
    assert [p["row"] for p in pairs] == [0, 2]


def test_answers_of_different_templates_can_disagree_too():
    templates = [
        ("Tell me about {city}.", "It is in {country}."),
        ("Tell me about {city}.", "It is a city."),
    ]
    assert make_pairs(ROWS, templates) == []


def test_a_row_without_the_value_is_left_out():
    rows = [{"city": "Oslo", "size": None}, {"city": "Lima", "size": 0}, {"size": 9}]
    pairs = make_pairs(rows, [("How large is {city}?", "{size}")])
    assert pairs == [{"question": "How large is Lima?", "answer": "0", "row": 1}]


def test_a_template_may_have_no_column_in_its_answer():
    assert make_pairs(ROWS[:1], [("Is {city} a city?", "Yes.")])[0]["answer"] == "Yes."


def test_all_pairs_of_a_row_go_to_the_same_side():
    rows = [{"n": i, "m": i * i} for i in range(200)]
    pairs = make_pairs(
        rows, [("{n} squared?", "{m}"), ("What is {n} times {n}?", "{m}")]
    )
    train, test = split(pairs, 0.3, seed=1)
    assert len(train) + len(test) == 400
    assert not {p["row"] for p in train} & {p["row"] for p in test}
    assert {p["row"] for p in test} == {i for i in range(200) if chance(i, 1) < 0.3}


def test_a_larger_table_leaves_old_rows_on_their_side():
    template = [("{n}?", "{n}")]
    small, large = ([{"n": i} for i in range(size)] for size in (50, 90))
    before = {p["row"] for p in split(make_pairs(small, template), 0.5, 7)[1]}
    after = {p["row"] for p in split(make_pairs(large, template), 0.5, 7)[1]}
    assert before == {row for row in after if row < 50}


def test_nothing_that_is_passed_in_changes():
    rows = [dict(row) for row in ROWS]
    pairs = make_pairs(rows, [("Where is {city}?", "{country}")])
    kept = [dict(p) for p in pairs]
    split(pairs, 0.5, 0)
    assert rows == ROWS and pairs == kept
