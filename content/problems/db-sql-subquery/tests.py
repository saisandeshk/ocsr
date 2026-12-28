def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["team", "player"])


def test_the_teams_of_both_kims(sql):
    sql.expect_rows(
        [
            ("Bears", "Kim"),
            ("Bears", "Lea"),
            ("Foxes", "Kim"),
            ("Foxes", "Max"),
            ("Foxes", "Ole"),
        ],
        ordered=False,
    )


def test_a_third_kim_brings_her_team_along(sql):
    more = sql.with_data("INSERT INTO players VALUES (20, 'Kim', 'Owls');")
    assert {("Owls", "Ada"), ("Owls", "Tim"), ("Owls", "Kim")} <= set(
        more.rows
    ) and len(more.rows) == 8


def test_two_kims_in_one_team_repeat_nobody(sql):
    more = sql.with_data("INSERT INTO players VALUES (20, 'Kim', 'Foxes');")
    assert (
        more.rows.count(("Foxes", "Ole")) == 1
        and more.rows.count(("Foxes", "Kim")) == 2
    )


def test_without_a_kim_the_list_is_empty(sql):
    more = sql.with_data("DELETE FROM players WHERE name = 'Kim';")
    assert more.rows == []


def test_the_rows_are_sorted_by_team_and_player(sql):
    more = sql.with_data(
        "INSERT INTO players VALUES (20, 'Zoe', 'Bears'), (21, 'Abe', 'Foxes');"
    )
    more.expect_rows(
        [
            ("Bears", "Kim"),
            ("Bears", "Lea"),
            ("Bears", "Zoe"),
            ("Foxes", "Abe"),
            ("Foxes", "Kim"),
            ("Foxes", "Max"),
            ("Foxes", "Ole"),
        ]
    )
