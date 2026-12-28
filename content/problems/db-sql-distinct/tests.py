def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["player", "opponent"])


def test_each_pair_appears_once(sql):
    sql.expect_rows([("Ada", "Ben"), ("Ada", "Cem"), ("Cem", "Dora")], ordered=False)


def test_the_colors_do_not_make_a_new_pair(sql):
    more = sql.with_data(
        "INSERT INTO games VALUES (20, 'Cem', 'Dora'), (21, 'Dora', 'Cem'), (22, 'Ada', 'Cem');"
    )
    more.expect_rows([("Ada", "Ben"), ("Ada", "Cem"), ("Cem", "Dora")], ordered=False)


def test_the_first_name_in_the_alphabet_stands_on_the_left(sql):
    more = sql.with_data(
        "INSERT INTO games VALUES (20, 'Zoe', 'Abe'), (21, 'Eli', 'Fay');"
    )
    assert ("Abe", "Zoe") in more.rows and ("Eli", "Fay") in more.rows


def test_the_pairs_are_sorted_by_both_columns(sql):
    more = sql.with_data(
        "INSERT INTO games VALUES (20, 'Dora', 'Ada'), (21, 'Ben', 'Dora'), (22, 'Cem', 'Ben');"
    )
    more.expect_rows(
        [
            ("Ada", "Ben"),
            ("Ada", "Cem"),
            ("Ada", "Dora"),
            ("Ben", "Cem"),
            ("Ben", "Dora"),
            ("Cem", "Dora"),
        ]
    )
