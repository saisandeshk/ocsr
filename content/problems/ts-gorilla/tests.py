import math
import random
import struct

from _load import load_solution

mod = load_solution(__file__)
pack, unpack = mod.pack, mod.unpack


def raw(value):
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def number(bits):
    return struct.unpack(">d", struct.pack(">Q", bits))[0]


def test_the_first_value_is_written_as_it_is():
    assert pack([]) == "" and unpack("", 0) == []
    assert pack([1.0]) == f"{raw(1.0):064b}"


def test_an_equal_neighbor_costs_one_bit():
    code = pack([7.25] * 5)
    assert len(code) == 68 and code[64:] == "0000"


def test_a_new_window_says_where_it_lies():
    # 1.0 is 0011 1111 1111 0000 ..., and 1.5 has one more bit, after 12 others.
    assert pack([1.0, 1.5])[64:] == "11" + "01100" + "000000" + "1"
    # 1.25 has its bit at place 13, and 1.75 both of them.
    assert pack([1.0, 1.75])[64:] == "11" + "01100" + "000001" + "11"


def test_a_window_is_used_again_and_stays_as_it_is():
    code = pack([1.0, 1.75, 1.5, 1.5, 1.0])[64:]
    first = "11" + "01100" + "000001" + "11"
    # The next differences are 01 and 10 in the same window.
    # Then a new one is not needed.
    assert code == first + "10" + "01" + "0" + "10" + "10"


def test_what_leaves_the_window_opens_a_new_one():
    code = pack([1.0, 1.5, 1.75])[64:]
    assert code == "11" + "01100" + "000000" + "1" + "11" + "01101" + "000000" + "1"


def test_many_zeros_at_the_front_count_as_31():
    a, b = number(0), number(0b101)
    assert pack([a, b])[64:] == "11" + "11111" + f"{32:06b}" + "0" * 30 + "101"


def test_a_window_may_be_as_long_as_the_number():
    a, b = number(0), number(2**63 + 1)
    code = pack([a, b])
    assert code[64:77] == "11" + "00000" + "111111" and len(code) == 64 + 13 + 64
    assert [raw(v) for v in unpack(code, 2)] == [0, 2**63 + 1]


def test_strange_numbers_come_back_with_all_their_bits():
    values = [
        0.0,
        -0.0,
        math.inf,
        -math.inf,
        math.nan,
        5e-324,
        1.7976931348623157e308,
        0.1,
    ]
    back = unpack(pack(values), len(values))
    assert [raw(v) for v in back] == [raw(v) for v in values]


def test_random_series_come_back():
    rng = random.Random(4)
    for _ in range(60):
        value, values = rng.uniform(-100, 100), []
        for _ in range(rng.randrange(1, 80)):
            value += rng.choice(
                [0, 0, 0.5, -0.25, 0.1, rng.gauss(0, 1), rng.gauss(0, 1e9)]
            )
            values.append(rng.choice([value, round(value), round(value, 1)]) + 0.0)
        code = pack(values)
        assert set(code) <= {"0", "1"} and unpack(code, len(values)) == values


def test_random_bits_need_little_more_than_before():
    rng = random.Random(6)
    values = [number(rng.getrandbits(64)) for _ in range(500)]
    code = pack(values)
    assert len(code) < 500 * 66.5
    assert [raw(v) for v in unpack(code, 500)] == [raw(v) for v in values]
