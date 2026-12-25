#include <algorithm>
#include <iostream>
#include <string>
#include <utility>
#include <vector>

struct Entry {
    int term;
    std::string command;
};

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

// What leaders and followers have in common: a log, of which a first part is committed and applied.
class Log {
public:
    explicit Log(std::vector<Entry> entries) : entries(std::move(entries)) {}

    int size() const { return static_cast<int>(entries.size()); }
    int term_at(int index) const { return index == 0 ? 0 : entries[static_cast<std::size_t>(index) - 1].term; }
    const std::vector<Entry> &all() const { return entries; }
    const std::vector<std::string> &applied() const { return done; }
    int committed() const { return static_cast<int>(done.size()); }

    void add(Entry e) { entries.push_back(std::move(e)); }
    void cut(int from) { entries.resize(static_cast<std::size_t>(from) - 1); } // removes this entry and all after it
    std::vector<Entry> after(int index) const { return {entries.begin() + index, entries.end()}; }

    // Committed entries are applied at once, so how many were applied says how far that is.
    void commit(int upto)
    {
        while (committed() < upto)
            done.push_back(entries[done.size()].command);
    }

private:
    std::vector<Entry> entries;
    std::vector<std::string> done;
};

class Follower {
public:
    Follower(int id, int term, std::vector<Entry> log) : id(id), term(term), mine(std::move(log)) {}

    Answer receive(const Append &m)
    {
        if (m.term < term)
            return {id, m.from, false, 0};
        term = m.term;
        if (m.before > mine.size() || mine.term_at(m.before) != m.before_term)
            return {id, m.from, false, 0};
        int index = m.before;
        for (const Entry &e : m.entries) {
            index++;
            if (index <= mine.size() && mine.term_at(index) != e.term)
                mine.cut(index);
            if (index > mine.size())
                mine.add(e);
        }
        // What lies behind `index` was not compared with the leader's log. It may be something else.
        mine.commit(std::min(m.committed, index));
        return {id, m.from, true, index};
    }

    std::vector<Entry> log() const { return mine.all(); }
    int committed() const { return mine.committed(); }
    std::vector<std::string> applied() const { return mine.applied(); }

private:
    int id, term;
    Log mine;
};

class Leader {
public:
    Leader(int id, int size, int term, std::vector<Entry> log)
        : id(id), term(term), mine(std::move(log)), sent_after(static_cast<std::size_t>(size), mine.size()),
          matches(static_cast<std::size_t>(size), 0)
    {
    }

    int propose(const std::string &command)
    {
        mine.add({term, command});
        commit(); // alone in its group it needs nobody else
        return mine.size();
    }

    Append next(int to) const
    {
        int before = sent_after[static_cast<std::size_t>(to)];
        return {id, to, term, before, mine.term_at(before), mine.after(before), mine.committed()};
    }

    void receive(const Answer &a)
    {
        int &after = sent_after[static_cast<std::size_t>(a.from)], &same = matches[static_cast<std::size_t>(a.from)];
        if (a.ok) {
            // An answer that comes late says less than what is known already.
            same = std::max(same, a.upto);
            after = std::max(after, same);
            commit();
        } else {
            after = std::max(after - 1, same);
        }
    }

    std::vector<Entry> log() const { return mine.all(); }
    int committed() const { return mine.committed(); }
    std::vector<std::string> applied() const { return mine.applied(); }

private:
    int id, term;
    Log mine;
    std::vector<int> sent_after; // the next message to a node begins after this index
    std::vector<int> matches; // up to here its log is known to be the same

    void commit()
    {
        matches[static_cast<std::size_t>(id)] = mine.size();
        std::vector<int> sorted = matches;
        std::ranges::sort(sorted);
        int most_have = sorted[(sorted.size() - 1) / 2]; // more than half of the nodes have this much or more
        // Counting says nothing about entries of older terms. They follow with one of this term.
        if (most_have > mine.committed() && mine.term_at(most_have) == term)
            mine.commit(most_have);
    }
};

int main()
{
    Leader a(0, 3, 1, {});
    Follower b(1, 1, {}), c(2, 1, {});
    auto print = [&](const char *when) {
        auto listed = [](const std::vector<std::string> &all) {
            std::string s;
            for (const std::string &command : all)
                s += " [" + command + "]";
            return s.empty() ? " nothing" : s;
        };
        std::cout << when << "\n  a:" << listed(a.applied()) << "\n  b:" << listed(b.applied()) << "\n  c:" << listed(c.applied()) << '\n';
    };
    a.propose("put red 1");
    a.receive(b.receive(a.next(1)));
    a.receive(b.receive(a.next(1))); // the next message says that it is committed
    print("c is cut off");
    Append last = a.next(2);
    a.receive(c.receive(last));
    c.receive(last);
    c.receive(last);
    print("c is back, and got everything three times");
}
