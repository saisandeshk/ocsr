def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["parcel", "weight"])


def test_the_parcels_for_two_people(sql):
    sql.expect_rows([(2, "12.5"), (3, "10"), (5, "100")], ordered=False)


def test_a_light_parcel_with_a_large_first_digit(sql):
    more = sql.with_data(
        "INSERT INTO parcels VALUES (20, '8'), (21, '9.99'), (22, '99');"
    )
    assert [row for row in more.rows if row[0] >= 20] == [(22, "99")]


def test_a_heavy_parcel_with_a_small_first_digit(sql):
    more = sql.with_data(
        "INSERT INTO parcels VALUES (20, '1000'), (21, '10.0'), (22, '1.5');"
    )
    assert [row for row in more.rows if row[0] >= 20] == [(20, "1000"), (21, "10.0")]


def test_the_part_behind_the_point_counts(sql):
    more = sql.with_data(
        "INSERT INTO parcels VALUES (20, '9.5'), (21, '9.7'), (22, '10.01');"
    )
    assert [row[0] for row in more.rows if row[0] >= 20] == [22]


def test_the_parcels_come_in_order(sql):
    more = sql.with_data(
        "INSERT INTO parcels VALUES (12, '40'), (9, '41'), (30, '42'), (21, '11');"
    )
    assert [row[0] for row in more.rows] == [2, 3, 5, 9, 12, 21, 30]
