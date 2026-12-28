def after(sql, *statements):
    """The table of the totals after more statements, on a fresh database."""
    fresh = sql.with_data("")
    fresh.rows  # says so if the script does not run
    for statement in statements:
        fresh.run(statement)
    return fresh.run("SELECT shop, sales, cents FROM totals ORDER BY shop")


def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["shop", "sales", "cents"])


def test_the_sales_so_far_are_counted(sql):
    sql.expect_rows([("Center", 2, 1750), ("Harbor", 3, 2000)])


def test_the_totals_are_stored_in_a_table(sql):
    assert sql.table_exists("totals"), "there is no table called totals"


def test_a_new_sale_adds_itself(sql):
    assert after(sql, "INSERT INTO sales VALUES (20, 'Center', 50)") == [
        ("Center", 3, 1800),
        ("Harbor", 3, 2000),
    ]


def test_a_new_shop_gets_a_row(sql):
    got = after(
        sql,
        "INSERT INTO sales VALUES (20, 'Airport', 70)",
        "INSERT INTO sales VALUES (21, 'Airport', 30)",
    )
    assert got == [("Airport", 2, 100), ("Center", 2, 1750), ("Harbor", 3, 2000)]


def test_many_rows_in_one_statement_all_count(sql):
    got = after(
        sql,
        "INSERT INTO sales VALUES (20, 'Center', 1), (21, 'Harbor', 2), (22, 'Center', 3), (23, 'Kiosk', 4)",
    )
    assert got == [("Center", 4, 1754), ("Harbor", 4, 2002), ("Kiosk", 1, 4)]


def test_deleted_sales_stay_counted(sql):
    got = after(sql, "DELETE FROM sales", "INSERT INTO sales VALUES (20, 'Harbor', 10)")
    assert got == [("Center", 2, 1750), ("Harbor", 4, 2010)]


def test_it_also_begins_with_an_empty_table(sql):
    empty = sql.with_data("DELETE FROM sales;")
    assert empty.rows == []
    empty.run("INSERT INTO sales VALUES (1, 'Harbor', 5)")
    assert empty.run("SELECT shop, sales, cents FROM totals") == [("Harbor", 1, 5)]
