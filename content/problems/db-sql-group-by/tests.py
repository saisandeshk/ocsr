def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["city", "rides", "rated", "stars"])


def test_one_row_for_each_city(sql):
    sql.expect_rows([("Lima", 3, 3, 4.67), ("Oslo", 4, 1, 5.0), ("Quito", 1, 0, None)])


def test_a_missing_answer_is_not_a_zero(sql):
    more = sql.with_data(
        "INSERT INTO rides VALUES (20, 'Bonn', 2), (21, 'Bonn', NULL), (22, 'Bonn', 4);"
    )
    assert more.rows[0] == ("Bonn", 3, 2, 3.0)


def test_the_cities_come_in_alphabetical_order(sql):
    more = sql.with_data(
        "INSERT INTO rides VALUES (30, 'Accra', 1), (31, 'Zagreb', 1), (32, 'Minsk', 1);"
    )
    assert [row[0] for row in more.rows] == [
        "Accra",
        "Lima",
        "Minsk",
        "Oslo",
        "Quito",
        "Zagreb",
    ]


def test_the_mean_is_rounded_to_two_digits(sql):
    more = sql.with_data(
        "INSERT INTO rides VALUES (40, 'Rome', 1), (41, 'Rome', 1), (42, 'Rome', 3);"
    )
    assert more.rows[-1] == ("Rome", 3, 3, 1.67)
