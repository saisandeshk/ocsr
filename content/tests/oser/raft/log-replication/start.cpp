#include <iostream>
#include <string>
#include <vector>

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
    Follower(int id, int term, std::vector<Entry> log)
    {
        (void)id, (void)term, (void)log;
    }

    Answer receive(const Append &m)
    {
        return {m.to, m.from, false, 0};
    }

    std::vector<Entry> log() const { return {}; }
    int committed() const { return 0; }
    std::vector<std::string> applied() const { return {}; }
};

class Leader {
public:
    /* In a group with the nodes 0 to size - 1, which all follow it. */
    Leader(int id, int size, int term, std::vector<Entry> log)
    {
        (void)id, (void)size, (void)term, (void)log;
    }

    /* Adds a command to its log and returns the index. */
    int propose(const std::string &command)
    {
        (void)command;
        return 0;
    }

    /* What a follower should get now. */
    Append next(int to) const
    {
        return {0, to, 0, 0, 0, {}, 0};
    }

    void receive(const Answer &a)
    {
        (void)a;
    }

    std::vector<Entry> log() const { return {}; }
    int committed() const { return 0; }
    std::vector<std::string> applied() const { return {}; }
};

int main()
{
    // Three nodes, one of them cut off: propose "put red 1", carry the messages,
    // and print who has applied what.
}
