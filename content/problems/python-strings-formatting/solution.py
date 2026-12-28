def cents(price: str) -> int:
    """A price such as "19.99", "7" or "0.5" in whole cents."""
    whole, _, rest = price.partition(".")
    return int(whole) * 100 + int(rest.ljust(2, "0"))


def with_tax(amount: int, percent: int) -> int:
    """An amount in cents plus so many percent of it, rounded to whole cents,
    half a cent up."""
    return amount + (amount * percent + 50) // 100


def receipt(items: list[tuple[str, int, str]]) -> str:
    """The lines of a receipt for items (name, count, price),
    and a line with the total."""
    amounts = [count * cents(price) for _, count, price in items]
    rows = [(name, count, amount) for (name, count, _), amount in zip(items, amounts)]
    rows.append(("total", "", sum(amounts)))
    return "\n".join(
        f"{name[:12]:<12}{count:>4}{_show(amount):>10}" for name, count, amount in rows
    )


def _show(amount: int) -> str:
    return f"{amount // 100:,}.{amount % 100:02d}"
