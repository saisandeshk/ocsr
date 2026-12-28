def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["room", "guest"])


def test_all_rooms_with_the_guest_of_tonight(sql):
    sql.expect_rows(
        [("Attic", None), ("Blue", "Lopez"), ("Garden", None), ("Tower", "Haas")],
        ordered=False,
    )


def test_a_room_that_was_never_booked_is_free(sql):
    more = sql.with_data("INSERT INTO rooms VALUES (9, 'Cellar');")
    assert ("Cellar", None) in more.rows and len(more.rows) == 5


def test_a_room_with_guests_on_all_other_nights_is_free(sql):
    more = sql.with_data(
        "INSERT INTO bookings VALUES (20, 3, '2026-05-02', 'Roy'), (21, 3, '2026-05-03', 'Roy'), (22, 3, '2026-05-05', 'Sand');"
    )
    more.expect_rows(
        [("Attic", None), ("Blue", "Lopez"), ("Garden", None), ("Tower", "Haas")],
        ordered=False,
    )


def test_a_new_booking_for_tonight_fills_the_room(sql):
    more = sql.with_data("INSERT INTO bookings VALUES (20, 2, '2026-05-04', 'Mori');")
    assert ("Garden", "Mori") in more.rows and len(more.rows) == 4


def test_the_rooms_come_in_alphabetical_order(sql):
    more = sql.with_data("INSERT INTO rooms VALUES (8, 'Zebra'), (9, 'Alcove');")
    assert [row[0] for row in more.rows] == [
        "Alcove",
        "Attic",
        "Blue",
        "Garden",
        "Tower",
        "Zebra",
    ]
