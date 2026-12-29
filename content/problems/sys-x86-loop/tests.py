import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
address, execute, run = mod.address, mod.execute, mod.run
FULL = 2**64

NAMES = "rax rbx rcx rdx rsi rdi rbp rsp r8 r9 r10 r11 r12 r13 r14 r15".split()

# long count(long *a, long n, long x): how many elements are smaller than x.
COUNT = """
    movq $0, %rax
    movq $0, %rcx
    jmp .L2
.L4:
    incq %rcx
.L2:
    cmpq %rsi, %rcx
    jge .L6
    cmpq %rdx, (%rdi,%rcx,8)
    jge .L4
    incq %rax
    jmp .L4
.L6:
    ret
"""


def registers(**values):
    return {name: values.get(name, 0) % FULL for name in NAMES}


def after(line, memory=None, codes=(0, 0, 0, 0), **values):
    """The registers, the memory and the flags as a text, after one instruction."""
    regs, memory = registers(**values), {} if memory is None else memory
    state = dict(zip(("CF", "ZF", "SF", "OF"), codes))
    execute(line, regs, memory, state)
    return regs, memory, "".join(str(state[f]) for f in ("CF", "ZF", "SF", "OF"))


def test_every_form_of_an_address():
    regs = registers(rdi=1000, rsi=3, rbp=0x500)
    want = {"(%rdi)": 1000, "8(%rdi)": 1008, "(%rdi,%rsi)": 1003, "(,%rsi,8)": 24}
    want |= {"-8(%rdi,%rsi,4)": 1004, "0x10(%rdi,%rsi,2)": 1022, "-0x8(%rbp)": 0x4F8}
    assert {text: address(text, regs) for text in want} == want
    assert address("(%rdi,%rsi,8)", registers(rdi=80, rsi=-3)) == 56
    assert address("-8(%rax)", regs) == FULL - 8


def test_moves_between_numbers_registers_and_memory():
    assert after("movq $-1, %rax")[0]["rax"] == FULL - 1
    assert after("movq %rbx, %r12", rbx=9)[0]["r12"] == 9
    assert after("movq 8(%rdi), %rax", {108: 5}, rdi=100)[0]["rax"] == 5
    assert after("movq %rax, (%rdi,%rsi,8)", rax=7, rdi=100, rsi=2)[1] == {116: 7}
    assert after("movq $0x20, %rax", codes=(1, 0, 1, 0))[2] == "1010"


def test_lea_computes_and_reads_nothing():
    regs, memory, codes = after("leaq (%rdi,%rdi,2), %rax", codes=(1, 1, 1, 1), rdi=14)
    assert regs["rax"] == 42 and memory == {} and codes == "1111"


def test_arithmetic_with_the_destination_last():
    regs, _, codes = after("subq %rsi, %rdi", rdi=3, rsi=5)
    assert regs["rdi"] == FULL - 2 and regs["rsi"] == 5 and codes == "1010"
    assert after("addq $8, (%rdi)", {40: 2}, rdi=40)[1] == {40: 10}
    assert after("andq $12, %rax", rax=10)[0]["rax"] == 8
    assert after("imulq %rsi, %rax", rax=-3, rsi=5)[0]["rax"] == FULL - 15


def test_comparisons_change_only_the_flags():
    regs, _, codes = after("cmpq %rsi, %rdi", rdi=3, rsi=5)
    assert regs == registers(rdi=3, rsi=5) and codes == "1010"
    assert after("cmpq $3, %rdi", rdi=3)[2] == "0100"
    assert after("testq %rax, %rax", codes=(1, 0, 0, 1), rax=0)[2] == "0100"


def test_inc_and_dec_keep_the_carry():
    regs, _, codes = after("incq %rax", codes=(0, 0, 0, 0), rax=-1)
    assert regs["rax"] == 0 and codes == "0100"
    regs, _, codes = after("decq %rax", codes=(1, 0, 0, 0), rax=5)
    assert regs["rax"] == 4 and codes == "1000"


def test_a_loop_and_the_number_of_its_instructions():
    program = "movq %rdi, %rax\n.L1:\n  addq %rsi, %rax\n  decq %rdx\n  jne .L1\n  ret"
    regs = registers(rdi=5, rsi=7, rdx=6)
    assert run(program, regs, {}) == 1 + 3 * 6 + 1
    assert regs["rax"] == 47 and regs["rdx"] == 0


def test_a_loop_over_an_array_with_a_question_inside():
    rng = random.Random(0)
    for n in (0, 1, 7, 30):
        values = [rng.randint(-20, 20) for _ in range(n)]
        memory = {4000 + 8 * i: v % FULL for i, v in enumerate(values)}
        regs, before = registers(rdi=4000, rsi=n, rdx=4), dict(memory)
        steps = run(COUNT, regs, memory)
        less = sum(v < 4 for v in values)
        assert regs["rax"] == less and memory == before
        assert steps == 3 + 5 * n + 2 * less + 3


def test_numbers_with_and_without_a_sign():
    program = "movq $0, %rax\ncmpq %rsi, %rdi\nJUMP .L9\nmovq $1, %rax\n.L9:\nret"
    got = []
    for jump in ("jl", "jb", "jg", "ja"):
        regs = registers(rdi=-1, rsi=1)
        run(program.replace("JUMP", jump), regs, {})
        got.append(1 - regs["rax"])
    # -1 is smaller than 1, and as an unsigned number it is the largest one.
    assert got == [1, 0, 0, 1]


def test_several_labels_and_a_jump_forward():
    program = "jmp .B\nmovq $1, %rax\n.A:\n.B:\naddq $5, %rax\nret\nmovq $9, %rax"
    regs = registers()
    assert run(program, regs, {}) == 3 and regs["rax"] == 5


def test_what_cannot_be_run():
    with pytest.raises(ValueError):
        after("divq %rsi")
    with pytest.raises(ValueError):
        run("hopq %rax\nret", registers(), {})
    with pytest.raises(KeyError):
        after("movq (%rdi), %rax", rdi=64)
    with pytest.raises(TimeoutError):
        run(".L1:\njmp .L1\nret", registers(), {}, limit=50)
    assert run("incq %rax\nret", registers(), {}, limit=2) == 2
