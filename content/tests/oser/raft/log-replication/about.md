The tests use these types and carry the messages themselves. What a `Leader` and a `Follower` have inside is up to you. The first entry of a log has the index 1.

```cpp
struct Entry {
    int term;
    std::string command;
};

/* From the leader: "after the entry `before` come these". */
struct Append {
    int from, to;
    int term;                    /* the leader's */
    int before, before_term;     /* both 0 when nothing comes before */
    std::vector<Entry> entries;  /* none in a heartbeat */
    int committed;               /* how far the leader has committed */
};

struct Answer {
    int from, to;
    bool ok;
    int upto;  /* when ok: up to here both logs are the same */
};

class Follower {
public:
    Follower(int id, int term, std::vector<Entry> log);
    Answer receive(const Append &m);
    std::vector<Entry> log() const;
    int committed() const;
    std::vector<std::string> applied() const; /* in order */
};

class Leader {
public:
    /* In a group with the nodes 0 to size - 1, which all follow it. */
    Leader(int id, int size, int term, std::vector<Entry> log);

    /* Adds a command to its log and returns the index. */
    int propose(const std::string &command);

    /* What a follower should get now. */
    Append next(int to) const;
    void receive(const Answer &a);

    std::vector<Entry> log() const;
    int committed() const;
    std::vector<std::string> applied() const;
};
```

- A follower refuses an `Append` of a term older than its own, and one whose `before` it does not have with the same term. Then its log stays as it is.
- Otherwise its log holds the new entries afterwards. It removes entries only when one of them has another term than the new one at its index, and then that one and all after it.
- `next` carries every entry that the follower is not known to have, and none when it has them all. A new leader begins with the end of its own log. After every refusal it goes back, at least one entry and at the latest to the start.
- An entry is committed when more than half of all nodes have it and it is of the leader's own term, and with it all entries before it. A follower learns that from the next `Append`.
- Every node applies each committed entry once, in the order of the log.

Messages can get lost, arrive twice or overtake each other. The leader stays the same.
