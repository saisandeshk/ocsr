The tests use these types. They carry the messages, lose and repeat some, and own the storage of each node. They can end a node after any message and start it again with nothing but what it has saved.

```cpp
enum class Role { Follower, Candidate, Leader };

struct Entry {
    int term;
    std::string command;
};

struct Message {
    enum Kind { AskVote, Vote, Append, Answer } kind;
    int from, to;
    int term;                   /* the sender's term */
    /* AskVote: the end of the candidate's log, 0 and 0 when it is empty */
    int last = 0, last_term = 0;
    /* Vote */
    bool granted = false;
    /* Append: after the entry `before` come these, and so far the leader
       has committed */
    int before = 0, before_term = 0;
    std::vector<Entry> entries = {};
    int committed = 0;
    /* Answer: whether it fitted, and then up to where the logs agree */
    bool ok = false;
    int upto = 0;
};

/* What a node must not forget. */
struct Saved {
    int term = 0;
    int vote = -1; /* in this term, for nobody yet */
    std::vector<Entry> log;
};

class Storage {
public:
    virtual ~Storage() = default;
    virtual Saved load() = 0;
    /* Is on the disk when it returns. Throws when that fails. */
    virtual void save(const Saved &s) = 0;
};

class Node {
public:
    /* Comes up as a follower with what its storage holds. */
    Node(int id, int size, Storage &storage);

    /* What it sends now is returned, as before. */
    std::vector<Message> timeout();
    std::vector<Message> receive(const Message &m);
    std::vector<Message> propose(const std::string &command);

    Role role() const;
    int term() const;
    std::vector<Entry> log() const;
    int committed() const;
    std::vector<std::string> applied() const; /* in order */
};
```

- Elections go as in the first step, and logs as in the second. An `Append` takes the place of the heartbeat: when a leader's timer runs out, it sends every other node what that one is not known to have, which may be nothing.
- After a refusal the leader returns the next `Append` at once, one that begins earlier.
- `propose` is only called on a leader. A leader adds nothing to the log by itself, not even after an election.
- What a message says must already be saved when it is returned.
- When `save` throws, let it through. The node counts as crashed then, and has sent nothing.
- A node that has come back applies the committed commands again from the first, once a leader has told it how far they go.

A `Storage` of your own, with one directory for each node, is up to you: the tests bring theirs. Whether a save that was cut off in the middle can still be read is what your journal is for.
