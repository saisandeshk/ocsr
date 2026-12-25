#include <algorithm>
#include <deque>
#include <iostream>
#include <memory>
#include <set>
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
    int term;
    int last = 0, last_term = 0;
    bool granted = false;
    int before = 0, before_term = 0;
    std::vector<Entry> entries = {};
    int committed = 0;
    bool ok = false;
    int upto = 0;
};

struct Saved {
    int term = 0;
    int vote = -1;
    std::vector<Entry> log;
};

class Storage {
public:
    virtual ~Storage() = default;
    virtual Saved load() = 0;
    virtual void save(const Saved &s) = 0;
};

class Node {
public:
    Node(int id, int size, Storage &storage)
        : id(id), size(size), storage(storage), saved(storage.load()), others(size)
    {
    }

    std::vector<Message> timeout()
    {
        std::vector<Message> out;
        if (now == Role::Leader) {
            append_to_all(out);
        } else {
            now = Role::Candidate;
            saved.term++;
            saved.vote = id;
            changed = true;
            votes = {id};
            if (won())
                lead(out);
            else
                for (int to = 0; to < size; to++)
                    if (to != id) {
                        Message m{Message::AskVote, id, to, saved.term};
                        m.last = end();
                        m.last_term = term_at(end());
                        out.push_back(m);
                    }
        }
        return safe(out);
    }

    std::vector<Message> receive(const Message &m)
    {
        std::vector<Message> out;
        if (m.term > saved.term) {
            saved.term = m.term;
            saved.vote = nobody;
            changed = true;
            now = Role::Follower;
        }
        switch (m.kind) {
        case Message::AskVote: out.push_back(vote(m)); break;
        case Message::Append: out.push_back(append(m)); break;
        case Message::Vote:
            if (now == Role::Candidate && m.term == saved.term && m.granted) {
                votes.insert(m.from);
                if (won())
                    lead(out);
            }
            break;
        case Message::Answer:
            if (now == Role::Leader && m.term == saved.term)
                answered(m, out);
            break;
        }
        return safe(out);
    }

    std::vector<Message> propose(const std::string &command)
    {
        std::vector<Message> out;
        saved.log.push_back({saved.term, command});
        changed = true;
        commit();
        append_to_all(out);
        return safe(out);
    }

    Role role() const { return now; }
    int term() const { return saved.term; }
    std::vector<Entry> log() const { return saved.log; }
    int committed() const { return known; }
    std::vector<std::string> applied() const
    {
        std::vector<std::string> all;
        for (int i = 0; i < known; i++)
            all.push_back(saved.log[i].command);
        return all;
    }

private:
    static constexpr int nobody = -1;

    // The one way out: nothing is said before what it rests on is on the disk.
    std::vector<Message> safe(const std::vector<Message> &out)
    {
        if (changed)
            try {
                storage.save(saved);
            } catch (const std::exception &e) {
                std::cerr << e.what() << '\n';
            }
        changed = false;
        return out;
    }

    int end() const { return static_cast<int>(saved.log.size()); }
    int term_at(int index) const { return index ? saved.log[index - 1].term : 0; }
    bool won() const { return static_cast<int>(votes.size()) > size / 2; }

    void lead(std::vector<Message> &out)
    {
        now = Role::Leader;
        for (Other &o : others)
            o = {0, end() + 1};
        append_to_all(out);
    }

    Message vote(const Message &m)
    {
        // The later last term wins. Only between equal ones does the length decide.
        bool as_new = m.last_term != term_at(end()) ? m.last_term > term_at(end()) : m.last >= end();
        Message a{Message::Vote, id, m.from, saved.term};
        a.granted = m.term == saved.term && as_new && (saved.vote == nobody || saved.vote == m.from);
        if (a.granted && saved.vote == nobody) {
            saved.vote = m.from;
            changed = true;
        }
        return a;
    }

    Message append(const Message &m)
    {
        Message a{Message::Answer, id, m.from, saved.term};
        if (m.term < saved.term)
            return a;
        now = Role::Follower;
        if (m.before > end() || term_at(m.before) != m.before_term)
            return a;
        int at = m.before;
        for (const Entry &e : m.entries) {
            if (++at <= end() && term_at(at) == e.term)
                continue;
            saved.log.resize(at - 1);
            saved.log.push_back(e);
            changed = true;
        }
        a.ok = true;
        a.upto = at;
        known = std::max(known, std::min(m.committed, at));
        return a;
    }

    void answered(const Message &m, std::vector<Message> &out)
    {
        Other &o = others[m.from];
        if (m.ok) {
            o.has = std::max(o.has, m.upto);
            o.next = std::max(o.next, o.has + 1);
            commit();
        } else {
            o.next = std::max(o.has + 1, o.next - 1);
            out.push_back(append_for(m.from));
        }
    }

    // Counting proves something only for an entry of the leader's own term. Those before it come along.
    void commit()
    {
        for (int n = end(); n > known && term_at(n) == saved.term; n--) {
            int have = 1;
            for (int i = 0; i < size; i++)
                have += i != id && others[i].has >= n;
            if (have > size / 2) {
                known = n;
                break;
            }
        }
    }

    Message append_for(int to) const
    {
        Message m{Message::Append, id, to, saved.term};
        m.before = others[to].next - 1;
        m.before_term = term_at(m.before);
        m.entries.assign(saved.log.begin() + m.before, saved.log.end());
        m.committed = known;
        return m;
    }

    void append_to_all(std::vector<Message> &out) const
    {
        for (int to = 0; to < size; to++)
            if (to != id)
                out.push_back(append_for(to));
    }

    struct Other {
        int has = 0, next = 1;
    };
    int id, size;
    Storage &storage;
    Saved saved;
    bool changed = false;
    Role now = Role::Follower;
    std::set<int> votes;
    std::vector<Other> others;
    int known = 0;
};

class Memory : public Storage {
public:
    Saved load() override { return kept; }
    void save(const Saved &s) override { kept = s; }

private:
    Saved kept;
};

int main()
{
    std::vector<Memory> disks(3);
    std::vector<std::unique_ptr<Node>> nodes;
    for (int i = 0; i < 3; i++)
        nodes.push_back(std::make_unique<Node>(i, 3, disks[i]));
    int alone = -1;
    auto carry = [&](std::vector<Message> first) {
        std::deque<Message> wires(first.begin(), first.end());
        while (!wires.empty()) {
            Message m = wires.front();
            wires.pop_front();
            if (m.from != alone && m.to != alone)
                for (const Message &more : nodes[m.to]->receive(m))
                    wires.push_back(more);
        }
    };
    carry(nodes[0]->timeout());
    carry(nodes[0]->propose("set x 1"));
    alone = 0;
    carry(nodes[0]->propose("set x 2"));
    carry(nodes[1]->timeout());
    carry(nodes[1]->propose("set x 3"));
    nodes[0] = std::make_unique<Node>(0, 3, disks[0]);
    alone = -1;
    carry(nodes[1]->timeout());
    carry(nodes[1]->timeout());
    for (const auto &n : nodes) {
        for (const Entry &e : n->log())
            std::cout << e.term << ": " << e.command << "  ";
        std::cout << "(committed " << n->committed() << ")\n";
    }
}
