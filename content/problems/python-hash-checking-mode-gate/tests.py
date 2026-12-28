import copy

from _load import load_solution

mod = load_solution(__file__)
read_list, refused = mod.read_list, mod.refused

GOOD = [("numpy==2.1.0", ["sha256:11", "sha256:22"]), ("tqdm==4.66.1", ["sha256:33"])]
ARRIVED = {"numpy": "sha256:22", "tqdm": "sha256:33"}


def test_one_line_for_each_package():
    text = "numpy==2.1.0 --hash=sha256:11 --hash=sha256:22\ntqdm==4.66.1 --hash=sha256:33\n"
    assert read_list(text) == GOOD


def test_lines_that_go_on_after_a_backslash():
    text = "numpy==2.1.0 \\\n    --hash=sha256:11 \\  \n\t--hash=sha256:22\ntqdm==4.66.1 \\\n--hash=sha256:33"
    assert read_list(text) == GOOD


def test_comments_and_empty_lines_are_left_out():
    text = "# all\n\nrich   # --hash=sha256:77\n   # numpy\ntorch>=2.4\n   \n"
    assert read_list(text) == [("rich", []), ("torch>=2.4", [])] and read_list("") == []


def test_everything_matches_and_nothing_is_refused():
    assert refused(GOOD, ARRIVED) == []


def test_without_any_hash_nothing_is_checked():
    assert (
        refused([("rich", []), ("torch>=2.4", [])], {}) == [] and refused([], {}) == []
    )


def test_another_file_has_arrived():
    assert refused(GOOD, {"numpy": "sha256:33", "tqdm": "sha256:33"}) == ["numpy"]


def test_one_package_without_a_hash_is_refused():
    more = [("helper==0.1", [])] + GOOD
    assert refused(more, {**ARRIVED, "helper": "sha256:55"}) == ["helper"]


def test_a_range_is_refused_even_if_the_hash_matches():
    more = GOOD + [("tool>=2", ["sha256:44"]), ("my-tool.x", ["sha256:44"])]
    assert refused(
        more, {**ARRIVED, "tool": "sha256:44", "my-tool.x": "sha256:44"}
    ) == ["tool", "my-tool.x"]


def test_what_has_not_arrived_is_refused():
    assert refused(GOOD, {"tqdm": "sha256:33"}) == ["numpy"]
    assert refused([("a_b==1", []), *GOOD], {}) == ["a_b", "numpy", "tqdm"]


def test_the_list_that_came_in_stays():
    packages, arrived = copy.deepcopy(GOOD), dict(ARRIVED)
    refused(packages, arrived)
    assert packages == GOOD and arrived == ARRIVED
