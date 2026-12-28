def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["part", "pieces"])


def test_everything_that_is_in_a_bicycle(sql):
    sql.expect_rows(
        [("Bolt", 8), ("Frame", 1), ("Hub", 2), ("Spoke", 64), ("Wheel", 2)],
        ordered=False,
    )


def test_one_more_level_is_found_as_well(sql):
    more = sql.with_data(
        "INSERT INTO parts VALUES ('Bolt', 'Washer', 3), ('Washer', 'Gram of steel', 5);"
    )
    assert ("Washer", 24) in more.rows and ("Gram of steel", 120) in more.rows


def test_parts_of_other_products_do_not_appear(sql):
    more = sql.with_data(
        "INSERT INTO parts VALUES ('Box', 'Board', 5), ('Sledge', 'Bolt', 90), ('Garage', 'Bicycle', 3);"
    )
    more.expect_rows(
        [("Bolt", 8), ("Frame", 1), ("Hub", 2), ("Spoke", 64), ("Wheel", 2)],
        ordered=False,
    )


def test_a_part_in_three_places_has_one_sum(sql):
    more = sql.with_data(
        "INSERT INTO parts VALUES ('Bicycle', 'Bolt', 4), ('Wheel', 'Bolt', 2);"
    )
    assert [row for row in more.rows if row[0] == "Bolt"] == [
        ("Bolt", 4 + 4 + 2 * 2 + 2 * 2)
    ]


def test_the_parts_come_in_alphabetical_order(sql):
    more = sql.with_data(
        "INSERT INTO parts VALUES ('Bicycle', 'Saddle', 1), ('Frame', 'Axle', 1);"
    )
    assert [row[0] for row in more.rows] == [
        "Axle",
        "Bolt",
        "Frame",
        "Hub",
        "Saddle",
        "Spoke",
        "Wheel",
    ]
