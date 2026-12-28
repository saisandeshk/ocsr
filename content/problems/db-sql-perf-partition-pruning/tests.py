def only(sql, from_day, to_day):
    """The number of parts and pages for a single search."""
    asked = sql.with_data(
        f"DELETE FROM searches; INSERT INTO searches VALUES (9, '{from_day}', '{to_day}');"
    )
    ((number, parts, pages),) = asked.rows
    assert number == 9
    return parts, pages


def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["id", "parts", "pages"])


def test_each_search_reads_the_parts_that_it_needs(sql):
    sql.expect_rows([(1, 1, 140), (2, 2, 230), (3, 1, 140), (4, 5, 590), (5, 0, 0)])


def test_a_part_that_is_only_touched_is_not_read(sql):
    assert only(sql, "2026-02-01", "2026-03-01") == (1, 110)
    assert only(sql, "2025-12-01", "2026-01-01") == (0, 0)
    assert only(sql, "2026-06-01", "2026-07-01") == (0, 0)


def test_one_day_in_common_is_enough(sql):
    assert only(sql, "2026-01-31", "2026-03-02") == (3, 370)
    assert only(sql, "2025-12-01", "2026-01-02") == (1, 120)


def test_a_search_can_be_larger_or_smaller_than_a_part(sql):
    assert only(sql, "2026-04-02", "2026-04-29") == (1, 130)
    assert only(sql, "2026-03-20", "2026-05-20") == (3, 360)
    assert only(sql, "2000-01-01", "2100-01-01") == (5, 590)


def test_a_gap_between_the_parts_is_no_problem(sql):
    gap = sql.with_data("DELETE FROM parts WHERE name = 'orders_2026_03';")
    assert gap.rows == [(1, 0, 0), (2, 2, 230), (3, 0, 0), (4, 4, 450), (5, 0, 0)]
