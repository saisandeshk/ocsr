def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["ride", "zone", "fare"])


def test_each_ride_has_the_name_of_its_zone(sql):
    sql.expect_rows(
        [
            (1, "Airport", 52.0),
            (2, "Harbor", 9.5),
            (4, "Airport", 48.0),
            (6, "Old town", 7.0),
        ],
        ordered=False,
    )


def test_the_rides_come_in_order(sql):
    more = sql.with_data(
        "INSERT INTO rides VALUES (20, 1, 5.0), (8, 4, 6.0), (11, 2, 7.0);"
    )
    assert [row[0] for row in more.rows] == [1, 2, 4, 6, 8, 11, 20]


def test_a_new_zone_brings_its_rides_in(sql):
    more = sql.with_data("INSERT INTO zones VALUES (9, 'Campus');")
    assert (3, "Campus", 14.0) in more.rows and len(more.rows) == 5


def test_the_number_of_the_ride_is_not_the_one_of_the_zone(sql):
    more = sql.with_data("INSERT INTO rides VALUES (100, 4, 30.0);")
    assert (100, "Stadium", 30.0) in more.rows
