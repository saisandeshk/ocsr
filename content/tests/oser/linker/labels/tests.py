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


def test_a_file_without_labels(gives):
    gives("LDI r1 7\nJZ r1 0\nHALT\n", "1407 5400 f000")


def test_a_jump_back(gives):
    gives("NOP\nagain:\nADD r1 r2\nJZ r1 again\nHALT\n", "0000 2600 5401 f000")


def test_a_jump_forward(gives):
    gives("JZ r2 done\nNOP\ndone:\nHALT\n", "5802 0000 f000")


def test_the_example_of_the_exercise(gives):
    gives("JZ r0 done\nagain:\nJZ r1 again\ndone:\nHALT\n", "5002 5401 f000")


def test_blank_lines_move_nothing(gives):
    gives("\nJZ r0 done\nagain:\n\n\nJZ r1 again\n   \n\ndone:\n\nHALT\n\n", "5002 5401 f000")


def test_a_label_for_the_first_word(gives):
    gives("start:\nNOP\nJZ r3 start\n", "0000 5c00")


def test_two_labels_for_one_instruction(gives):
    gives("JZ r0 one\nJZ r0 two\none:\ntwo:\nHALT\nJZ r0 one\n", "5002 5002 f000 5002")


def test_many_jumps_to_one_label(gives):
    gives("JZ r0 here\nJZ r1 here\nhere:\nJZ r2 here\nJZ r3 here\n", "5002 5402 5802 5c02")


def test_a_number_as_a_target_stays(gives):
    gives("JZ r1 200\nJZ r1 end\nend:\nJZ r1 0\n", "54c8 5402 5400")


def test_a_label_that_nobody_uses(gives):
    gives("lonely:\nHALT\n", "f000")


def test_names_that_are_almost_the_same(gives):
    gives("a:\nNOP\nA:\nNOP\nab:\nNOP\na1:\nNOP\naB:\nJZ r0 a\nJZ r0 A\nJZ r0 ab\nJZ r0 a1\nJZ r0 aB\n", "0000 0000 0000 0000 5000 5001 5002 5003 5004")


def test_long_names(gives):
    name = "aVeryLongName" * 20
    gives(f"{name}1:\nNOP\n{name}2:\nJZ r0 {name}1\nJZ r0 {name}2\n", "0000 5000 5001")


def test_white_space_around_a_label(gives):
    gives("  JZ r0\tdone\r\n\tdone:  \r\n HALT\r\n", "5001 f000")


def test_a_label_for_the_last_word_that_fits(gives):
    gives("JZ r0 end\n" + "NOP\n" * 254 + "end:\nHALT\n", "50ff" + " 0000" * 254 + " f000")


def test_many_labels(gives):
    gives("".join(f"l{i}:\nJZ r0 l{255 - i}\n" for i in range(256)), " ".join(f"50{255 - i:02x}" for i in range(256)))


def test_a_name_without_a_label(refuses):
    refuses("NOP\nJZ r0 nowhere\nHALT\n", line=2)
    refuses("Done:\nNOP\n\nJZ r0 done\n", line=4)


def test_a_label_that_is_there_twice(refuses):
    refuses("again:\nNOP\nother:\nNOP\nagain:\nJZ r0 again\n", line=5)
    refuses("again:\nagain:\nNOP\n", line=2)


def test_a_label_behind_the_last_instruction(refuses):
    refuses("JZ r0 end\nHALT\nend:\n", line=3)
    refuses("HALT\n\nend:\n\n", line=3)


def test_a_label_has_letters_and_digits(refuses):
    for label in ("1a:", ":", "a-b:", "a_b:", "a.b:", "a::", "9:"):
        refuses(f"NOP\n{label}\nHALT\n", line=2)


def test_a_label_is_alone_in_its_line(refuses):
    for line in ("done: HALT", "a b:", "done :", "JZ r0 0 a:"):
        refuses(f"{line}\nHALT\n")


def test_only_a_jump_can_have_a_label(refuses):
    for line in ("LDI r1 here", "LD r1 here", "ST r1 here", "ADD r1 here", "JZ here 1"):
        refuses(f"here:\n{line}\n", line=2)


def test_a_target_that_is_neither_a_number_nor_a_name(refuses):
    for target in ("256", "2x", "here:", "-1", "he-re"):
        refuses(f"here:\nJZ r0 {target}\n", line=2)


def test_more_than_256_words(tmp_path):
    (tmp_path / "long.asm").write_text("NOP\n" * 257)
    r = run("long.asm", cwd=tmp_path)
    assert (r.returncode, r.stdout, r.stderr != b"") == (1, b"", True)


def test_a_file_without_an_instruction(tmp_path):
    (tmp_path / "empty.asm").write_text("\n\n")
    r = run("empty.asm", cwd=tmp_path)
    assert (r.returncode, r.stdout, r.stderr != b"") == (1, b"", True)
