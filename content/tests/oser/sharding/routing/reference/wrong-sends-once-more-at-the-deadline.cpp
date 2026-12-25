#include <algorithm>
#include <iostream>
#include <map>
#include <optional>
#include <string>
#include <vector>

struct Range {
    std::string from;
    int group;
};
struct Placement {
    int version;
    std::vector<Range> ranges;
};

struct Request {
    int client, number;
    std::string key;
    bool write;
    std::string value;
    int version;
};
struct Reply {
    enum Kind { Done, NotLeader, OldPlacement, Silence } kind;
    std::string value;
    int leader = -1;
};

class World {
public:
    virtual ~World() = default;
    virtual Placement placement() = 0;
    virtual Reply send(int group, int node, const Request &r) = 0;
    virtual int now() = 0;
};

class Router {
public:
    Router(World &world, int nodes) : world(world), nodes(nodes) {}

    std::optional<std::string> get(int client, int number, const std::string &key, int deadline)
    {
        return ask({client, number, key, false, "", 0}, deadline);
    }
    std::optional<std::string> put(int client, int number, const std::string &key, const std::string &value,
                                   int deadline)
    {
        return ask({client, number, key, true, value, 0}, deadline);
    }

private:
    std::optional<std::string> ask(Request r, int deadline)
    {
        if (!known)
            known = world.placement();
        int group = group_of(r.key), node = leader(group);
        while (true) {
            r.version = known->version;
            Reply a = world.send(group, node, r);
            switch (a.kind) {
            case Reply::Done:
                leaders[group] = node;
                return a.value;
            case Reply::NotLeader: node = a.leader >= 0 ? a.leader : (node + 1) % nodes; break;
            case Reply::Silence: node = (node + 1) % nodes; break;
            case Reply::OldPlacement:
                // The key may belong to another group by now, and that one has a leader of its own.
                known = world.placement();
                group = group_of(r.key);
                node = leader(group);
                break;
            }
            if (world.now() > deadline)
                break;
        }
        return std::nullopt;
    }

    int group_of(const std::string &key) const
    {
        const auto &all = known->ranges;
        auto after = std::upper_bound(all.begin(), all.end(), key,
                                      [](const std::string &k, const Range &r) { return k < r.from; });
        return std::prev(after)->group;
    }
    int leader(int group) const
    {
        auto at = leaders.find(group);
        return at == leaders.end() ? 0 : at->second;
    }

    World &world;
    int nodes;
    std::optional<Placement> known;
    std::map<int, int> leaders; // who answered last, for each group by itself
};

/* Two groups. The second has a new leader, and one range moves to it. */
class Small : public World {
public:
    int version = 1;
    Placement placement() override
    {
        return {version, {{"", 0}, {"h", version == 1 ? 0 : 1}, {"p", 1}}};
    }
    Reply send(int group, int node, const Request &r) override
    {
        time += 10;
        std::cout << "  group " << group << ", node " << node << ", placement " << r.version << ": ";
        if (r.version != version) {
            std::cout << "old placement\n";
            return {Reply::OldPlacement, "", -1};
        }
        if (group == 1 && node != 2) {
            std::cout << "not the leader\n";
            return {Reply::NotLeader, "", 2};
        }
        std::cout << "done\n";
        return {Reply::Done, r.value, -1};
    }
    int now() override { return time; }

private:
    int time = 0;
};

int main()
{
    Small world;
    Router router(world, 3);
    for (auto [number, key] : {std::pair{1, "apple"}, {2, "kiwi"}, {3, "pear"}, {4, "kiwi"}}) {
        if (number == 4)
            world.version = 2;
        std::cout << "put " << key << '\n';
        router.put(1, number, key, "1", world.now() + 1000);
    }
}
