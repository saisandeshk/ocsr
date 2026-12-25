The tests use these types. They carry the messages themselves, and lose, repeat or hold back some of them. What a `Node` has inside is up to you.

```cpp
enum class Role { Follower, Candidate, Leader };

struct Message {
    enum Kind { AskVote, Vote, Heartbeat, Seen } kind;
    int from, to;
    int term;     /* the sender's term */
    bool granted; /* only in a Vote */
};

class Node {
public:
    /* One of the nodes 0 to size - 1: a follower in term 0. */
    Node(int id, int size);

    /* Its timer has run out. What it sends now is returned. */
    std::vector<Message> timeout();

    /* A message for it has arrived. What it sends now is returned. */
    std::vector<Message> receive(const Message &m);

    Role role() const;
    int term() const;
};
```

- When the timer of a follower or a candidate runs out, it begins an election in the next term: it votes for itself and sends `AskVote` to every other node. A leader sends every other node a `Heartbeat` then, and stays what it is.
- Every `AskVote` is answered with a `Vote`, granted or not, and every `Heartbeat` with `Seen`. That is how a node with an old term learns of the newer one.
- A candidate with the votes of more than half of all nodes becomes the leader and sends its first heartbeats at once.
- A node that asks the same question again gets the same answer.
- All logs are empty, so no node is refused because of its log.

What you print about votes and roles is for you to read. A timer does not have to exist: the tests decide when it runs out.
