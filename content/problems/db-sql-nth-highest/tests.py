def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["lot", "price"])


def test_the_price_of_each_lot(sql):
    sql.expect_rows(
        [("Clock", 75), ("Vase", 60), ("Map", None), ("Stool", None)], ordered=False
    )


def test_two_equal_highest_bids_set_the_price(sql):
    more = sql.with_data("INSERT INTO bids VALUES (20, 1, 90), (21, 1, 90);")
    assert ("Clock", 90) in more.rows


def test_a_higher_bid_moves_the_price_up(sql):
    more = sql.with_data("INSERT INTO bids VALUES (20, 1, 500), (21, 3, 10);")
    assert ("Clock", 90) in more.rows and ("Map", 10) in more.rows


def test_every_lot_appears_even_without_bids(sql):
    more = sql.with_data("DELETE FROM bids;")
    more.expect_rows([("Clock", None), ("Vase", None), ("Map", None), ("Stool", None)])


def test_the_lots_come_in_the_order_of_their_numbers(sql):
    more = sql.with_data(
        "INSERT INTO lots VALUES (9, 'Atlas'), (7, 'Zither'); INSERT INTO bids VALUES (20, 9, 5), (21, 9, 3);"
    )
    assert [row[0] for row in more.rows] == [
        "Clock",
        "Vase",
        "Map",
        "Stool",
        "Zither",
        "Atlas",
    ]
    assert more.rows[-1] == ("Atlas", 3)
