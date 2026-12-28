def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["id", "crop", "length", "width", "area"])


def test_every_plot_with_its_area(sql):
    sql.expect_rows(
        [
            (1, "Beans", 6, 4, 24),
            (2, "Potatoes", 12, 5, 60),
            (3, "Herbs", 2, 3, 6),
            (4, "Potatoes", 12, 5, 60),
        ],
        ordered=False,
    )


def test_a_new_column_appears_by_itself(sql):
    more = sql.with_data(
        "ALTER TABLE plots ADD COLUMN gardener TEXT; UPDATE plots SET gardener = 'Kim' WHERE id = 3;"
    )
    more.expect_columns(["id", "crop", "length", "width", "gardener", "area"])
    assert more.rows[2] == (3, "Herbs", 2, 3, "Kim", 6)


def test_the_plots_come_in_order(sql):
    more = sql.with_data(
        "INSERT INTO plots VALUES (9, 'Leeks', 1, 1), (7, 'Chard', 3, 7);"
    )
    assert [row[0] for row in more.rows] == [1, 2, 3, 4, 7, 9]
    assert more.rows[4] == (7, "Chard", 3, 7, 21)


def test_a_missing_plot_is_no_problem(sql):
    more = sql.with_data("DELETE FROM plots WHERE id <> 2;")
    more.expect_rows([(2, "Potatoes", 12, 5, 60)])
