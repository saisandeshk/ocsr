from _load import load_solution

unsupported = load_solution(__file__).unsupported

SOURCES = [
    "In 2021 there were 12,500 bees and 3 hives.",
    "Honey: 7.256 kg, sold for 90.",
    "No numbers here.",
]


def test_numbers_from_the_named_source_are_fine():
    assert (
        unsupported("There were 12500 bees in 2021 [1]. It gave 7.256 kg [2].", SOURCES)
        == []
    )


def test_a_number_from_another_source_is_not():
    assert unsupported("It gave 90 [1]. It gave 90 [3].", SOURCES) == ["90", "90"]


def test_without_a_source_every_number_is_reported():
    assert unsupported(
        "There were 3 hives, and 12,500 bees. All is well [1].", SOURCES
    ) == ["3", "12,500"]


def test_rounded_numbers_fit():
    assert (
        unsupported(
            "It gave 7.3 kg [2]. It gave 7 kg [2]. It gave 7.26 kg [2].", SOURCES
        )
        == []
    )
    assert unsupported(
        "It gave 7.2 kg [2]. It gave 8 kg [2]. It gave 7.25 kg [2].", SOURCES
    ) == ["7.2", "8", "7.25"]


def test_more_digits_than_the_source_has_need_support():
    assert unsupported("Exactly 90.4 [2]. Exactly 90.0 [2].", SOURCES) == ["90.4"]


def test_a_sentence_can_name_two_sources():
    assert unsupported("From 3 hives came 7.256 kg and 5 jars [1][2].", SOURCES) == [
        "5"
    ]
    assert unsupported("[2] In 2021 it was 90 [1].", SOURCES) == []


def test_marks_without_a_source_are_reported():
    assert unsupported("There were 3 hives [4]. And 3 [1] and 4 [0].", SOURCES) == [
        "3",
        "[4]",
        "4",
        "[0]",
    ]


def test_the_number_of_a_mark_is_no_number():
    assert (
        unsupported("See the text [3].", SOURCES) == []
        and unsupported("", SOURCES) == []
    )
    assert unsupported("It is 2 [1].", ["See [2] for more."]) == ["2"]


def test_a_point_inside_a_number_ends_no_sentence():
    assert unsupported("It gave 7.3 kg in 2021? Yes, 3 [1]!", SOURCES) == [
        "7.3",
        "2021",
    ]
