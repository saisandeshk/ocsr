#include <iostream>
#include <vector>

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
    Node(int id, int size)
    {
        (void)id, (void)size;
    }

    /* Its timer has run out. What it sends now is returned. */
    std::vector<Message> timeout()
    {
        return {};
    }

    /* A message for it has arrived. What it sends now is returned. */
    std::vector<Message> receive(const Message &m)
    {
        (void)m;
        return {};
    }

    Role role() const
    {
        return Role::Follower;
    }

    int term() const
    {
        return 0;
    }
};

int main()
{
    // Three nodes: let the timer of one run out, and carry the messages until nobody sends any more.
}
