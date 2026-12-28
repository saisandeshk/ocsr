def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["event", "place", "athlete", "seconds"])


def test_the_medals_of_both_events(sql):
    sql.expect_rows(
        [
            ("100 m", 1, "Adu", 10.1),
            ("100 m", 1, "Bek", 10.1),
            ("100 m", 3, "Cho", 10.3),
            ("200 m", 1, "Adu", 20.5),
            ("200 m", 2, "Eze", 20.9),
            ("200 m", 2, "Fry", 20.9),
            ("200 m", 2, "Gil", 20.9),
        ]
    )


def test_an_event_without_ties(sql):
    more = sql.with_data(
        "DELETE FROM results; INSERT INTO results VALUES (1, 'Mile', 'A', 260), (2, 'Mile', 'B', 250), (3, 'Mile', 'C', 270), (4, 'Mile', 'D', 240);"
    )
    more.expect_rows(
        [("Mile", 1, "D", 240.0), ("Mile", 2, "B", 250.0), ("Mile", 3, "A", 260.0)]
    )


def test_a_tie_at_the_third_place_gives_two_bronze_medals(sql):
    more = sql.with_data("INSERT INTO results VALUES (20, '100 m', 'Zed', 10.3);")
    assert [row[1:3] for row in more.rows if row[0] == "100 m"] == [
        (1, "Adu"),
        (1, "Bek"),
        (3, "Cho"),
        (3, "Zed"),
    ]


def test_three_golds_leave_nothing_for_the_others(sql):
    more = sql.with_data("INSERT INTO results VALUES (20, '100 m', 'Zed', 10.1);")
    assert [row[1] for row in more.rows if row[0] == "100 m"] == [1, 1, 1]


def test_a_new_event_has_places_of_its_own(sql):
    more = sql.with_data("INSERT INTO results VALUES (20, '60 m', 'Cho', 6.6);")
    assert ("60 m", 1, "Cho", 6.6) in more.rows and (
        "100 m",
        3,
        "Cho",
        10.3,
    ) in more.rows
