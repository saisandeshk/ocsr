def test_the_columns_have_the_right_names(sql):
    sql.expect_columns(["tbl", "col"])


def test_two_references_have_no_index(sql):
    sql.expect_rows([("lines", "product"), ("orders", "customer")])


def test_an_index_that_begins_with_the_column_helps(sql):
    good = sql.with_data(
        "CREATE INDEX a ON orders (customer); CREATE INDEX b ON lines (product, amount);"
    )
    assert good.rows == []


def test_an_index_in_which_it_comes_second_does_not(sql):
    other = sql.with_data(
        "CREATE INDEX a ON lines (amount, product); CREATE INDEX b ON orders (day, id, customer);"
    )
    assert other.rows == [("lines", "product"), ("orders", "customer")]


def test_without_its_index_a_reference_turns_up(sql):
    assert ("payments", "purchase") in sql.with_data(
        "DROP INDEX payments_by_purchase;"
    ).rows


def test_tables_that_are_new_are_found_as_well(sql):
    new = """CREATE TABLE reviews (id INTEGER PRIMARY KEY, writer INTEGER REFERENCES customers (id),
             product INTEGER REFERENCES products (id), about TEXT);
             CREATE INDEX reviews_by_text ON reviews (about);"""
    rows = sql.with_data(new).rows
    assert rows == [
        ("lines", "product"),
        ("orders", "customer"),
        ("reviews", "product"),
        ("reviews", "writer"),
    ]


def test_an_index_of_another_table_is_no_help(sql):
    # Both tables have a column of the same name, and only one of them has the index.
    new = "CREATE TABLE gifts (id INTEGER PRIMARY KEY, purchase INTEGER REFERENCES orders (id));"
    assert ("gifts", "purchase") in sql.with_data(new).rows


def test_columns_without_a_reference_do_not_count(sql):
    new = "CREATE TABLE notes (id INTEGER PRIMARY KEY, customer INTEGER, text TEXT);"
    assert all(table != "notes" for table, _ in sql.with_data(new).rows)
