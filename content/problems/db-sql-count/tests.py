def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["shelter", "animals"])


def test_the_number_in_each_shelter(sql):
    sql.expect_rows(
        [("Lakeside", 0), ("Forest", 1), ("Hilltop", 2), ("Riverside", 3)],
        ordered=False,
    )


def test_animals_without_a_name_count(sql):
    more = sql.with_data(
        "INSERT INTO animals VALUES (20, 4, NULL), (21, 4, NULL), (22, 4, NULL);"
    )
    assert ("Forest", 4) in more.rows


def test_the_first_animal_makes_it_one(sql):
    more = sql.with_data("INSERT INTO animals VALUES (20, 3, 'Luna');")
    assert ("Lakeside", 1) in more.rows


def test_without_any_animal_all_numbers_are_zero(sql):
    more = sql.with_data("DELETE FROM animals;")
    more.expect_rows([("Forest", 0), ("Hilltop", 0), ("Lakeside", 0), ("Riverside", 0)])


def test_the_fewest_come_first_and_then_the_alphabet(sql):
    more = sql.with_data(
        "INSERT INTO shelters VALUES (8, 'Zenith'), (9, 'Airport'); INSERT INTO animals VALUES (20, 4, 'Tom');"
    )
    more.expect_rows(
        [
            ("Airport", 0),
            ("Lakeside", 0),
            ("Zenith", 0),
            ("Forest", 2),
            ("Hilltop", 2),
            ("Riverside", 3),
        ]
    )
