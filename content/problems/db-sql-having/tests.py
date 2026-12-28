def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["customer", "orders", "total"])


def test_only_the_good_customers_are_listed(sql):
    sql.expect_rows([("Ben", 3, 150), ("Ada", 2, 100)], ordered=False)


def test_the_largest_total_comes_first(sql):
    more = sql.with_data("INSERT INTO orders VALUES (20, 'Dora', 900, 'paid');")
    more.expect_rows([("Dora", 3, 960), ("Ben", 3, 150), ("Ada", 2, 100)])


def test_equal_totals_come_in_alphabetical_order(sql):
    more = sql.with_data(
        "INSERT INTO orders VALUES (20, 'Zoe', 75, 'paid'), (21, 'Zoe', 75, 'paid'), (22, 'Abe', 50, 'paid'), (23, 'Abe', 100, 'paid');"
    )
    more.expect_rows(
        [("Abe", 2, 150), ("Ben", 3, 150), ("Zoe", 2, 150), ("Ada", 2, 100)]
    )


def test_canceled_orders_do_not_even_count(sql):
    more = sql.with_data(
        "INSERT INTO orders VALUES (20, 'Eva', 99, 'canceled'), (21, 'Eva', 150, 'paid'), (22, 'Cem', 1, 'canceled');"
    )
    assert {row[0] for row in more.rows} == {"Ada", "Ben"}


def test_one_below_the_limit_is_not_enough(sql):
    more = sql.with_data(
        "INSERT INTO orders VALUES (20, 'Fay', 50, 'paid'), (21, 'Fay', 49, 'paid');"
    )
    assert "Fay" not in {row[0] for row in more.rows}
