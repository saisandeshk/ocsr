from _load import load_solution

shorten = load_solution(__file__).shorten


def lines(n, length=9):
    return "\n".join(f"{i:0{length}}" for i in range(n))


def test_a_short_text_stays_as_it_is():
    assert (
        shorten("a\nb\n", 60) == "a\nb\n" and shorten("x" * 60, 60, width=5) == "x" * 60
    )


def test_long_lines_are_cut_first():
    assert shorten("a" * 100 + "\nend", 60, width=10) == "a" * 9 + "…\nend"


def test_what_just_fits_is_left_alone():
    # The first line has exactly the width.
    got = shorten("a" * 10 + "\n" + "b" * 100, 60, width=10)
    assert got == "a" * 10 + "\n" + "b" * 9 + "…"
    # After the cut there are 50 + 1 + 9 characters.
    got = shorten("a" * 100 + "\n" + "b" * 9, 60, width=50)
    assert got == "a" * 49 + "…\n" + "b" * 9


def test_the_middle_is_left_out_and_counted():
    # Lines of 9 letters and a break. A quarter of 100 is room for two at the start.
    got = shorten(lines(1000), 100).split("\n")
    assert got == [
        "000000000",
        "000000001",
        "[… 993 lines left out …]",
        *(f"{i:09}" for i in range(995, 1000)),
    ]


def test_it_is_never_longer_than_allowed_and_as_long_as_possible():
    for n in (40, 101, 1005, 20_000):
        for most in (60, 77, 150, 333):
            got = shorten(lines(n), most).split("\n")
            assert len("\n".join(got)) <= most
            at = next(i for i, x in enumerate(got) if x.startswith("[…"))
            left_out = int(got[at].split()[1])
            assert left_out == n - (len(got) - 1)
            # With one more line from the end it would be too long.
            more = [
                *got[:at],
                f"[… {left_out - 1} lines left out …]",
                f"{n - (len(got) - at):09}",
                *got[at + 1 :],
            ]
            assert len("\n".join(more)) > most
            assert sum(len(x) + 1 for x in got[:at]) <= most / 4


def test_the_last_line_is_worth_more_than_the_first():
    text = "start\n" + "\n".join(["noise " * 5] * 500) + "\nError: no such file"
    got = shorten(text, 90)
    assert got.startswith("start\n[…") and got.endswith("\nError: no such file")


def test_a_line_break_at_the_end_is_an_empty_line():
    got = shorten(lines(100) + "\n", 80)
    assert got.endswith("000000099\n")


def test_one_endless_line_is_not_lost():
    got = shorten("x" * 100_000 + "\nok", 300)
    assert got == "x" * 199 + "…\nok"


def test_if_nothing_fits_only_the_number_is_left():
    assert shorten("\n".join(["y" * 90] * 40), 60) == "[… 40 lines left out …]"
