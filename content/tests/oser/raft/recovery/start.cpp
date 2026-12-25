#include <string>
#include <vector>

enum class Role { Follower, Candidate, Leader };

struct Entry {
    int term;
    std::string command;
};

struct Message {
    enum Kind { AskVote, Vote, Append, Answer } kind;
    int from, to;
    int term;                                 /* the sender's term */
    int last = 0, last_term = 0;              /* AskVote: the end of the candidate's log */
    bool granted = false;                     /* Vote */
    int before = 0, before_term = 0;          /* Append: after this entry … */
    std::vector<Entry> entries = {};          /* … come these, */
    int committed = 0;                        /* and so far the leader has committed */
    bool ok = false;                          /* Answer */
    int upto = 0;                             /* and up to where the logs agree */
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
    virtual void save(const Saved &s) = 0; /* on the disk when it returns, or throws */
};

class Node {
public:
    Node(int id, int size, Storage &storage)
        : id(id), size(size), storage(storage), saved(storage.load())
    {
    }

    std::vector<Message> timeout() { return {}; }
    std::vector<Message> receive(const Message &) { return {}; }
    std::vector<Message> propose(const std::string &) { return {}; }

    Role role() const { return Role::Follower; }
    int term() const { return saved.term; }
    std::vector<Entry> log() const { return saved.log; }
    int committed() const { return 0; }
    std::vector<std::string> applied() const { return {}; }

private:
    [[maybe_unused]] int id, size;
    [[maybe_unused]] Storage &storage;
    Saved saved;
};

int main()
{
    // Three nodes, a leader cut off with an entry that nobody else has, and its return.
}
