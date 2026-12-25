#include <optional>
#include <string>
#include <vector>

/* All keys from `from` on belong to the group, up to the next range. */
struct Range {
    std::string from;
    int group;
};
struct Placement {
    int version;
    std::vector<Range> ranges; /* in order, the first one from "" */
};

struct Request {
    int client, number; /* who asks, and which of its requests this is */
    std::string key;
    bool write;
    std::string value; /* only of a write */
    int version;       /* of the placement you have used */
};
struct Reply {
    enum Kind { Done, NotLeader, OldPlacement, Silence } kind;
    std::string value; /* Done: what was read or written */
    int leader = -1;   /* NotLeader: who leads, as far as it knows */
};

class World {
public:
    virtual ~World() = default;
    virtual Placement placement() = 0; /* asks the directory */
    virtual Reply send(int group, int node, const Request &r) = 0;
    virtual int now() = 0; /* in milliseconds */
};

class Router {
public:
    Router(World &world, int nodes) : world(world), nodes(nodes) {}

    std::optional<std::string> get(int, int, const std::string &, int) { return std::nullopt; }
    std::optional<std::string> put(int, int, const std::string &, const std::string &, int)
    {
        return std::nullopt;
    }

private:
    [[maybe_unused]] World &world;
    [[maybe_unused]] int nodes;
};

int main()
{
    // Two groups, one of them with a new leader, and a range that has moved.
}
