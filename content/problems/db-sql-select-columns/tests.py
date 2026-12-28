def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["drink", "price", "liters"])


def test_the_list_for_the_wall(sql):
    sql.expect_rows(
        [
            ("Espresso", 1.9, 0.04),
            ("Flat white", 3.5, 0.16),
            ("Iced tea", 4.0, 0.33),
            ("Water", 0.5, 0.2),
        ],
        ordered=False,
    )


def test_the_cents_are_not_lost(sql):
    more = sql.with_data("INSERT INTO drinks VALUES (9, 'Zero proof', 999, 1, 1);")
    assert more.rows[-1] == ("Zero proof", 9.99, 0.001)


def test_the_drinks_come_in_alphabetical_order(sql):
    more = sql.with_data(
        "INSERT INTO drinks VALUES (8, 'Mocha', 420, 1, 250), (9, 'Affogato', 510, 1, 120);"
    )
    assert [row[0] for row in more.rows] == [
        "Affogato",
        "Espresso",
        "Flat white",
        "Iced tea",
        "Mocha",
        "Water",
    ]


def test_a_new_column_does_not_get_onto_the_wall(sql):
    more = sql.with_data(
        "ALTER TABLE drinks ADD COLUMN supplier TEXT DEFAULT 'secret';"
    )
    more.expect_columns(["drink", "price", "liters"])
