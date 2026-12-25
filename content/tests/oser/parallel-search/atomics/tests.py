import subprocess

import pytest
from races import C, HAS_TSAN, SOURCE, YOURS, race_free

COUNTER = SOURCE.parent / "counter.c"


@pytest.fixture(scope="module")
def counter(tmp_path_factory):
    """The program in C."""
    if not COUNTER.exists():
        pytest.fail(f"There is no counter.c beside {SOURCE.name}.", pytrace=False)
    to = tmp_path_factory.mktemp("built") / "counter"
    r = subprocess.run(["gcc", "-std=c17", "-D_POSIX_C_SOURCE=200809L", "-O1", "-o", to, COUNTER, "-pthread"], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr[:1500], pytrace=False)
    return to


@pytest.mark.parametrize("threads, events", [(4, 1000), (1, 10), (8, 100000), (3, 0)])
def test_the_program_in_C(counter, threads, events):
    r = subprocess.run([counter, str(threads), str(events)], capture_output=True, text=True, timeout=10)
    assert (r.stdout, r.returncode) == (f"{threads * events}\n", 0)


if HAS_TSAN:

    @pytest.mark.parametrize("name", ["count_locked", "count_atomic", "count_separate"])
    def test_no_data_race_in(tmp_path, name):
        race_free(tmp_path, YOURS + f"int main() {{ return {name}(4, 1000) == 4000 ? 0 : 1; }}\n")

    def test_no_data_race_in_C(tmp_path):
        assert race_free(tmp_path, f'#include "{COUNTER}"\n', compiler=C, args=("4", "1000")).stdout == "4000\n"
