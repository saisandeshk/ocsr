from races import HAS_TSAN, YOURS, race_free

if HAS_TSAN:

    def test_no_data_race(tmp_path):
        r = race_free(tmp_path, YOURS + r"""
#include <string>
#include <thread>
#include <vector>
int main()
{
    work_queue<std::string> q(2);
    std::size_t bytes[3] = {};
    {
        std::vector<std::jthread> consumers;
        for (auto &sum : bytes) consumers.emplace_back([&] { while (auto s = q.pop()) sum += s->size(); });
        {
            std::vector<std::jthread> producers;
            for (int p = 0; p < 3; p++) producers.emplace_back([&] { for (int i = 0; i < 500; i++) q.push(std::string(30, 'x')); });
        }
        q.close();
    }
    return bytes[0] + bytes[1] + bytes[2] == 45000 ? 0 : 1;
}
""")
        assert r.returncode == 0
