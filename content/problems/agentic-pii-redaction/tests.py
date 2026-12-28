from _load import load_solution

Mask = load_solution(__file__).Mask

CARD = "4111 1111 1111 1111"


def test_each_kind_has_its_own_numbers():
    got = Mask().hide(f"a@x.org, b@x.org, {CARD}, +1 555 123 4567")
    assert got == "[EMAIL_1], [EMAIL_2], [CARD_1], [PHONE_1]"


def test_the_same_value_has_the_same_name():
    mask = Mask()
    assert mask.hide("a@x.org b@x.org A@X.org") == "[EMAIL_1] [EMAIL_2] [EMAIL_1]"
    assert mask.hide("c@x.org and B@x.org") == "[EMAIL_3] and [EMAIL_2]"
    assert mask.hide(f"{CARD}, 4111111111111111") == "[CARD_1], [CARD_1]"
    assert mask.hide("+49 30-1234567 or +49301234567") == "[PHONE_1] or [PHONE_1]"


def test_a_hyphen_in_an_address_counts():
    assert Mask().hide("a-b@x.org ab@x.org") == "[EMAIL_1] [EMAIL_2]"


def test_only_right_check_digits_are_cards():
    for number in ("5500 0000 0000 0004", "340000000000009", "6011-0000-0000-0004"):
        assert Mask().hide(number) == "[CARD_1]", number
    for number in ("4111 1111 1111 1112", "1411 1111 1111 1111", "1234567890123"):
        assert Mask().hide(number) == number, number


def test_a_number_that_is_no_card_uses_up_no_name():
    assert (
        Mask().hide(f"4111 1111 1111 1112, {CARD}") == "4111 1111 1111 1112, [CARD_1]"
    )


def test_values_come_back_as_first_written():
    mask = Mask()
    text = f"Ana@x.org paid {CARD}."
    assert mask.show(mask.hide(text)) == text
    assert mask.show(mask.hide("ana@x.org")) == "Ana@x.org"


def test_unknown_names_stay():
    mask = Mask()
    mask.hide("a@x.org")
    assert (
        mask.show("[EMAIL_1] [EMAIL_2] [CARD_1] [1]")
        == "a@x.org [EMAIL_2] [CARD_1] [1]"
    )


def test_ten_and_more_are_not_mixed_up():
    mask = Mask()
    people = [f"p{i}@x.org" for i in range(1, 13)]
    hidden = mask.hide(" ".join(people))
    assert hidden.split()[-1] == "[EMAIL_12]" and mask.show(hidden) == " ".join(people)


def test_two_masks_know_nothing_of_each_other():
    one, two = Mask(), Mask()
    one.hide("a@x.org")
    assert two.show("[EMAIL_1]") == "[EMAIL_1]" and two.hide("b@x.org") == "[EMAIL_1]"
    assert one.show("[EMAIL_1]") == "a@x.org"


def test_a_text_without_any_stays():
    assert (
        Mask().hide("Order 12345 of 2024-05-01, room 4, @home")
        == "Order 12345 of 2024-05-01, room 4, @home"
    )
