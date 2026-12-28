def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["name", "megabytes"])


def test_the_three_tables_that_may_go(sql):
    sql.expect_rows(
        [("tmp_2025_03", 900), ("tmp_import", 120), ("TMP_users", 45)], ordered=False
    )


def test_an_underscore_is_no_other_character(sql):
    more = sql.with_data(
        "INSERT INTO catalog VALUES (20, 'tmpfiles', 1), (21, 'tmp1', 2), (22, 'tmp-old', 3), (23, 'tmp', 4), (24, 'TMPX_a', 5);"
    )
    assert {row[0] for row in more.rows} == {"tmp_2025_03", "tmp_import", "TMP_users"}


def test_large_and_small_letters_are_the_same(sql):
    more = sql.with_data(
        "INSERT INTO catalog VALUES (20, 'Tmp_Backup', 1), (21, 'tMP_x', 2);"
    )
    assert {"Tmp_Backup", "tMP_x"} <= {row[0] for row in more.rows}


def test_only_the_beginning_of_the_name_counts(sql):
    more = sql.with_data(
        "INSERT INTO catalog VALUES (20, 'a_tmp_', 1), (21, ' tmp_b', 2);"
    )
    assert len(more.rows) == 3


def test_the_largest_come_first(sql):
    more = sql.with_data(
        "INSERT INTO catalog VALUES (20, 'tmp_a', 1000), (21, 'tmp_z', 200), (22, 'tmp_m', 3);"
    )
    assert [row[1] for row in more.rows] == [1000, 900, 200, 120, 45, 3]
