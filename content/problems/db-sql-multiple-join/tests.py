def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["project", "raised", "spent"])


def test_one_row_for_each_project(sql):
    sql.expect_rows(
        [("Choir", 80, 0), ("Library", 0, 40), ("Playground", 300, 150)], ordered=False
    )


def test_more_bills_do_not_make_more_donations(sql):
    more = sql.with_data(
        "INSERT INTO bills VALUES (20, 1, 1), (21, 1, 2), (22, 3, 5), (23, 3, 6), (24, 3, 7);"
    )
    more.expect_rows(
        [("Choir", 80, 18), ("Library", 0, 40), ("Playground", 300, 153)], ordered=False
    )


def test_equal_amounts_all_count(sql):
    more = sql.with_data(
        "INSERT INTO donations VALUES (20, 2, 10), (21, 2, 10), (22, 2, 10); INSERT INTO bills VALUES (20, 2, 40), (21, 2, 40);"
    )
    assert ("Library", 30, 120) in more.rows


def test_a_project_without_anything_stays(sql):
    more = sql.with_data("INSERT INTO projects VALUES (9, 'Garden');")
    assert ("Garden", 0, 0) in more.rows and len(more.rows) == 4


def test_the_projects_come_in_alphabetical_order(sql):
    more = sql.with_data("INSERT INTO projects VALUES (8, 'Zoo'), (9, 'Archive');")
    assert [row[0] for row in more.rows] == [
        "Archive",
        "Choir",
        "Library",
        "Playground",
        "Zoo",
    ]
