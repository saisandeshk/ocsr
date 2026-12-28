from _load import load_solution

decode_bio = load_solution(__file__).decode_bio


def test_two_names_with_a_word_between_them():
    assert decode_bio(["B-PER", "I-PER", "O", "B-LOC", "O"]) == [
        ("PER", 0, 2),
        ("LOC", 3, 4),
    ]


def test_a_name_at_the_end_is_closed():
    assert decode_bio(["O", "B-LOC", "I-LOC"]) == [("LOC", 1, 3)]
    assert decode_bio(["B-LOC"]) == [("LOC", 0, 1)]


def test_no_names_and_no_words():
    assert decode_bio(["O", "O"]) == []
    assert decode_bio([]) == []


def test_a_beginning_splits_two_names_of_one_type():
    assert decode_bio(["B-PER", "B-PER", "I-PER"]) == [("PER", 0, 1), ("PER", 1, 3)]


def test_a_stray_inside_begins_a_name():
    assert decode_bio(["O", "I-ORG", "I-ORG", "O"]) == [("ORG", 1, 3)]
    assert decode_bio(["I-ORG"]) == [("ORG", 0, 1)]


def test_an_inside_of_another_type_begins_a_name():
    assert decode_bio(["B-PER", "I-LOC", "I-LOC", "I-PER"]) == [
        ("PER", 0, 1),
        ("LOC", 1, 3),
        ("PER", 3, 4),
    ]


def test_an_outside_really_ends_a_name():
    # The second I-PER has the type of the name before the O, but that name is over.
    assert decode_bio(["B-PER", "O", "I-PER", "I-PER"]) == [
        ("PER", 0, 1),
        ("PER", 2, 4),
    ]


def test_a_type_may_have_a_hyphen():
    assert decode_bio(["B-GEO-CITY", "I-GEO-CITY", "I-GEO-SEA"]) == [
        ("GEO-CITY", 0, 2),
        ("GEO-SEA", 2, 3),
    ]


def test_the_places_work_as_slices():
    words = "Ada Lovelace met Charles Babbage in London".split()
    tags = ["B-PER", "I-PER", "O", "B-PER", "I-PER", "O", "B-LOC"]
    names = [" ".join(words[start:end]) for _, start, end in decode_bio(tags)]
    assert names == ["Ada Lovelace", "Charles Babbage", "London"]


def test_writing_tags_for_names_and_reading_them_back():
    names = [
        ("PER", 0, 3),
        ("PER", 3, 4),
        ("LOC", 6, 8),
        ("ORG", 8, 9),
        ("LOC", 11, 12),
    ]
    tags = ["O"] * 12
    for kind, start, end in names:
        tags[start:end] = [f"B-{kind}"] + [f"I-{kind}"] * (end - start - 1)
    assert decode_bio(tags) == names


def test_the_list_of_tags_stays_as_it_was():
    tags = ["B-PER", "I-PER", "O"]
    decode_bio(tags)
    assert tags == ["B-PER", "I-PER", "O"]
