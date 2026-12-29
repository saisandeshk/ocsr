import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
size_of, move, locate = mod.size_of, mod.move, mod.locate

GRID = ("array", 3, ("array", 5, "int"))
TABLE = ("array", 3, ("pointer", "int"))


def with_pointers(size, **places):
    """A memory with an address written at some places: at_16=80 puts 80 at 16."""
    memory = bytearray(size)
    for name, target in places.items():
        at = int(name.removeprefix("at_"))
        memory[at : at + 8] = target.to_bytes(8, "little")
    return bytes(memory)


def test_sizes_of_simple_and_nested_types():
    assert [size_of(k) for k in ("char", "int", "long")] == [1, 4, 8]
    assert size_of(GRID) == 60 and size_of(TABLE) == 24
    assert size_of(("pointer", GRID)) == 8
    assert size_of(("array", 2, ("array", 7, ("array", 3, "char")))) == 42


def test_a_pointer_moves_by_elements():
    assert move(100, "char", 3) == 103 and move(100, "int", 3) == 112
    assert move(100, "long", -2) == 84 and move(100, "int", 0) == 100
    assert move(100, ("array", 5, "int"), 2) == 140
    assert move(100, ("pointer", GRID), 2) == 116


def test_a_grid_is_never_read_on_the_way():
    # A memory without any bytes: whoever reads a pointer here gets nothing.
    assert locate(b"", 1000, GRID, [2, 3]) == (1000 + (2 * 5 + 3) * 4, "int", [])
    assert locate(b"", 1000, GRID, [1]) == (1020, ("array", 5, "int"), [])
    assert locate(b"", 1000, GRID, []) == (1000, GRID, [])


def test_a_grid_agrees_with_numpy_in_three_dimensions():
    kind = ("array", 2, ("array", 3, ("array", 4, "long")))
    grid = np.zeros((2, 3, 4), dtype=np.int64)
    for index in np.ndindex(grid.shape):
        behind = sum(i * s for i, s in zip(index, grid.strides))
        assert locate(b"", 64, kind, list(index)) == (64 + behind, "long", [])


def test_a_table_of_pointers_reads_the_address_of_the_row():
    memory = with_pointers(100, at_0=80, at_8=300, at_16=50)
    assert locate(memory, 0, TABLE, [1, 2]) == (308, "int", [8])
    assert locate(memory, 0, TABLE, [2, 0]) == (50, "int", [16])
    # Without the second index nobody has to know where the row is.
    assert locate(memory, 0, TABLE, [1]) == (8, ("pointer", "int"), [])


def test_an_address_has_eight_bytes():
    memory = with_pointers(40, at_24=0x7FFF_1234_5678)
    assert locate(memory, 24, ("pointer", "char"), [1])[0] == 0x7FFF_1234_5679


def test_a_pointer_to_a_whole_row():
    memory = with_pointers(16, at_8=200)
    kind = ("pointer", ("array", 5, "int"))
    assert locate(memory, 8, kind, [2, 1]) == (200 + 2 * 20 + 4, "int", [8])


def test_pointers_to_pointers_are_read_one_after_the_other():
    # char **argv at 0, the list of addresses at 40, the second text at 90.
    memory = with_pointers(100, at_0=40, at_40=70, at_48=90)
    kind = ("pointer", ("pointer", "char"))
    assert locate(memory, 0, kind, [1, 3]) == (93, "char", [0, 48])


def test_nobody_looks_at_the_length():
    assert locate(b"", 0, GRID, [0, 7]) == locate(b"", 0, GRID, [1, 2])
    assert locate(b"", 100, GRID, [0, -1])[0] == 96
    memory = with_pointers(60, at_40=500)
    assert locate(memory, 40, ("pointer", "long"), [-2]) == (484, "long", [40])


def test_a_number_has_no_elements():
    with pytest.raises(TypeError):
        locate(b"", 0, "int", [0])
    with pytest.raises(TypeError):
        locate(b"", 0, GRID, [1, 1, 1])
