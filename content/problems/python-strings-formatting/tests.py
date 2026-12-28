from decimal import ROUND_HALF_UP, Decimal

from _load import load_solution

mod = load_solution(__file__)
cents, with_tax, receipt = mod.cents, mod.with_tax, mod.receipt


def test_prices_with_two_one_and_no_digits():
    assert [cents(p) for p in ("2.35", "0.5", "7", "0.05", "104.50")] == [
        235,
        50,
        700,
        5,
        10_450,
    ]


def test_every_price_up_to_a_hundred_is_exact():
    assert [cents(f"{c // 100}.{c % 100:02d}") for c in range(10_000)] == list(
        range(10_000)
    )
    assert type(cents("3")) is int


def test_an_amount_too_large_for_a_float():
    assert cents("90071992547409.93") == 9007199254740993


def test_half_a_cent_goes_up():
    # 7 % of 50 is 3.5, 5 % of 10 is 0.5, 19 % of 250 is 47.5
    assert [with_tax(50, 7), with_tax(10, 5), with_tax(250, 19)] == [54, 11, 298]


def test_tax_agrees_with_exact_decimals():
    for amount in range(0, 3000, 7):
        for percent in (0, 7, 19, 25):
            tax = (Decimal(amount) * percent / 100).quantize(Decimal(1), ROUND_HALF_UP)
            assert with_tax(amount, percent) == amount + int(tax)


def test_the_columns_of_a_receipt():
    want = "tea            3      7.05\nlamp           1     19.99\ntotal                27.04"
    assert receipt([("tea", 3, "2.35"), ("lamp", 1, "19.99")]) == want


def test_thousands_and_small_amounts():
    lines = receipt([("car", 1, "1234567.5"), ("nail", 1, "0.05")]).split("\n")
    assert [line[16:] for line in lines] == [
        "1,234,567.50".rjust(10),
        "      0.05",
        "1,234,567.55".rjust(10),
    ]


def test_long_names_do_not_move_the_columns():
    lines = receipt([("a very long name indeed", 10, "1"), ("b", 2, "1.1")]).split("\n")
    assert lines[0] == "a very long   10     10.00" and {
        len(line) for line in lines
    } == {26}


def test_no_items_leave_only_the_total():
    assert receipt([]) == "total                 0.00"
