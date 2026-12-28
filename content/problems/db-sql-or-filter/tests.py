def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["time", "destination", "seats"])


def test_the_trains_with_a_free_seat(sql):
    sql.expect_rows(
        [("09:15", "Voss", 4), ("11:20", "Bergen", 12), ("16:05", "Bergen", 1)],
        ordered=False,
    )


def test_a_full_train_is_no_use_to_either_place(sql):
    more = sql.with_data(
        "INSERT INTO trains VALUES (20, '18:00', 'Bergen', 0), (21, '18:30', 'Voss', 0);"
    )
    assert all(row[2] > 0 for row in more.rows) and len(more.rows) == 3


def test_a_train_to_another_place_is_not_listed(sql):
    more = sql.with_data(
        "INSERT INTO trains VALUES (20, '18:00', 'Oslo', 90), (21, '18:30', 'Hamar', 3);"
    )
    assert {row[1] for row in more.rows} == {"Bergen", "Voss"}


def test_the_trains_come_in_the_order_of_their_times(sql):
    more = sql.with_data(
        "INSERT INTO trains VALUES (20, '05:50', 'Voss', 9), (21, '12:00', 'Voss', 2), (22, '23:10', 'Bergen', 7);"
    )
    assert [row[0] for row in more.rows] == [
        "05:50",
        "09:15",
        "11:20",
        "12:00",
        "16:05",
        "23:10",
    ]
