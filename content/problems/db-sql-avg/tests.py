def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["dish", "votes", "stars"])


def test_the_mean_per_vote(sql):
    sql.expect_rows(
        [("Pizza", 8, 2.5), ("Salad", 3, 4.0), ("Soup", 10, 4.5), ("Stew", 0, None)],
        ordered=False,
    )


def test_many_votes_outweigh_a_few(sql):
    more = sql.with_data(
        "INSERT INTO ratings VALUES ('Curry', 1, 1), ('Curry', 5, 999);"
    )
    assert ("Curry", 1000, 5.0) in more.rows


def test_the_mean_is_rounded_to_two_digits(sql):
    more = sql.with_data("INSERT INTO ratings VALUES ('Curry', 1, 1), ('Curry', 2, 2);")
    assert ("Curry", 3, 1.67) in more.rows


def test_a_row_without_votes_changes_nothing(sql):
    more = sql.with_data("INSERT INTO ratings VALUES ('Soup', 2, 0), ('Soup', 3, 0);")
    assert ("Soup", 10, 4.5) in more.rows


def test_the_dishes_come_in_alphabetical_order(sql):
    more = sql.with_data("INSERT INTO ratings VALUES ('Wrap', 3, 1), ('Burger', 2, 1);")
    assert [row[0] for row in more.rows] == [
        "Burger",
        "Pizza",
        "Salad",
        "Soup",
        "Stew",
        "Wrap",
    ]
