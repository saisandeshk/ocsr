def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["name", "different", "per_value"])


def test_the_column_that_narrows_it_down_most_comes_first(sql):
    sql.expect_rows([("coupon", 2, 1.5), ("bike", 5, 2.4), ("station", 3, 4.0)])


def test_rides_without_a_coupon_do_not_count_for_it(sql):
    many = "INSERT INTO rides (bike, station) SELECT bike, station FROM rides;"
    assert sql.with_data(many).rows == [
        ("coupon", 2, 1.5),
        ("bike", 5, 4.8),
        ("station", 3, 8.0),
    ]


def test_the_average_is_no_whole_number(sql):
    few = "DELETE FROM rides WHERE id > 7; UPDATE rides SET coupon = 'A' WHERE id = 1; UPDATE rides SET coupon = 'A' WHERE id = 2;"
    # Bikes 7 3 9 7 4 3 8, stations H H M H H S H, coupons A A - - - - SPRING
    assert sql.with_data(few).rows == [
        ("bike", 5, 1.4),
        ("coupon", 2, 1.5),
        ("station", 3, 2.3),
    ]


def test_equal_averages_are_sorted_by_name(sql):
    one = sql.with_data("DELETE FROM rides WHERE id <> 2;")
    assert one.rows == [("bike", 1, 1.0), ("coupon", 1, 1.0), ("station", 1, 1.0)]
