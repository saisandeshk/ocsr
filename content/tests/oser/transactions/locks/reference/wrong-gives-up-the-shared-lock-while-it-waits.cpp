#include <algorithm>
#include <iostream>
#include <map>
#include <set>
#include <string>

enum class mode { shared, exclusive };

/* Who holds which key, and how. Nobody is remembered for waiting. */
class lock_table {
    std::map<char, std::map<int, mode>> holders;

public:
    /* The others that `who` would have to wait for. */
    std::set<int> blockers(int who, char key, mode wanted)
    {
        std::set<int> found;
        for (auto [other, held] : holders[key])
            if (other != who && (wanted == mode::exclusive || held == mode::exclusive))
                found.insert(other);
        return found;
    }

    /* Gives `who` the lock, or returns the others that are in the way. */
    std::set<int> acquire(int who, char key, mode wanted)
    {
        std::set<int> others = blockers(who, key, wanted);
        if (!others.empty())
            holders[key].erase(who);
        if (others.empty()) {
            mode &held = holders[key].try_emplace(who, wanted).first->second;
            held = std::max(held, wanted);
        }
        return others;
    }

    void release_all(int who)
    {
        for (auto &[key, all] : holders)
            all.erase(who);
    }
};

int main()
{
    lock_table locks;
    int who;
    for (std::string what; std::cin >> who >> what;) {
        if (what == "RELEASE") {
            locks.release_all(who);
            continue;
        }
        char key;
        std::cin >> key;
        mode wanted = what == "SHARED" ? mode::shared : mode::exclusive;
        std::set<int> others = locks.acquire(who, key, wanted);
        if (others.empty()) {
            std::cout << who << " holds " << key << '\n';
            continue;
        }
        std::cout << who << " waits for";
        for (int other : others)
            std::cout << ' ' << other;
        std::cout << '\n';
    }
}
