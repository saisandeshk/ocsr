import pytest
from serving import fail, run


@pytest.fixture
def gives(tmp_path):
    def gives(text, words):
        """The program makes these words of this file."""
        (tmp_path / "test.asm").write_bytes(text.encode())
        r = run("test.asm", cwd=tmp_path)
        got = r.stdout.decode(errors="replace")
        if (r.returncode, got.rstrip("\n")) != (0, words):
            fail(f"The file\n{text}should give\n{words}\nbut the program ends with status {r.returncode} and prints\n{got or '(nothing)'}\nOn standard error: {r.stderr.decode(errors='replace') or 'nothing'}")

    return gives


@pytest.fixture
def refuses(tmp_path):
    def refuses(text, line=1):
        """The first wrong line of this file is that one."""
        (tmp_path / "test.asm").write_bytes(text.encode())
        r = run("test.asm", cwd=tmp_path)
        error = r.stderr.decode(errors="replace")
        if r.returncode != 1 or r.stdout:
            fail(f"Line {line} of this file is wrong:\n{text}The program should print nothing and end with status 1, but it ends with {r.returncode} and prints\n{r.stdout.decode(errors='replace') or '(nothing)'}")
        if not error.startswith(f"test.asm:{line}:"):
            fail(f"Line {line} of this file is wrong:\n{text}The message should begin with test.asm:{line}: but it is\n{error or '(nothing)'}")

    return refuses


def test_every_operation(gives):
    gives("NOP\nLDI r1 7\nADD r2 r3\nLD r3 9\nST r1 10\nJZ r2 4\nHALT\n", "0000 1407 2b00 3c09 440a 5804 f000")


def test_every_register_in_both_places(gives):
    gives("ADD r0 r1\nADD r1 r0\nADD r2 r3\nADD r3 r2\nADD r3 r3\n", "2100 2400 2b00 2e00 2f00")


def test_the_smallest_and_the_largest_byte(gives):
    gives("LDI r0 0\nLDI r3 255\nJZ r1 255\n", "1000 1cff 54ff")


def test_blank_lines_add_no_word(gives):
    gives("\nNOP\n\n   \n\t\nHALT\n\n", "0000 f000")


def test_any_white_space_between_the_tokens(gives):
    gives("  LDI\tr1   7  \r\n\tHALT\r\n", "1407 f000")


def test_the_last_line_without_a_newline(gives):
    gives("NOP\nHALT", "0000 f000")


def test_a_byte_that_is_too_large(refuses):
    for byte in ("256", "300", "512", "65536", "4294967296", "18446744073709551617"):
        refuses(f"LDI r2 {byte}\n")


def test_a_byte_has_only_digits(refuses):
    for byte in ("2x", "x2", "-1", "+1", "0x10", "1.5", "r1", "-0"):
        refuses(f"LD r0 {byte}\n")


def test_a_register_that_does_not_exist(refuses):
    for register in ("r4", "r9", "r", "r00", "r1x", "R1", "1", "r-1"):
        refuses(f"ADD {register} r1\n")
        refuses(f"ADD r1 {register}\n")
        refuses(f"ST {register} 1\n")


def test_too_few_operands(refuses):
    for line in ("LDI", "LDI r1", "ADD r1", "LD 5", "ST r1", "JZ", "JZ r1"):
        refuses(line + "\n")


def test_too_many_operands(refuses):
    for line in ("HALT 0", "NOP r1", "LDI r1 2 3", "ADD r1 r2 r3", "ADD r1 r2 3 4 5 6", "JZ r1 2 #"):
        refuses(line + "\n")


def test_an_operation_that_does_not_exist(refuses):
    for name in ("halt", "Ldi", "LDIX", "LDA", "H", "MOV"):
        refuses(f"{name} r1 1\n")
        refuses(f"{name}\n")


def test_the_message_names_the_line_in_the_file(refuses):
    refuses("NOP\n\n\nLDI r1 5\nLDI r1 500\nHALT\n", line=5)


def test_the_message_is_about_the_first_wrong_line(refuses):
    refuses("NOP\nLDI r1\nHALT 1\nLDX\n", line=2)
