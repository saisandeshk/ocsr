def multiply(a: list[int], b: list[int], top: int) -> list[int]:
    """The product of two sums of powers of x, up to x^top.

    Entry k stands in front of x^k.
    """
    product = [0] * (top + 1)
    for i, p in enumerate(a[: top + 1]):
        for j, q in enumerate(b[: top + 1 - i]):
            product[i + j] += p * q
    return product


def ways(amount: int, coins: list[int]) -> int:
    """In how many ways this amount can be paid with any number of each of the coins."""
    total = [1] + [0] * amount
    for coin in coins:
        one_kind = [int(k % coin == 0) for k in range(amount + 1)]
        total = multiply(total, one_kind, amount)
    return total[amount]
