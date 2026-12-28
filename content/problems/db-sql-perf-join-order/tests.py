def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["name", "order_id", "cents"])


def test_the_orders_from_malta_come_out(sql):
    sql.expect_rows([("Ben", 2, 800), ("Eli", 5, 2300), ("Ben", 7, 3100)])


def test_the_way_begins_with_the_country(sql):
    plan = sql.plan()
    assert plan[0].startswith("SEARCH") and "(country=?" in plan[0], (
        f"the plan is {plan}"
    )


def test_the_orders_are_searched_by_customer(sql):
    plan = sql.plan()
    assert plan[1].startswith("SEARCH") and "(customer_id=?" in plan[1], (
        f"the plan is {plan}"
    )


def test_no_step_reads_everything(sql):
    plan = sql.plan()
    assert not any("SCAN" in step or "AUTOMATIC" in step for step in plan), (
        f"the plan is {plan}"
    )


def test_it_finds_new_customers_and_new_orders(sql):
    more = "INSERT INTO customers VALUES (7, 'Gil', 'Malta'), (8, 'Hana', 'Malta'); INSERT INTO orders VALUES (11, 7, 50), (12, 2, 60);"
    assert sql.with_data(more).rows == [
        ("Ben", 2, 800),
        ("Eli", 5, 2300),
        ("Ben", 7, 3100),
        ("Gil", 11, 50),
        ("Ben", 12, 60),
    ]


def test_nobody_in_malta_means_no_rows(sql):
    assert sql.with_data("UPDATE customers SET country = 'Spain';").rows == []
