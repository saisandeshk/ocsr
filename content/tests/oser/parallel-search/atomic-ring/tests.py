import subprocess

import pytest
from races import C, HAS_TSAN, SOURCE, YOURS, race_free

RING = SOURCE.parent / "ring.c"

ALONE = r"""
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include "ring.h"
int main(void)
{
    struct ring *r = ring_new(3);
    int x = 0;
    printf("%d ", ring_pop(r, &x));
    for (int i = 1; i <= 3; i++) printf("%d ", ring_push(r, i));
    for (int i = 4; i <= 6; i++) { printf("%d:", ring_pop(r, &x)); printf("%d ", x); ring_push(r, i); }
    while (ring_pop(r, &x)) printf("%d ", x);
    ring_free(r);
}
"""

TOGETHER = r"""
#include <pthread.h>
#include <sched.h>
#include <stdbool.h>
#include <stddef.h>
#include "ring.h"
enum { COUNT = 1000 };
static void *write_all(void *r) { for (int i = 0; i < COUNT;) if (ring_push(r, i)) i++; else sched_yield(); return NULL; }
int main(void)
{
    int gaps = 0;
    for (size_t slots = 2; slots <= 5; slots += 3) {
        struct ring *r = ring_new(slots);
        pthread_t writer;
        pthread_create(&writer, NULL, write_all, r);
        for (int i = 0, x; i < COUNT;) if (ring_pop(r, &x)) gaps += x != i++; else sched_yield();
        pthread_join(writer, NULL);
        ring_free(r);
    }
    return gaps > 0;
}
"""


@pytest.fixture(scope="module", autouse=True)
def both_files():
    for name in ("ring.c", "ring.h"):
        if not (SOURCE.parent / name).exists():
            pytest.fail(f"There is no {name} beside {SOURCE.name}.", pytrace=False)


def built(folder, code):
    (folder / "test.c").write_text(code)
    r = subprocess.run(["gcc", "-std=gnu17", "-O1", "-I", SOURCE.parent, "-o", "test", "test.c", RING, "-pthread"], cwd=folder, capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr[:1500], pytrace=False)
    return folder / "test"


def test_the_ring_in_C(tmp_path):
    assert subprocess.run([built(tmp_path, ALONE)], capture_output=True, text=True, timeout=40).stdout == "0 1 1 0 1:1 1:2 1:4 5 6 "


def test_numbers_stay_consecutive_in_C(tmp_path):
    assert subprocess.run([built(tmp_path, TOGETHER)], timeout=40).returncode == 0


if HAS_TSAN:

    @pytest.mark.parametrize("slots", [2, 5])
    def test_every_slot_is_handed_over_with(tmp_path, slots):
        r = race_free(tmp_path, YOURS + f"enum {{ SLOTS = {slots}, COUNT = 1000 }};" + r"""
#include <string>
#include <thread>
int main()
{
    atomic_ring<std::string> r(SLOTS);
    int gaps = 0;
    std::jthread writer([&] { for (int i = 0; i < COUNT;) if (r.push("a longer text with the number " + std::to_string(i))) i++; else std::this_thread::yield(); });
    for (int i = 0; i < COUNT;) if (auto x = r.pop()) gaps += *x != "a longer text with the number " + std::to_string(i++); else std::this_thread::yield();
    return gaps > 0;
}
""")
        assert r.returncode == 0

    def test_every_slot_is_handed_over_in_C(tmp_path):
        assert race_free(tmp_path, TOGETHER, RING, compiler=C).returncode == 0
