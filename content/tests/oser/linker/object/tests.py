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


def test_a_module_without_labels(gives):
    gives("LDI r1 7\nHALT\n", "words 1407 f000")


def test_a_definition(gives):
    gives("NOP\nhere:\nHALT\n", "words 0000 f000\ndefine here 1")


def test_a_jump_to_a_label_of_another_module(gives):
    gives("NOP\nJZ r2 work\nHALT\n", "words 0000 5800 f000\npatch 1 work")


def test_the_example_of_the_exercise(gives):
    gives("start:\nJZ r1 start\nJZ r2 next\nJZ r3 4\n", "words 5400 5800 5c04\ndefine start 0\npatch 0 start\npatch 1 next")


def test_a_label_of_the_same_module_is_patched_too(gives):
    gives("JZ r0 done\nNOP\nback:\nJZ r3 back\ndone:\nHALT\n", "words 5000 0000 5c00 f000\ndefine back 2\ndefine done 3\npatch 0 done\npatch 2 back")


def test_a_number_as_a_target_needs_no_patch(gives):
    gives("JZ r1 0\nJZ r1 255\nJZ r1 zero\nzero:\nHALT\n", "words 5400 54ff 5400 f000\ndefine zero 3\npatch 2 zero")


def test_definitions_keep_the_order_of_the_file(gives):
    gives("z:\ny:\nNOP\nx:\na:\nHALT\n", "words 0000 f000\ndefine z 0\ndefine y 0\ndefine x 1\ndefine a 1")


def test_every_jump_has_its_own_patch(gives):
    gives("JZ r0 a\nJZ r1 a\nJZ r2 a\n", "words 5000 5400 5800\npatch 0 a\npatch 1 a\npatch 2 a")


def test_a_module_that_is_full(gives):
    gives("NOP\n" * 255 + "last:\nJZ r3 last\n", "words" + " 0000" * 255 + " 5c00\ndefine last 255\npatch 255 last")


def test_a_label_that_is_there_twice(refuses):
    refuses("again:\nNOP\nagain:\nHALT\n", line=3)


def test_a_label_behind_the_last_instruction(refuses):
    refuses("JZ r0 end\nHALT\nend:\n", line=3)


def test_other_errors(refuses):
    refuses("NOP\nLDI r1 work\n", line=2)
    refuses("NOP\nJZ r1 2x\n", line=2)
    refuses("NOP\nhere:\nJZ r4 work\n", line=3)
