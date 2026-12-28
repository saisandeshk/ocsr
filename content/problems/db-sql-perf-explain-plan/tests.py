def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["step", "own_ms"])


def test_the_step_that_takes_the_time_comes_first(sql):
    sql.expect_rows(
        [
            ("Index Scan on order_lines", 360.0),
            ("Seq Scan on orders", 70.0),
            ("Nested Loop", 22.0),
            ("Hash Join", 14.0),
            ("Seq Scan on customers", 9.0),
            ("Hash", 3.0),
            ("Sort", 2.0),
        ]
    )


def test_the_own_times_add_up_to_the_whole(sql):
    assert abs(sum(row[1] for row in sql.rows) - 480) < 1e-6


def test_a_plan_with_a_single_step(sql):
    alone = sql.with_data(
        "DELETE FROM steps; INSERT INTO steps VALUES (1, NULL, 'Seq Scan on cities', 1, 0.3);"
    )
    assert alone.rows == [("Seq Scan on cities", 0.3)]


def test_a_step_with_loops_can_have_steps_below(sql):
    data = """DELETE FROM steps; INSERT INTO steps VALUES
        (1, NULL, 'Nested Loop', 1, 100), (2, 1, 'Seq Scan', 1, 10), (3, 1, 'Limit', 50, 1.5), (4, 3, 'Index Scan', 50, 1.2);"""
    assert sql.with_data(data).rows == [
        ("Index Scan", 60.0),
        ("Nested Loop", 15.0),
        ("Limit", 15.0),
        ("Seq Scan", 10.0),
    ]


def test_two_steps_can_have_the_same_name(sql):
    data = """DELETE FROM steps; INSERT INTO steps VALUES
        (1, NULL, 'Append', 1, 9), (2, 1, 'Seq Scan', 1, 5), (3, 1, 'Seq Scan', 1, 3);"""
    assert sql.with_data(data).rows == [
        ("Seq Scan", 5.0),
        ("Seq Scan", 3.0),
        ("Append", 1.0),
    ]
