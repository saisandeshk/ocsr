def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["product", "cents", "shop"])


def test_the_two_best_prices_of_each_product(sql):
    sql.expect_rows(
        [
            ("Kettle", 1500, "Nord"),
            ("Kettle", 1800, "Kubo"),
            ("Kettle", 1800, "Pax"),
            ("Lamp", 2000, "Kubo"),
            ("Lamp", 2000, "Nord"),
            ("Lamp", 2000, "Vito"),
            ("Lamp", 2300, "Pax"),
        ]
    )


def test_many_shops_with_the_lowest_price_hide_nothing(sql):
    more = sql.with_data(
        "INSERT INTO offers VALUES (20, 'Lamp', 'Aro', 2000), (21, 'Lamp', 'Bix', 2000), (22, 'Lamp', 'Cor', 2300);"
    )
    assert [row[1:] for row in more.rows if row[0] == "Lamp"][-2:] == [
        (2300, "Cor"),
        (2300, "Pax"),
    ]


def test_a_single_price_is_all_there_is(sql):
    more = sql.with_data(
        "INSERT INTO offers VALUES (20, 'Mug', 'Pax', 700), (21, 'Mug', 'Aro', 700);"
    )
    assert [row for row in more.rows if row[0] == "Mug"] == [
        ("Mug", 700, "Aro"),
        ("Mug", 700, "Pax"),
    ]


def test_a_cheaper_offer_pushes_the_others_out(sql):
    more = sql.with_data("INSERT INTO offers VALUES (20, 'Kettle', 'Aro', 900);")
    assert [row[1:] for row in more.rows if row[0] == "Kettle"] == [
        (900, "Aro"),
        (1500, "Nord"),
    ]


def test_the_prices_of_other_products_do_not_matter(sql):
    more = sql.with_data(
        "INSERT INTO offers VALUES (20, 'Pen', 'Pax', 100), (21, 'Pen', 'Aro', 120), (22, 'Pen', 'Bix', 90);"
    )
    assert len(more.rows) == 9 and [row[1] for row in more.rows if row[0] == "Pen"] == [
        90,
        100,
    ]
