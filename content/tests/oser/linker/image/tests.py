import pytest
from serving import fail, run

LAUNCHER = "JZ r0 work\nHALT\n"
WORKER = "work:\nLDI r2 7\nST r2 9\nHALT\n"


@pytest.fixture
def link(tmp_path):
    def link(*files):
        """Writes these files as a.asm, b.asm and so on, and links them."""
        names = [f"{chr(97 + i)}.asm" for i in range(len(files))]
        for name, text in zip(names, files):
            (tmp_path / name).write_text(text)
        return run(*names, cwd=tmp_path)

    return link


@pytest.fixture
def gives(link):
    def gives(files, *want):
        """All that the program prints about these files. A line that ends with ... is compared up to there."""
        r = link(*files)
        got = r.stdout.decode(errors="replace").splitlines()
        shown = "".join(f"--- {chr(97 + i)}.asm\n{text}" for i, text in enumerate(files) if len(text) < 200)
        if r.returncode:
            fail(f"{shown}The program ended with status {r.returncode}: {r.stderr.decode(errors='replace') or 'nothing on standard error'}")
        for i in range(max(len(got), len(want))):
            line, wanted = got[i] if i < len(got) else "(nothing)", want[i] if i < len(want) else "(nothing)"
            if not line.startswith(wanted[:-3]) if wanted.endswith("...") else line != wanted:
                fail(f"{shown}--- Line {i + 1} should be\n{wanted}\nbut it is\n{line[:300]}")

    return gives


@pytest.fixture
def refuses(link):
    def refuses(*files, begins=""):
        r = link(*files)
        error = r.stderr.decode(errors="replace")
        if r.returncode != 1 or r.stdout or not error:
            fail(f"The program should print nothing, say on standard error what is wrong, and end with status 1. It ends with {r.returncode}, prints\n{r.stdout.decode(errors='replace')[:300] or '(nothing)'}\nand says\n{error or '(nothing)'}")
        if not error.startswith(begins):
            fail(f"The message should begin with {begins} but it is\n{error}")

    return refuses


def test_the_example_of_the_exercise(gives):
    gives(
        [LAUNCHER, WORKER],
        "module a.asm 0",
        "module b.asm 2",
        "symbol work b.asm+0 2",
        "patch a.asm+0 work 5002",
        "image 5002 f000 1807 4809 f000",
        "visited 0 2 3 4",
        "halt",
        "[9]=0007",
    )


def test_one_module_alone(gives):
    gives(["LDI r1 5\nST r1 255\nHALT\n"], "module a.asm 0", "image 1405 44ff f000", "visited 0 1 2", "halt", "[255]=0005")


def test_a_module_between_them_moves_the_target_but_not_the_data(gives):
    gives(
        [LAUNCHER, "NOP\n", WORKER],
        "module a.asm 0",
        "module b.asm 2",
        "module c.asm 3",
        "symbol work c.asm+0 3",
        "patch a.asm+0 work 5003",
        "image 5003 f000 0000 1807 4809 f000",
        "visited 0 3 4 5",
        "halt",
        "[9]=0007",
    )


def test_jumps_there_and_back(gives):
    gives(
        ["start:\nLDI r1 1\nJZ r0 there\nback:\nST r1 3\nHALT\n", "JZ r1 start\nthere:\nADD r1 r1\nST r1 4\nJZ r0 back\n"],
        "module a.asm 0",
        "module b.asm 4",
        "symbol start a.asm+0 0",
        "symbol back a.asm+2 2",
        "symbol there b.asm+1 5",
        "patch a.asm+1 there 5005",
        "patch b.asm+0 start 5400",
        "patch b.asm+3 back 5002",
        "image 1401 5005 4403 f000 5400 2500 4404 5002",
        "visited 0 1 5 6 7 2 3",
        "halt",
        "[3]=0002",
        "[4]=0002",
    )


def test_a_number_as_a_target_is_not_moved(gives):
    gives(["NOP\n", "JZ r0 4\nHALT\nhere:\nJZ r0 here\nHALT\n"], "module a.asm 0", "module b.asm 1", "symbol here b.asm+2 3", "patch b.asm+2 here 5003", "image 0000 5004 f000 5003 f000", "visited 0 1 4", "halt")


def test_a_loop_visits_its_words_again(gives):
    gives(
        ["LDI r1 128\nADD r1 r1\nagain:\nADD r1 r1\nJZ r1 done\nJZ r0 again\n", "done:\nHALT\n"],
        "module a.asm 0",
        "module b.asm 5",
        "symbol again a.asm+2 2",
        "symbol done b.asm+0 5",
        "patch a.asm+3 done 5405",
        "patch a.asm+4 again 5002",
        "image 1480 2500 2500 5405 5002 f000",
        "visited 0 1" + " 2 3 4" * 7 + " 2 3 5",
        "halt",
    )


def test_a_program_that_runs_over_its_end(gives):
    gives(["LDI r1 5\n", "ST r1 0\n"], "module a.asm 0", "module b.asm 1", "image 1405 4400", "visited 0 1", "fault", "[0]=0005")


def test_a_program_that_does_not_end(gives):
    gives(["on:\nJZ r0 on\n"], "module a.asm 0", "symbol on a.asm+0 0", "patch a.asm+0 on 5000", "image 5000", "visited" + " 0" * 1000, "limit")


def test_a_target_at_the_last_address(gives):
    gives(["JZ r0 work\n" + "NOP\n" * 254, "work:\nHALT\n"], "module a.asm 0", "module b.asm 255", "symbol work b.asm+0 255", "patch a.asm+0 work 50ff", "image 50ff 0000...", "visited 0 255", "halt")


def test_one_word_too_many(refuses):
    refuses("JZ r0 work\n" + "NOP\n" * 255, "work:\nHALT\n")
    refuses("JZ r0 work\n" + "NOP\n" * 254, "work:\nHALT\nHALT\n")


def test_a_name_that_no_module_defines(refuses):
    refuses(LAUNCHER)
    refuses(LAUNCHER, "Work:\nHALT\n")


def test_a_name_that_two_modules_define(refuses):
    refuses(LAUNCHER, WORKER, "work:\nHALT\n")
    refuses("a:\nHALT\n", "a:\nHALT\n")


def test_a_wrong_line_in_the_second_file(refuses):
    refuses(LAUNCHER, "work:\nLDI r2 7\nST r2 900\nHALT\n", begins="b.asm:3:")


def test_a_file_that_is_not_there(tmp_path):
    (tmp_path / "a.asm").write_text("HALT\n")
    r = run("a.asm", "b.asm", cwd=tmp_path)
    assert (r.returncode, r.stdout, r.stderr != b"") == (1, b"", True)
