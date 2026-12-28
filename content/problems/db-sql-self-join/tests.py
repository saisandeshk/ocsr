def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["room", "meeting", "other"])


def test_every_conflict_is_listed_once(sql):
    sql.expect_rows(
        [("Red", 1, 2), ("Red", 1, 5), ("Red", 2, 5), ("Red", 3, 5)], ordered=False
    )


def test_a_meeting_is_not_in_conflict_with_itself(sql):
    more = sql.with_data("DELETE FROM meetings WHERE id <> 2;")
    assert more.rows == []


def test_one_after_the_other_is_no_conflict(sql):
    more = sql.with_data(
        "DELETE FROM meetings; INSERT INTO meetings VALUES (1, 'Red', '10:00', '11:00'), (2, 'Red', '09:00', '10:00'), (3, 'Red', '11:00', '12:00');"
    )
    assert more.rows == []


def test_a_short_meeting_inside_a_long_one(sql):
    more = sql.with_data(
        "DELETE FROM meetings; INSERT INTO meetings VALUES (7, 'Red', '10:15', '10:30'), (9, 'Red', '09:00', '12:00');"
    )
    more.expect_rows([("Red", 7, 9)])


def test_two_meetings_with_the_same_times(sql):
    more = sql.with_data(
        "DELETE FROM meetings; INSERT INTO meetings VALUES (8, 'Blue', '10:00', '11:00'), (3, 'Blue', '10:00', '11:00');"
    )
    more.expect_rows([("Blue", 3, 8)])


def test_different_rooms_do_not_matter_to_each_other(sql):
    more = sql.with_data("INSERT INTO meetings VALUES (20, 'Blue', '08:00', '18:00');")
    assert all(row[2] != 20 for row in more.rows) and len(more.rows) == 4


def test_the_conflicts_are_sorted_by_both_numbers(sql):
    more = sql.with_data(
        "INSERT INTO meetings VALUES (20, 'Green', '10:00', '11:00'), (21, 'Red', '09:00', '09:45');"
    )
    assert [row[1:] for row in more.rows] == [
        (1, 2),
        (1, 5),
        (1, 21),
        (2, 5),
        (2, 21),
        (3, 5),
        (4, 20),
        (5, 21),
    ]
