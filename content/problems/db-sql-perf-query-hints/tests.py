QUESTION = (
    "SELECT id, subject FROM tickets WHERE email = 'ana@example.com' AND done = 0"
)


def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["id", "subject"])


def test_the_open_tickets_of_ana_come_out(sql):
    sql.expect_rows([(6, "Page is empty")])


def test_several_open_tickets_are_sorted(sql):
    opened = sql.with_data(
        "UPDATE tickets SET email = 'ana@example.com' WHERE id IN (5, 9, 10);"
    )
    assert opened.rows == [
        (6, "Page is empty"),
        (9, "Paper is stuck"),
        (10, "Change of name"),
    ]


def test_the_database_knows_that_the_address_is_better(sql):
    plan = sql.plan(QUESTION)
    assert len(plan) == 1 and "(email=?)" in plan[0], (
        f"for the same question without a hint, the plan is {plan}"
    )


def test_with_other_data_it_chooses_the_other_index(sql):
    other = sql.with_data(
        "UPDATE tickets SET email = 'ana@example.com', done = id > 2;"
    )
    assert other.rows == [(1, "Cannot log in"), (2, "Wrong invoice")]
    plan = other.plan(QUESTION)
    assert len(plan) == 1 and "(done=?)" in plan[0], (
        f"for the same question without a hint, the plan is {plan}"
    )


def test_both_indexes_are_still_there(sql):
    assert sorted(sql.index_columns("tickets").values()) == [["done"], ["email"]]
