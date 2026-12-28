def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["station", "dust", "level"])


def test_the_level_of_each_station(sql):
    sql.expect_rows(
        [
            ("Bridge", 25.5, "poor"),
            ("Harbor", 25.0, "fair"),
            ("Hill", 10.0, "good"),
            ("Park", 8.0, "good"),
            ("School", None, "unknown"),
            ("Tunnel", 61.5, "poor"),
        ],
        ordered=False,
    )


def test_there_is_no_hole_between_the_levels(sql):
    more = sql.with_data(
        "DELETE FROM air; INSERT INTO air VALUES ('a', 0), ('b', 10.01), ('c', 10.5), ('d', 24.99), ('e', 25.01);"
    )
    assert [row[2] for row in more.rows] == ["good", "fair", "fair", "fair", "poor"]


def test_a_value_of_zero_is_a_value(sql):
    more = sql.with_data("INSERT INTO air VALUES ('Airfield', 0);")
    assert more.rows[0] == ("Airfield", 0.0, "good")


def test_without_any_sensor_everything_is_unknown(sql):
    more = sql.with_data("UPDATE air SET dust = NULL;")
    assert {row[2] for row in more.rows} == {"unknown"}


def test_the_stations_come_in_alphabetical_order(sql):
    more = sql.with_data("INSERT INTO air VALUES ('Zoo', 1), ('Center', 30);")
    assert [row[0] for row in more.rows] == [
        "Bridge",
        "Center",
        "Harbor",
        "Hill",
        "Park",
        "School",
        "Tunnel",
        "Zoo",
    ]
