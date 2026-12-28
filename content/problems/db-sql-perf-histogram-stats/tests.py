def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["box", "lowest", "highest", "flats"])


def test_the_boxes_are_equally_full(sql):
    sql.expect_rows(
        [(1, 480, 560, 3), (2, 590, 640, 3), (3, 700, 780, 2), (4, 950, 4200, 2)]
    )


def test_one_very_large_rent_moves_no_other_border(sql):
    larger = sql.with_data("UPDATE flats SET rent = 9000000 WHERE rent = 4200;")
    assert larger.rows == [
        (1, 480, 560, 3),
        (2, 590, 640, 3),
        (3, 700, 780, 2),
        (4, 950, 9000000, 2),
    ]


def test_twelve_flats_are_three_in_each_box(sql):
    two_more = sql.with_data(
        "INSERT INTO flats VALUES (11, 'Elm Row', 100), (12, 'Elm Row', 5000);"
    )
    assert two_more.rows == [
        (1, 100, 520, 3),
        (2, 560, 610, 3),
        (3, 640, 780, 3),
        (4, 950, 5000, 3),
    ]


def test_equal_rents_are_dealt_out_as_well(sql):
    equal = sql.with_data("UPDATE flats SET rent = 600 WHERE rent < 900;")
    assert equal.rows == [
        (1, 600, 600, 3),
        (2, 600, 600, 3),
        (3, 600, 600, 2),
        (4, 950, 4200, 2),
    ]


def test_two_flats_fill_two_boxes(sql):
    assert sql.with_data("DELETE FROM flats WHERE id > 2;").rows == [
        (1, 640, 640, 1),
        (2, 4200, 4200, 1),
    ]
