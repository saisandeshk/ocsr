def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["name", "answer"])


def test_everyone_without_a_yes_is_listed(sql):
    sql.expect_rows(
        [("Jonas", None), ("Priya", "no"), ("Lena", None), ("Omar", "maybe")],
        ordered=False,
    )


def test_nobody_who_said_yes_is_asked_again(sql):
    more = sql.with_data(
        "INSERT INTO guests VALUES (20, 'Ines', 'yes'), (21, 'Karl', 'yes');"
    )
    assert not {"Mara", "Tom", "Ines", "Karl"} & {row[0] for row in more.rows}


def test_a_new_guest_without_an_answer_is_listed(sql):
    more = sql.with_data("INSERT INTO guests VALUES (20, 'Ines', NULL);")
    assert more.rows[-1] == ("Ines", None)


def test_the_guests_come_in_the_order_of_their_numbers(sql):
    more = sql.with_data(
        "DELETE FROM guests; INSERT INTO guests VALUES (9, 'Abe', NULL), (3, 'Zoe', 'no'), (5, 'Kim', 'maybe'), (1, 'Lou', NULL);"
    )
    more.expect_rows([("Lou", None), ("Zoe", "no"), ("Kim", "maybe"), ("Abe", None)])


def test_with_no_answer_at_all_everyone_is_listed(sql):
    more = sql.with_data("UPDATE guests SET answer = NULL;")
    assert len(more.rows) == 6
