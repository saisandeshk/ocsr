def only(sql, pages, total, found):
    """The result for a single search with these numbers."""
    return sql.with_data(
        f"DELETE FROM searches; INSERT INTO searches VALUES (9, 'x', {pages}, {total}, {found});"
    ).rows


def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["id", "scan_cost", "index_cost", "plan"])


def test_the_costs_and_the_plans_of_the_example(sql):
    sql.expect_rows(
        [
            (1, 20000.0, 16.01, "index"),
            (2, 20000.0, 92.2, "index"),
            (3, 20000.0, 10839.0, "index"),
            (4, 20000.0, 20062.0, "scan"),
            (5, 1.9, 16.01, "scan"),
            (6, 300000.0, 160412.0, "index"),
        ]
    )


def test_more_rows_on_a_page_move_the_border(sql):
    assert only(sql, 1000, 10_000, 270) == [(9, 1100.0, 1094.7, "index")]
    assert only(sql, 1000, 10_000, 272) == [(9, 1100.0, 1102.72, "scan")]
    assert only(sql, 1000, 200_000, 272) == [(9, 3000.0, 1102.72, "index")]


def test_the_way_down_costs_also_if_nothing_is_found(sql):
    assert only(sql, 11, 50, 0) == [(9, 11.5, 12.0, "scan")]
    assert only(sql, 13, 50, 0) == [(9, 13.5, 12.0, "index")]


def test_equal_costs_mean_a_scan(sql):
    assert only(sql, 12, 0, 0) == [(9, 12.0, 12.0, "scan")]


def test_the_result_is_sorted_by_id(sql):
    mixed = sql.with_data("UPDATE searches SET id = 100 - id;")
    assert [row[0] for row in mixed.rows] == [94, 95, 96, 97, 98, 99]
