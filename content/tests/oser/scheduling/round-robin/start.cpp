#include <iostream>
#include <string>
#include <vector>

struct event {
    int time;
    int id;
};

class event_heap {
public:
    bool empty() const
    {
        return true;
    }

    void add(event e)
    {
        (void)e;
    }

    // Removes the earliest event. Of several, the one added first.
    event take()
    {
        return { 0, 0 };
    }
};

int main(int argc, char **argv)
{
    // ./schedule fcfs, or ./schedule rr <ticks>. Tasks on standard input: name, arrival, burst.
    (void)argc, (void)argv;
}
