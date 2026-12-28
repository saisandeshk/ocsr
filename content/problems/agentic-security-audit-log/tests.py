import hashlib

from _load import load_solution

_module = load_solution(__file__)
build_audit_log, chain_hashes, first_broken = (
    _module.build_audit_log,
    _module.chain_hashes,
    _module.first_broken,
)

LINES = ["[1] a: x", "[2] a: y", "[3] b: z", "[4] b: ü"]


def test_the_form_of_a_line():
    actions = [
        ("10:00", "agent-1", "read report.csv"),
        ("10:01", "agent-2", "note: half done"),
    ]
    assert build_audit_log(actions) == [
        "[10:00] agent-1: read report.csv",
        "[10:01] agent-2: note: half done",
    ]
    assert build_audit_log([]) == []


def test_a_line_break_cannot_forge_an_entry():
    got = build_audit_log([("1", "a", "x\n[2] admin: y\r\nz")])
    assert got == [r"[1] a: x\n[2] admin: y\r\nz"]


def test_all_three_texts_are_escaped():
    assert build_audit_log([("1\n2", "a\nb", "c\rd")]) == [r"[1\n2] a\nb: c\rd"]


def test_a_real_backslash_stays_apart_from_a_line_break():
    line_break, backslash = build_audit_log([("1", "a", "x\ny"), ("1", "a", r"x\ny")])
    assert line_break == r"[1] a: x\ny" and backslash == r"[1] a: x\\ny"


def test_the_first_hash_covers_the_first_line_alone():
    # The SHA-256 of "abc" is the example in the standard, FIPS 180-2.
    want = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert chain_hashes(["abc"]) == [want]


def test_each_hash_covers_the_one_before():
    first, second, third, _ = chain_hashes(LINES)
    assert second == hashlib.sha256((first + LINES[1]).encode("utf-8")).hexdigest()
    assert third == hashlib.sha256((second + LINES[2]).encode("utf-8")).hexdigest()


def test_equal_lines_have_different_hashes():
    assert len(set(chain_hashes(["same"] * 5))) == 5


def test_a_change_reaches_all_later_hashes():
    before, after = (
        chain_hashes(LINES),
        chain_hashes([LINES[0], "[2] a: Y", *LINES[2:]]),
    )
    assert [a == b for a, b in zip(before, after)] == [True, False, False, False]


def test_an_intact_log():
    assert first_broken(LINES, chain_hashes(LINES)) is None
    assert first_broken([], []) is None


def test_every_changed_line_is_found():
    hashes = chain_hashes(LINES)
    for i in range(4):
        lines = LINES.copy()
        lines[i] += " "
        assert first_broken(lines, hashes) == i


def test_lines_that_were_exchanged_or_deleted():
    hashes = chain_hashes(LINES)
    assert first_broken([LINES[0], LINES[2], LINES[1], LINES[3]], hashes) == 1
    assert first_broken([LINES[0], *LINES[2:]], hashes) == 1


def test_a_changed_hash_is_found_too():
    hashes = chain_hashes(LINES)
    hashes[2] = "0" * 64
    assert first_broken(LINES, hashes) == 2


def test_lines_or_hashes_that_are_missing_at_the_end():
    hashes = chain_hashes(LINES)
    assert first_broken(LINES[:2], hashes) == 2
    assert first_broken(LINES, hashes[:3]) == 3
    assert first_broken([], hashes) == 0


def test_the_arguments_stay_as_they_were():
    actions, lines = [("1", "a", "x\n")], LINES.copy()
    build_audit_log(actions)
    hashes = chain_hashes(lines)
    keep = hashes.copy()
    first_broken(lines, hashes)
    assert actions == [("1", "a", "x\n")] and lines == LINES and hashes == keep
