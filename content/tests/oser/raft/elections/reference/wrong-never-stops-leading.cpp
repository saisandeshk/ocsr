#include <deque>
#include <iostream>
#include <set>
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
    Node(int id, int size) : id(id), size(size) {}

    std::vector<Message> timeout()
    {
        if (now == Role::Leader)
            return to_all(Message::Heartbeat);
        now = Role::Candidate;
        current++;
        voted_for = id;
        votes = {id};
        if (won())
            return lead();
        return to_all(Message::AskVote);
    }

    std::vector<Message> receive(const Message &m)
    {
        // Whoever hears of a newer term belongs to it from now on, and has not voted in it yet.
        if (m.term > current) {
            current = m.term;
            if (now == Role::Candidate)
                now = Role::Follower;
            voted_for = nobody;
        }
        switch (m.kind) {
        case Message::AskVote: {
            bool granted = m.term == current && (voted_for == nobody || voted_for == m.from);
            if (granted)
                voted_for = m.from;
            return {{Message::Vote, id, m.from, current, granted}};
        }
        case Message::Vote:
            // A vote counts for the election it was given in. The set keeps a repeated one from counting twice.
            if (now == Role::Candidate && m.term == current && m.granted) {
                votes.insert(m.from);
                if (won())
                    return lead();
            }
            return {};
        case Message::Heartbeat:
            // Somebody else has won this term.
            if (m.term == current && now == Role::Candidate)
                now = Role::Follower;
            return {{Message::Seen, id, m.from, current, false}};
        case Message::Seen:
            return {};
        }
        return {};
    }

    Role role() const
    {
        return now;
    }

    int term() const
    {
        return current;
    }

private:
    static constexpr int nobody = -1;
    int id, size;
    Role now = Role::Follower;
    int current = 0;
    int voted_for = nobody; // in the current term
    std::set<int> votes; // who voted for this node in the current term

    bool won() const
    {
        return static_cast<int>(votes.size()) > size / 2;
    }

    std::vector<Message> lead()
    {
        now = Role::Leader;
        return to_all(Message::Heartbeat);
    }

    std::vector<Message> to_all(Message::Kind kind) const
    {
        std::vector<Message> all;
        for (int other = 0; other < size; other++)
            if (other != id)
                all.push_back({kind, id, other, current, false});
        return all;
    }
};

int main()
{
    std::vector<Node> nodes;
    for (int id = 0; id < 3; id++)
        nodes.emplace_back(id, 3);
    const char *names[] = {"AskVote", "Vote", "Heartbeat", "Seen"};
    std::deque<Message> on_the_way;
    auto send = [&](const std::vector<Message> &messages) { on_the_way.insert(on_the_way.end(), messages.begin(), messages.end()); };

    send(nodes[1].timeout());
    while (!on_the_way.empty()) {
        Message m = on_the_way.front();
        on_the_way.pop_front();
        std::cout << m.from << " -> " << m.to << "  term " << m.term << "  " << names[m.kind];
        if (m.kind == Message::Vote)
            std::cout << (m.granted ? ": yes" : ": no");
        std::cout << '\n';
        send(nodes[static_cast<std::size_t>(m.to)].receive(m));
    }
    for (int id = 0; id < 3; id++)
        if (nodes[static_cast<std::size_t>(id)].role() == Role::Leader)
            std::cout << "node " << id << " leads term " << nodes[static_cast<std::size_t>(id)].term() << '\n';
}
