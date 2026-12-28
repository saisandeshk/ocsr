def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["station", "coldest", "warmest", "swing"])


def test_one_row_for_each_station(sql):
    sql.expect_rows(
        [
            ("Coast", 6.0, 11.5, 5.5),
            ("Hill", None, None, None),
            ("North", -3.5, 4.0, 7.5),
        ],
        ordered=False,
    )


def test_a_really_cold_day_is_not_an_error(sql):
    more = sql.with_data(
        "INSERT INTO readings VALUES (20, 'North', -48.5), (21, 'Coast', 0);"
    )
    assert ("North", -48.5, 4.0, 52.5) in more.rows and (
        "Coast",
        0.0,
        11.5,
        11.5,
    ) in more.rows


def test_a_station_with_only_frost(sql):
    more = sql.with_data(
        "INSERT INTO readings VALUES (20, 'Pole', -30), (21, 'Pole', -999), (22, 'Pole', -20);"
    )
    assert ("Pole", -30.0, -20.0, 10.0) in more.rows


def test_the_first_real_value_repairs_a_station(sql):
    more = sql.with_data("INSERT INTO readings VALUES (20, 'Hill', 2.5);")
    assert ("Hill", 2.5, 2.5, 0.0) in more.rows


def test_the_stations_come_in_alphabetical_order(sql):
    more = sql.with_data(
        "INSERT INTO readings VALUES (20, 'Pass', -999), (21, 'Airport', 3);"
    )
    assert [row[0] for row in more.rows] == [
        "Airport",
        "Coast",
        "Hill",
        "North",
        "Pass",
    ]
