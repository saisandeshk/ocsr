def rows_to_records(header: list[str], rows: list[list[str]]) -> list[dict[str, str]]:
    """One dictionary for each row, from the name of the column to the cell."""
    return [dict(zip(header, row)) for row in rows]


def record_to_text(title: str, record: dict[str, str]) -> str:
    """One line that can be understood alone: the title, and each name with its cell."""
    return f"{title}. " + ", ".join(
        f"{name}: {cell}" for name, cell in record.items() if cell != ""
    )
