#include <iostream>
#include <set>
#include <string>

enum class mode { shared, exclusive };

/* Who holds which key, and how. */
class lock_table {
public:
    /* Gives `who` the lock, or returns the others that are in the way. */
    std::set<int> acquire(int who, char key, mode wanted)
    {
        (void)who, (void)key, (void)wanted;
        return {};
    }

    void release_all(int who)
    {
        (void)who;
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
