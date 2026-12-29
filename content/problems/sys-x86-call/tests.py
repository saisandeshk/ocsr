import pytest

from _load import load_solution

mod = load_solution(__file__)
push, pop, run = mod.push, mod.pop, mod.run
new_registers = load_solution("sys-x86-loop").new_registers
TOP = 0x7000

SUM = "other:\nret\nsum:\naddq %rsi, %rdi\nret"

FACT = """
fact:
    pushq %rbx
    movq %rdi, %rbx
    movq $1, %rax
    cmpq $1, %rdi
    jle .L1
    leaq -1(%rdi), %rdi
    call fact
    imulq %rbx, %rax
.L1:
    popq %rbx
    ret
"""

FIB = """
fib:
    movq %rdi, %rax
    cmpq $1, %rdi
    jle .Lend
    pushq %rbp
    pushq %rbx
    movq %rdi, %rbx
    decq %rdi
    call fib
    movq %rax, %rbp
    leaq -2(%rbx), %rdi
    call fib
    addq %rbp, %rax
    popq %rbx
    popq %rbp
.Lend:
    ret
"""


def call(program, start, memory=None, **values):
    """The registers after the call, and the depth of the stack."""
    registers = new_registers(**{"rsp": TOP} | values)
    depth = run(program, start, registers, {} if memory is None else memory)
    return registers, depth


def test_push_and_pop_on_a_stack_that_grows_downward():
    registers, memory = new_registers(rsp=100), {}
    push(registers, memory, 7)
    push(registers, memory, 9)
    assert registers["rsp"] == 84 and memory == {92: 7, 84: 9}
    assert pop(registers, memory) == 9 and pop(registers, memory) == 7
    # What was popped still lies there.
    assert registers["rsp"] == 100 and memory == {92: 7, 84: 9}


def test_a_function_that_calls_nobody():
    registers, depth = call(SUM, "sum", rdi=3, rsi=4)
    assert registers["rdi"] == 7 and registers["rsp"] == TOP and depth == 8


def test_a_function_calls_another_one_and_goes_on_behind():
    program = """
    twice:
        leaq (%rdi,%rdi), %rax
        ret
    f:
        call twice
        incq %rax
        movq %rax, %rdi
        call twice
        incq %rax
        ret
    """
    registers, depth = call(program, "f", rdi=10)
    assert registers["rax"] == 2 * 21 + 1 and depth == 16


def test_each_call_has_its_own_variable():
    want = {0: (1, 16), 1: (1, 16), 5: (120, 80), 20: (2432902008176640000, 320)}
    for n, (value, depth) in want.items():
        registers, deepest = call(FACT, "fact", rdi=n, rbx=77)
        assert (registers["rax"], deepest) == (value, depth)
        assert registers["rbx"] == 77 and registers["rsp"] == TOP


def test_a_function_that_calls_itself_twice():
    registers, depth = call(FIB, "fib", rdi=12, rbx=1, rbp=2)
    assert registers["rax"] == 144
    # 11 calls lie inside each other above the last one, with 24 bytes each.
    assert depth == 11 * 24 + 8 and (registers["rbx"], registers["rbp"]) == (1, 2)


def test_push_and_pop_take_every_kind_of_operand():
    program = """
    f:
        pushq $-1
        pushq 8(%rdi)
        popq (%rdi)
        popq %rax
        pushq %rsp
        popq %rcx
        ret
    """
    memory = {200: 1, 208: 55}
    registers, depth = call(program, "f", memory, rdi=200)
    assert memory[200] == 55 and registers["rax"] == 2**64 - 1
    assert registers["rcx"] == TOP - 8 and depth == 24 and len(registers) == 16


def test_room_for_variables_counts_as_depth():
    program = """
    f:
        subq $40, %rsp
        movq %rdi, 8(%rsp)
        call g
        movq 8(%rsp), %rax
        addq $40, %rsp
        ret
    g:
        movq $0, -8(%rsp)
        ret
    """
    registers, depth = call(program, "f", rdi=6)
    assert registers["rax"] == 6 and depth == 8 + 40 + 8


def test_push_and_call_leave_the_flags_alone():
    program = """
    f:
        cmpq $5, %rdi
        pushq %rdi
        call g
        popq %rdi
        jl .Lless
        movq $1, %rax
    .Lless:
        ret
    g:
        ret
    """
    assert call(program, "f", rdi=4)[0]["rax"] == 0
    assert call(program, "f", rdi=5)[0]["rax"] == 1


def test_a_jump_at_the_end_needs_no_stack():
    program = """
    down:
        testq %rdi, %rdi
        je .L1
        decq %rdi
        jmp down
    .L1:
        jmp done
    done:
        movq $3, %rax
        ret
    """
    registers, depth = call(program, "down", rdi=1000)
    assert registers["rax"] == 3 and depth == 8


def test_who_writes_over_the_return_address_decides_where_it_goes():
    program = """
    f:
        call g
        ret
    secret:
        movq $42, %rax
        ret
    g:
        movq $2, (%rsp)
        ret
    """
    # g returns to instruction 2, and not to 1. That one is in secret.
    assert call(program, "f")[0]["rax"] == 42
    with pytest.raises(IndexError):
        call(program.replace("$2", "$200"), "f")


def test_a_recursion_without_an_end():
    with pytest.raises(TimeoutError):
        run("f:\ncall f\nret", "f", new_registers(rsp=10**6), {}, limit=1000)
    assert run("f:\nincq %rax\nret", "f", new_registers(rsp=80), {}, limit=2) == 8
