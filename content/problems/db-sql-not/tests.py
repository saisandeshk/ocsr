def test_the_column_has_the_right_name(sql):
    sql.expect_columns(["plant"])


def test_the_two_thirsty_plants(sql):
    sql.expect_rows([("Cactus",), ("Palm",)], ordered=False)


def test_more_empty_entries_change_nothing(sql):
    more = sql.with_data(
        "INSERT INTO waterings VALUES (20, NULL, '2026-05-08'), (21, NULL, '2026-05-08');"
    )
    more.expect_rows([("Cactus",), ("Palm",)], ordered=False)


def test_a_plant_that_gets_water_leaves_the_list(sql):
    more = sql.with_data(
        "INSERT INTO waterings VALUES (20, 4, '2026-05-08'), (21, 4, '2026-05-08');"
    )
    more.expect_rows([("Palm",)])


def test_without_any_entry_all_plants_are_listed_in_order(sql):
    more = sql.with_data("DELETE FROM waterings;")
    more.expect_rows([("Cactus",), ("Fern",), ("Ivy",), ("Orchid",), ("Palm",)])


def test_the_number_of_the_entry_is_not_the_one_of_the_plant(sql):
    more = sql.with_data(
        "INSERT INTO plants VALUES (20, 'Aloe'), (21, 'Yucca'); INSERT INTO waterings VALUES (20, 21, '2026-05-08');"
    )
    more.expect_rows([("Aloe",), ("Cactus",), ("Palm",)])
