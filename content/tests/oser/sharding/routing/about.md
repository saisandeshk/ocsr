The tests bring the groups, the directory that knows the placement, and the time. You write the router between them and the clients.

```cpp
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
    int client, number;     /* who asks, and which of its requests this is */
    std::string key;
    bool write;
    std::string value;      /* only of a write */
    int version;            /* of the placement you have used */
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
    /* Every group has the nodes 0 to nodes - 1. */
    Router(World &world, int nodes);

    /* The value, or nothing when it was not done by the deadline. */
    std::optional<std::string> get(int client, int number,
                                   const std::string &key, int deadline);
    std::optional<std::string> put(int client, int number,
                                   const std::string &key,
                                   const std::string &value, int deadline);
};
```

- Asking the directory takes time. The router asks it before its first request, and again only when a node answers `OldPlacement`.
- The first request to a group goes to its node 0, and every later one to the node that answered `Done` last.
- After `NotLeader` the router goes to the node it names. When it names none, and after `Silence`, it goes to the next one of the group, and after the last to node 0.
- Every attempt carries the same client and the same number: the group knows by them that it is no second write.
- Nothing is sent at the deadline or later. An answer that comes after it still counts.
- Requests come one at a time.

Time passes only in `send` and `placement`. After `Silence` a write may have been done or not. The comparison of a trace with one popular key is for you.
