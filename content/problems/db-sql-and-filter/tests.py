def test_the_column_has_the_right_name(sql):
    sql.expect_columns(["person"])


def test_the_two_who_can_help(sql):
    sql.expect_rows([("Amina",), ("Youssef",)], ordered=False)


def test_one_language_twice_is_not_two(sql):
    more = sql.with_data(
        "INSERT INTO speaks VALUES (20, 'Rana', 'Arabic'), (21, 'Rana', 'Arabic');"
    )
    assert ("Rana",) not in more.rows and ("Bruno",) not in more.rows


def test_two_other_languages_do_not_help(sql):
    more = sql.with_data(
        "INSERT INTO speaks VALUES (20, 'Eva', 'French'), (21, 'Eva', 'German'), (22, 'Ole', 'Arabic'), (23, 'Ole', 'Danish');"
    )
    more.expect_rows([("Amina",), ("Youssef",)], ordered=False)


def test_everyone_appears_once(sql):
    more = sql.with_data(
        "INSERT INTO speaks VALUES (20, 'Amina', 'French'), (21, 'Amina', 'Arabic'), (22, 'Amina', 'German');"
    )
    more.expect_rows([("Amina",), ("Youssef",)], ordered=False)


def test_the_names_come_in_alphabetical_order(sql):
    more = sql.with_data(
        "INSERT INTO speaks VALUES (20, 'Zineb', 'French'), (21, 'Zineb', 'Arabic'), (22, 'Karim', 'Arabic'), (23, 'Karim', 'French');"
    )
    more.expect_rows([("Amina",), ("Karim",), ("Youssef",), ("Zineb",)])
