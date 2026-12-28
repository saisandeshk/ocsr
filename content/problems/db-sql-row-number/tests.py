def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["parcel", "place", "at"])


def test_the_latest_place_of_each_parcel(sql):
    sql.expect_rows(
        [
            ("A7", "Lyon", "2026-03-02 18:00"),
            ("B2", "Oslo", "2026-03-01 09:00"),
            ("C5", "Customer", "2026-03-03 11:30"),
        ]
    )


def test_a_row_that_was_entered_late_is_not_the_latest(sql):
    more = sql.with_data(
        "INSERT INTO moves VALUES (50, 'B2', 'Bergen', '2026-02-20 07:00');"
    )
    assert more.rows[1] == ("B2", "Oslo", "2026-03-01 09:00")


def test_with_equal_times_the_larger_number_counts(sql):
    more = sql.with_data(
        "INSERT INTO moves VALUES (60, 'D1', 'Zurich', '2026-03-04 10:00'), (61, 'D1', 'Aarau', '2026-03-04 10:00');"
    )
    assert more.rows[-1] == ("D1", "Aarau", "2026-03-04 10:00")
    more = sql.with_data(
        "INSERT INTO moves VALUES (61, 'D1', 'Zurich', '2026-03-04 10:00'), (60, 'D1', 'Aarau', '2026-03-04 10:00');"
    )
    assert more.rows[-1] == ("D1", "Zurich", "2026-03-04 10:00")


def test_there_is_exactly_one_row_per_parcel(sql):
    more = sql.with_data(
        "INSERT INTO moves VALUES (70, 'A7', 'Nice', '2026-03-02 18:00'), (71, 'A7', 'Nice', '2026-03-02 18:00');"
    )
    assert [row[0] for row in more.rows] == ["A7", "B2", "C5"]


def test_the_time_belongs_to_the_place(sql):
    more = sql.with_data(
        "INSERT INTO moves VALUES (80, 'B2', 'Aalborg', '2026-03-09 10:00');"
    )
    assert more.rows[1] == ("B2", "Aalborg", "2026-03-09 10:00")
