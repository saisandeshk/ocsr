def rows_to_records(header: list[str], rows: list[list[str]]) -> list[dict[str, str]]:
    """One dictionary for each row, from the name of the column to the cell."""
    ...


def record_to_text(title: str, record: dict[str, str]) -> str:
    """One line that can be understood alone: the title, and each name with its cell."""
    ...
