from _load import load_solution

mod = load_solution(__file__)
rows_to_records, record_to_text = mod.rows_to_records, mod.record_to_text


def test_each_cell_gets_the_name_of_its_column():
    got = rows_to_records(
        ["city", "people"], [["Bern", "134,794"], ["Basel", "173,863"]]
    )
    assert got == [
        {"city": "Bern", "people": "134,794"},
        {"city": "Basel", "people": "173,863"},
    ]


def test_a_short_row_has_no_entry_for_what_is_missing():
    assert rows_to_records(["a", "b", "c"], [["1"], ["1", "2"], []]) == [
        {"a": "1"},
        {"a": "1", "b": "2"},
        {},
    ]


def test_a_long_row_loses_what_has_no_name():
    assert rows_to_records(["a", "b"], [["1", "2", "3", "4"]]) == [{"a": "1", "b": "2"}]


def test_a_table_without_rows_gives_no_records():
    assert rows_to_records(["a", "b"], []) == []


def test_a_line_names_the_table_and_every_cell():
    record = {"region": "North", "2023": "80", "2024": "75"}
    assert record_to_text("Staff", record) == "Staff. region: North, 2023: 80, 2024: 75"
    assert record_to_text("Prices in euros", {"tea": "3"}) == "Prices in euros. tea: 3"


def test_empty_cells_are_not_mentioned_but_zeros_are():
    record = {"region": "West", "2023": "", "2024": "0", "note": ""}
    assert record_to_text("Staff", record) == "Staff. region: West, 2024: 0"
    assert record_to_text("Staff", {"2023": "", "2024": "5"}) == "Staff. 2024: 5"


def test_records_and_rows_stay_as_they_were():
    header, rows = ["a", "b"], [["1", ""], ["2", "x"]]
    records = rows_to_records(header, rows)
    lines = [record_to_text("T", r) for r in records]
    assert lines == ["T. a: 1", "T. a: 2, b: x"]
    assert (
        records[0] == {"a": "1", "b": ""}
        and rows == [["1", ""], ["2", "x"]]
        and header == ["a", "b"]
    )
