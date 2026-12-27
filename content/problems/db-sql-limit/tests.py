def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["id", "title", "votes"])


def test_the_second_page(sql):
    sql.expect_rows([(5, "New chairs", 7), (3, "More plants", 7), (4, "Quiet room", 6)])


def test_with_equal_votes_the_newer_ones_come_first(sql):
    more = sql.with_data("UPDATE ideas SET votes = 7;")
    assert [row[0] for row in more.rows] == [5, 4, 3]


def test_a_new_favorite_moves_everything_by_one(sql):
    more = sql.with_data("INSERT INTO ideas VALUES (20, 'A dog', 99);")
    assert [row[0] for row in more.rows] == [7, 5, 3]


def test_the_last_page_may_be_short(sql):
    more = sql.with_data("DELETE FROM ideas WHERE id IN (3, 4, 5, 8);")
    more.expect_rows([(1, "Bike racks", 5)])


def test_with_three_ideas_the_second_page_is_empty(sql):
    more = sql.with_data("DELETE FROM ideas WHERE id > 3;")
    assert more.rows == []
