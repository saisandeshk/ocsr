def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["product_id", "price", "version"])


def test_the_highest_version_of_each_product_is_kept(sql):
    sql.expect_rows([(1, 1990, 3), (2, 650, 4), (3, 1150, 2), (4, 75, 8)])


def test_the_table_itself_is_up_to_date(sql):
    stored = sql.with_data("").run(
        "SELECT product_id, price, version FROM cache ORDER BY product_id"
    )
    assert stored == [(1, 1990, 3), (2, 650, 4), (3, 1150, 2), (4, 75, 8)]


def test_the_order_of_arrival_does_not_matter(sql):
    assert sql.with_data("UPDATE messages SET id = -id;").rows == sql.rows


def test_messages_that_arrive_twice_change_nothing(sql):
    twice = "INSERT INTO messages (product_id, price, version) SELECT product_id, price, version FROM messages ORDER BY id DESC;"
    assert sql.with_data(twice).rows == sql.rows


def test_a_lower_price_can_be_the_newer_one(sql):
    cheaper = sql.with_data(
        "INSERT INTO messages VALUES (7, 1, 90, 5), (8, 4, 9999, 7), (9, 2, 700, 2);"
    )
    assert cheaper.rows == [(1, 90, 5), (2, 650, 4), (3, 1150, 2), (4, 75, 8)]


def test_both_tables_can_be_empty(sql):
    assert sql.with_data("DELETE FROM messages;").rows == [
        (1, 1990, 3),
        (2, 500, 1),
        (4, 75, 8),
    ]
    assert sql.with_data("DELETE FROM cache;").rows == [
        (1, 1790, 2),
        (2, 650, 4),
        (3, 1150, 2),
    ]
