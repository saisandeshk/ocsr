def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["item", "came", "went", "stock"])


def test_one_row_for_each_item(sql):
    sql.expect_rows(
        [("Flour", 60, 15, 45), ("Salt", 25, 0, 25), ("Sugar", 30, 30, 0)],
        ordered=False,
    )


def test_an_item_that_only_came(sql):
    more = sql.with_data(
        "INSERT INTO moves VALUES (20, 'Yeast', 'in', 5), (21, 'Yeast', 'in', 5);"
    )
    assert ("Yeast", 10, 0, 10) in more.rows


def test_an_item_that_only_went_has_less_than_nothing(sql):
    more = sql.with_data("INSERT INTO moves VALUES (20, 'Butter', 'out', 3);")
    assert ("Butter", 0, 3, -3) in more.rows


def test_equal_movements_all_count(sql):
    more = sql.with_data(
        "INSERT INTO moves VALUES (20, 'Salt', 'out', 5), (21, 'Salt', 'out', 5), (22, 'Salt', 'out', 5);"
    )
    assert ("Salt", 25, 15, 10) in more.rows


def test_the_items_come_in_alphabetical_order(sql):
    more = sql.with_data(
        "INSERT INTO moves VALUES (20, 'Yeast', 'in', 1), (21, 'Almonds', 'in', 1);"
    )
    assert [row[0] for row in more.rows] == [
        "Almonds",
        "Flour",
        "Salt",
        "Sugar",
        "Yeast",
    ]
