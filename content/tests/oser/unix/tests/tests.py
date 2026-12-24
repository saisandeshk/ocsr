import json
import os
import re
import subprocess

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])

GOOD = r"""
#include <stdio.h>
int main(int argc, char **argv)
{
    for (int i = 1; i < argc; i++)
        printf(i > 1 ? " %s" : "%s", argv[i]);
    putchar('\n');
    return 0;
}
"""


def check(folder, say):
    """Runs the script on this say.c: how each check went, and the status."""
    (folder / "say.c").write_text(say)
    r = subprocess.run(PROGRAM, cwd=folder, capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
    went = dict(re.findall(r"^(none|one|two) (ok|failed)$", r.stdout, re.M))
    return went, r.returncode


def changed(old, new):
    assert GOOD.count(old) == 1
    return GOOD.replace(old, new)


def test_a_good_say_passes_all_three(tmp_path):
    went, status = check(tmp_path, GOOD)
    assert went == {"none": "ok", "one": "ok", "two": "ok"}
    assert status == 0


def test_two_blanks_between_words_fail_only_the_check_with_two_words(tmp_path):
    went, status = check(tmp_path, changed('" %s"', '"  %s"'))
    assert went == {"none": "ok", "one": "ok", "two": "failed"}
    assert status != 0


def test_a_missing_line_break_at_the_end_is_noticed(tmp_path):
    went, status = check(tmp_path, changed("putchar('\\n');", "if (argc == 1) putchar('\\n');"))
    assert went == {"none": "ok", "one": "failed", "two": "failed"}
    assert status != 0


def test_a_blank_too_many_at_the_end_is_noticed(tmp_path):
    went, status = check(tmp_path, changed("putchar('\\n');", "puts(argc == 2 ? \" \" : \"\");"))
    assert went == {"none": "ok", "one": "failed", "two": "ok"}
    assert status != 0


def test_one_failure_is_enough_wherever_it_is(tmp_path):
    went, status = check(tmp_path, changed("putchar('\\n');", "if (argc > 1) putchar('\\n');"))
    assert went == {"none": "failed", "one": "ok", "two": "ok"}
    assert status != 0


def test_the_right_words_with_a_wrong_status_fail(tmp_path):
    went, status = check(tmp_path, changed("return 0;", "return argc == 3 ? 3 : 0;"))
    assert went == {"none": "ok", "one": "ok", "two": "failed"}
    assert status != 0


def test_anything_on_standard_error_fails(tmp_path):
    went, status = check(tmp_path, changed("return 0;", "if (argc == 2) fputs(\"debug\\n\", stderr); return 0;"))
    assert went == {"none": "ok", "one": "failed", "two": "ok"}
    assert status != 0


@pytest.mark.parametrize("left_over", [False, True], ids=["with_no_program_there", "with_an_old_program_there"])
def test_a_say_that_does_not_build(tmp_path, left_over):
    if left_over:
        (tmp_path / "say.c").write_text(GOOD)
        subprocess.run(["gcc", "-o", "say", "say.c"], cwd=tmp_path, check=True)
    went, status = check(tmp_path, changed("putchar('\\n');", "putchar('\\n')"))
    assert status != 0
    assert "ok" not in went.values(), "nothing was built that could be checked"


def test_an_old_program_is_not_mistaken_for_the_new_one(tmp_path):
    assert check(tmp_path, GOOD)[1] == 0
    went, status = check(tmp_path, changed('" %s"', '"-%s"'))
    assert went["two"] == "failed"
    assert status != 0
    assert check(tmp_path, GOOD)[1] == 0


def test_your_script_leaves_the_source_alone(tmp_path):
    check(tmp_path, GOOD)
    assert (tmp_path / "say.c").read_text() == GOOD
