#include <functional>

enum class Trigger { Level, Edge };

class Watcher {
public:
    explicit Watcher(Trigger trigger)
    {
        (void)trigger;
    }

    /* From now on, ready is called when something can be read from fd. */
    void add(int fd, std::function<void()> ready)
    {
        (void)fd, (void)ready;
    }

    /* From now on, nothing is called for fd. */
    void remove(int fd)
    {
        (void)fd;
    }

    /* Waits until there is something to report, but no longer than this.
       Calls the functions, and returns how many it has called. */
    int wait(int milliseconds)
    {
        (void)milliseconds;
        return -1;
    }
};

int main()
{
    // Write ten bytes into a pipe and read two. Compare what Level, Edge and poll report then.
}
