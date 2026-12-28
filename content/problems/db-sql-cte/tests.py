def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["order_id", "amount", "paid", "open"])


def test_one_row_for_each_order(sql):
    sql.expect_rows([(1, 300, 300, 0), (2, 80, 50, 30), (3, 40, 0, 40)])


def test_an_order_that_nobody_paid_for_stays(sql):
    more = sql.with_data("INSERT INTO orders VALUES (9, 15);")
    assert more.rows[-1] == (9, 15, 0, 15)


def test_many_rates_do_not_repeat_the_order(sql):
    more = sql.with_data(
        "INSERT INTO payments VALUES (20, 2, 5), (21, 2, 5), (22, 2, 5);"
    )
    more.expect_rows([(1, 300, 300, 0), (2, 80, 65, 15), (3, 40, 0, 40)])


def test_two_equal_payments_both_count(sql):
    more = sql.with_data("INSERT INTO payments VALUES (30, 3, 20), (31, 3, 20);")
    assert more.rows[-1] == (3, 40, 40, 0)


def test_the_sum_of_the_amounts_is_right(sql):
    assert sum(row[1] for row in sql.rows) == 420
