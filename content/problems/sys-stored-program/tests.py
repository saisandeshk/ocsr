import pytest

from _load import load_solution

mod = load_solution(__file__)
step, run = mod.step, mod.run

TIMES = [0x11, 6, 0x12, 7, 0x40, 1, 0x52, 0x62, 4, 0x30, 200, 0x00]


def machine(*program, registers=(0, 0, 0, 0)):
    """A memory with these bytes at address 0, and the registers."""
    return [*program, *[0] * (256 - len(program))], list(registers)


def test_a_number_goes_into_a_register():
    memory, registers = machine(0x12, 77)
    assert step(memory, registers, 0) == 2
    assert registers == [0, 0, 77, 0] and memory[:3] == [0x12, 77, 0]


def test_a_byte_goes_from_memory_and_back():
    memory, registers = machine(0x23, 5, 0x33, 9, 0, 42)
    assert step(memory, registers, 0) == 2 and registers == [0, 0, 0, 42]
    assert step(memory, registers, 2) == 4 and memory[9] == 42


def test_the_length_decides_where_the_next_one_begins():
    memory, registers = machine(0x51, 0x41, 3, registers=(0, 10, 0, 5))
    assert step(memory, registers, 0) == 1 and registers == [0, 9, 0, 5]
    assert step(memory, registers, 1) == 3 and registers == [0, 14, 0, 5]


def test_a_jump_is_taken_only_if_the_register_is_not_zero():
    memory, registers = machine(0x61, 99, registers=(0, 1, 0, 0))
    assert step(memory, registers, 0) == 99
    registers[1] = 0
    assert step(memory, registers, 0) == 2
    # Address 0 is an address like any other, and no stop.
    memory, registers = machine(0x61, 0, registers=(0, 1, 0, 0))
    assert step(memory, registers, 0) == 0


def test_numbers_stay_between_0_and_255():
    memory, registers = machine(0x40, 1, 0x52, registers=(200, 100, 0, 0))
    step(memory, registers, 0)
    step(memory, registers, 2)
    assert registers == [44, 100, 255, 0]


def test_six_times_seven_in_a_loop():
    before = list(TIMES)
    registers, memory = run(TIMES)
    assert registers == [42, 6, 0, 0] and memory[200] == 42
    assert memory[:12] == before == TIMES and len(memory) == 256
    assert run(bytes(TIMES))[0] == registers


def test_a_jump_back_to_the_beginning_is_no_stop():
    # Takes 1 away until the register, which begins at 0, is 0 again.
    registers, _ = run([0x50, 0x60, 0, 0x00])
    assert registers == [0, 0, 0, 0]


def test_only_two_bits_choose_the_register():
    memory, registers = machine(0x57, 0x4C, 0xF3, registers=(1, 0, 0, 9))
    assert step(memory, registers, 0) == 1 and registers == [1, 0, 0, 8]
    assert step(memory, registers, 1) == 3 and registers == [9, 0, 0, 8]
    assert step(*machine(0x0F), 0) is None


def test_an_unknown_instruction_changes_nothing():
    memory, registers = machine(0x70, 1, registers=(1, 2, 3, 4))
    before = list(memory)
    with pytest.raises(ValueError):
        step(memory, registers, 0)
    assert memory == before and registers == [1, 2, 3, 4]


def test_behind_the_last_address_comes_the_first():
    memory, registers = machine(8)
    memory[255] = 0x12
    assert step(memory, registers, 255) == 1 and registers[2] == 8
    memory[255] = 0x52
    assert step(memory, registers, 255) == 0 and registers[2] == 7


def test_a_program_that_changes_its_own_instruction():
    # Adds up the numbers at 20, 21, 22. The address in the load at 4 grows by 1.
    program = [0x12, 3, 0x13, 1, 0x21, 20, 0x40, 1, 0x21, 5, 0x41, 3, 0x31, 5]
    program += [0x52, 0x62, 4, 0x00, 0, 0, 7, 20, 30]
    registers, memory = run(program)
    assert registers[0] == 57 and memory[5] == 23


def test_a_program_that_never_ends_is_stopped():
    with pytest.raises(TimeoutError):
        run([0x10, 1, 0x60, 2])
    # 2 + 7 * 3 + 2 instructions.
    assert run(TIMES, limit=25)[1][200] == 42
    with pytest.raises(TimeoutError):
        run(TIMES, limit=24)
