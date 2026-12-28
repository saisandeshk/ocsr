def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["guest", "block", "seat"])


def test_three_guests_have_to_move(sql):
    sql.expect_rows(
        [("Moreau", "A", 4), ("Novak", "B", 9), ("Okafor", "C", 1)], ordered=False
    )


def test_the_seat_and_the_block_have_to_belong_together(sql):
    more = sql.with_data(
        "INSERT INTO tickets VALUES (20, 'Berg', 'B', 1), (21, 'Diaz', 'C', 4), (22, 'Khan', 'C', 9);"
    )
    assert {row[0] for row in more.rows} == {"Moreau", "Novak", "Okafor"}


def test_a_seat_that_nobody_has_bought_is_not_listed(sql):
    more = sql.with_data("DELETE FROM tickets WHERE guest IN ('Novak', 'Moreau');")
    more.expect_rows([("Okafor", "C", 1)])


def test_the_guests_come_in_the_order_of_the_blocks(sql):
    more = sql.with_data(
        "DELETE FROM tickets; INSERT INTO tickets VALUES (1, 'Abel', 'C', 1), (2, 'Bird', 'B', 9), (3, 'Cole', 'A', 4);"
    )
    more.expect_rows([("Cole", "A", 4), ("Bird", "B", 9), ("Abel", "C", 1)])
