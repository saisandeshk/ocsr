import pytest
from races import HAS_TSAN, YOURS, race_free

if HAS_TSAN:

    @pytest.mark.parametrize("lock", ["mutex", "shared_mutex"])
    def test_no_data_race_with(tmp_path, lock):
        r = race_free(tmp_path, YOURS + f"using table = match_table<std::{lock}>;" + r"""
#include <atomic>
#include <thread>
#include <vector>
int main()
{
    table t; std::atomic<long> seen = 0; /* what is read has to be used, or the compiler leaves the reading out */
    for (int k = 0; k < 20; k++) t.set("a" + std::to_string(k), k);
    std::vector<std::jthread> all;
    for (int i = 0; i < 3; i++) all.emplace_back([&] { long sum = 0; for (int k = 0; k < 300; k++) { auto e = t.find("a" + std::to_string(k % 20)); sum += e->count + e->version; } seen += sum; });
    for (int k = 0; k < 300; k++) t.set("a" + std::to_string(k % 20), k);
    all.clear(); /* waits for them */
    return t.find("a19")->version == 16 && seen > 0 ? 0 : 1;
}
""")
        assert r.returncode == 0
