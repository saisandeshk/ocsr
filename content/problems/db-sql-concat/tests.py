def test_the_column_has_the_right_name(sql):
    sql.expect_columns(["label"])


def test_all_four_labels(sql):
    sql.expect_rows(
        [
            ("Elm Road 4, 2nd floor, Oslo",),
            ("Mill Lane 12, Bergen",),
            ("Harbor Street 1, c/o Berg, Voss",),
            ("Church Square 9, Oslo",),
        ],
        ordered=False,
    )


def test_no_label_is_lost(sql):
    more = sql.with_data("UPDATE addresses SET extra = NULL;")
    assert all(row[0] for row in more.rows) and len(more.rows) == 4


def test_a_comma_inside_the_extra_stays(sql):
    more = sql.with_data(
        "INSERT INTO addresses VALUES (20, 'Main Street 7', 'Building B, door 3', 'Hamar');"
    )
    assert more.rows[-1] == ("Main Street 7, Building B, door 3, Hamar",)


def test_the_labels_come_in_the_order_of_the_numbers(sql):
    more = sql.with_data(
        "DELETE FROM addresses; INSERT INTO addresses VALUES (5, 'A 1', NULL, 'Z'), (2, 'B 2', 'x', 'Y'), (9, 'C 3', NULL, 'X');"
    )
    more.expect_rows([("B 2, x, Y",), ("A 1, Z",), ("C 3, X",)])
