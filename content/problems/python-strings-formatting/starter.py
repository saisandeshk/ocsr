def cents(price: str) -> int:
    """A price such as "19.99", "7" or "0.5" in whole cents."""
    ...


def with_tax(amount: int, percent: int) -> int:
    """An amount in cents plus so many percent of it, rounded to whole cents,
    half a cent up."""
    ...


def receipt(items: list[tuple[str, int, str]]) -> str:
    """The lines of a receipt for items (name, count, price),
    and a line with the total."""
    ...
