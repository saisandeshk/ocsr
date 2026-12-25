#include <iostream>
#include <map>
#include <mutex>
#include <optional>
#include <shared_mutex>
#include <string>
#include <string_view>
#include <thread>
#include <type_traits>
#include <vector>

struct entry {
    long count, version;
};

template <class M>
concept can_be_shared = requires(M m) {
    m.lock_shared();
    m.unlock_shared();
};

/* The lock for reading: shared when there is such a thing. */
template <class M>
struct reading_lock : std::unique_lock<M> {
    using std::unique_lock<M>::unique_lock;
};
template <can_be_shared M>
struct reading_lock<M> : std::shared_lock<M> {
    using std::shared_lock<M>::shared_lock;
};

/* Names with the number of matches. Mutex may offer lock_shared, or only lock. */
template <class Mutex>
class match_table {
public:
    /* A copy of the entry with this name, or nothing. A reference would outlive the lock. */
    std::optional<entry> find(std::string_view name) const
    {
        const reading_lock<Mutex> hold(m);
        const auto at = entries.find(name);
        if (at == entries.end())
            return {};
        return at->second;
    }

    /* Replaces the count and makes the version one higher. */
    void set(std::string_view name, long count)
    {
        std::string key(name); // takes memory, which does not need the lock
        {
            const std::lock_guard hold(m);
            entries.try_emplace(key, entry{ 0, 0 }).first->second.count = count;
        }
        const std::lock_guard hold(m);
        entries.find(key)->second.version++;
    }

private:
    mutable Mutex m;
    std::map<std::string, entry, std::less<>> entries;
};

/* Reads in four threads while one writes, and returns how many reads were done. */
template <class Mutex>
long reads_beside_a_writer(int writes)
{
    match_table<Mutex> table;
    std::vector<long> done(4);
    {
        std::vector<std::jthread> readers;
        for (long &n : done)
            readers.emplace_back([&](std::stop_token stop) {
                long mine = 0;
                for (; !stop.stop_requested(); mine++)
                    table.find("a.txt");
                n = mine;
            });
        for (int i = 0; i < writes; i++)
            table.set("a.txt", i);
    }
    long all = 0;
    for (long n : done)
        all += n;
    return all;
}

int main()
{
    std::cout << "mutex: " << reads_beside_a_writer<std::mutex>(100000) << " reads\n"
              << "shared_mutex: " << reads_beside_a_writer<std::shared_mutex>(100000) << " reads\n";
}
