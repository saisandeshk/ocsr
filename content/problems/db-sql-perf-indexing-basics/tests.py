def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["sent", "author", "text"])


def test_the_three_newest_messages_come_first(sql):
    sql.expect_rows(
        [
            ("2026-03-02 18:20", "Ben", "Rain tomorrow"),
            ("2026-03-02 07:45", "Ana", "Thank you"),
            ("2026-03-01 10:15", "Cleo", "I have two"),
        ]
    )


def test_the_room_is_searched_and_not_scanned(sql):
    plan = sql.plan()
    assert not any("SCAN" in line for line in plan), (
        f"the plan goes through everything: {plan}"
    )
    assert any("SEARCH messages USING" in line for line in plan), (
        f"the plan does not use an index: {plan}"
    )


def test_nothing_has_to_be_sorted(sql):
    plan = sql.plan()
    assert not any("TEMP B-TREE" in line for line in plan), f"the plan sorts: {plan}"


def test_the_index_uses_both_columns_for_a_room_since_a_time(sql):
    plan = sql.plan(
        "SELECT text FROM messages WHERE room = 'music' AND sent >= '2026-03-02'"
    )
    assert len(plan) == 1 and "(room=? AND sent>?)" in plan[0], f"the plan is {plan}"


def test_there_is_one_index(sql):
    assert len(sql.index_columns("messages")) == 1


def test_a_message_that_was_entered_late_stands_at_its_time(sql):
    late = "INSERT INTO messages VALUES (10, 'garden', '2026-03-02 09:00', 'Gil', 'Seeds?')"
    other = (
        "INSERT INTO messages VALUES (11, 'music', '2026-03-09 09:00', 'Gil', 'La la')"
    )
    assert [row[1] for row in sql.with_data(f"{late}; {other};").rows] == [
        "Ben",
        "Gil",
        "Ana",
    ]


def test_a_room_can_have_fewer_messages(sql):
    few = sql.with_data("DELETE FROM messages WHERE room = 'garden' AND id > 3;")
    assert [row[1] for row in few.rows] == ["Cleo", "Ana"]
