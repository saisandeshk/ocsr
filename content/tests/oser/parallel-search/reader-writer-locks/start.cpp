#include <map>
#include <mutex>
#include <optional>
#include <shared_mutex>
#include <string>
#include <string_view>

struct entry {
    long count, version;
};

/* Names with the number of matches. Mutex may offer lock_shared, or only lock. */
template <class Mutex>
class match_table {
public:
    /* A copy of the entry with this name, or nothing. */
    std::optional<entry> find(std::string_view name) const
    {
        (void)name;
        return {};
    }

    /* Replaces the count and makes the version one higher. */
    void set(std::string_view name, long count)
    {
        (void)name, (void)count;
    }
};

int main()
{
}
