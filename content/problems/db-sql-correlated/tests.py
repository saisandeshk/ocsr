def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["id", "district", "rent"])


def test_one_bargain_at_the_harbor_and_one_on_the_hill(sql):
    sql.expect_rows([(1, "Harbor", 900), (2, "Hill", 500)], ordered=False)


def test_the_rest_of_the_city_does_not_matter(sql):
    more = sql.with_data(
        "INSERT INTO flats VALUES (20, 'Castle', 9000), (21, 'Castle', 9900);"
    )
    more.expect_rows(
        [(1, "Harbor", 900), (2, "Hill", 500), (20, "Castle", 9000)], ordered=False
    )


def test_a_flat_alone_in_its_district_is_not_below_itself(sql):
    more = sql.with_data("INSERT INTO flats VALUES (20, 'Forest', 100);")
    assert 20 not in {row[0] for row in more.rows}


def test_equal_rents_are_not_below_their_mean(sql):
    more = sql.with_data(
        "INSERT INTO flats VALUES (20, 'Forest', 300), (21, 'Forest', 300), (22, 'Forest', 300);"
    )
    assert {row[1] for row in more.rows} == {"Harbor", "Hill"}


def test_the_flats_come_in_the_order_of_their_numbers(sql):
    more = sql.with_data(
        "INSERT INTO flats VALUES (30, 'Station', 100), (15, 'Harbor', 1000), (22, 'Hill', 550);"
    )
    assert [row[0] for row in more.rows] == [1, 2, 15, 22, 30]
