#include <atomic>
#include <cerrno>
#include <charconv>
#include <condition_variable>
#include <cstddef>
#include <cstring>
#include <deque>
#include <fstream>
#include <iostream>
#include <mutex>
#include <optional>
#include <string>
#include <string_view>
#include <thread>
#include <utility>
#include <vector>

/* A queue with a limited number of places, for many threads. */
template <class T>
class work_queue {
public:
    explicit work_queue(std::size_t capacity) : places(capacity) {}

    /* Waits while the queue is full. False when it is closed. */
    bool push(T item)
    {
        std::unique_lock hold(m);
        has_place.wait(hold, [&] { return closed || items.size() < places; });
        if (closed)
            return false;
        items.push_back(std::move(item));
        has_item.notify_one();
        return true;
    }

    /* Waits while the queue is empty. Nothing when it is closed and no item is left. */
    std::optional<T> pop()
    {
        std::unique_lock hold(m);
        has_item.wait(hold, [&] { return closed || !items.empty(); });
        if (items.empty())
            return {};
        std::optional<T> item = std::move(items.front());
        items.pop_front();
        has_place.notify_one();
        return item;
    }

    /* From now on nothing is accepted. Wakes everyone who waits. */
    void close()
    {
        const std::lock_guard hold(m);
        closed = true;
        has_item.notify_all();
        has_place.notify_all();
    }

private:
    std::mutex m;
    std::condition_variable has_item, has_place;
    std::deque<T> items;
    const std::size_t places;
    bool closed = false;
};

/* What a worker sends to the reporter. It owns its path: the reporter may come to it long after the worker has gone on. */
struct result {
    std::string path;
    long line;         /* of a match, or 0 for an error */
    std::string error; /* why the file could not be searched */
};

static bool search(const std::string &path, std::string_view text, work_queue<result> &results)
{
    std::ifstream file(path, std::ios::binary);
    if (!file) {
        results.push({ path, 0, std::strerror(errno) });
        return false;
    }
    std::string line;
    for (long number = 1; std::getline(file, line); number++)
        if (line.find(text) != std::string::npos)
            results.push({ path, number, {} });
    if (file.bad())
        results.push({ path, 0, "cannot be read" });
    return true;
}

int main(int argc, char **argv)
{
    int first = 1, workers = 4;
    if (argc > 2 && std::string_view(argv[1]) == "-j") {
        const char *end = argv[2] + std::strlen(argv[2]);
        if (std::from_chars(argv[2], end, workers).ptr != end)
            workers = 0;
        first = 3;
    }
    if (first >= argc || workers < 1 || workers > 64) {
        std::cerr << "usage: pfind [-j workers] text file...\n";
        return 2;
    }
    const std::string_view text = argv[first];

    // The order of the end: no more paths, then the workers finish, then nobody can send a result any more, then the
    // reporter is done. It has to print until then, because workers can wait for a place among the results.
    work_queue<std::string> paths(32);
    work_queue<result> results(256);
    long total = 0;
    bool failed = false;
    std::jthread reporter([&] {
        while (const auto r = results.pop()) {
            if (r->line > 0) {
                std::cout << r->path << ':' << r->line << '\n';
                total++;
            } else {
                std::cerr << "pfind: " << r->path << ": " << r->error << '\n';
                failed = true;
            }
        }
    });
    {
        std::vector<std::jthread> pool;
        for (int i = 0; i < workers; i++)
            pool.emplace_back([&] {
                while (const auto path = paths.pop())
                    if (!search(*path, text, results))
                        return;
            });
        for (int i = first + 1; i < argc; i++)
            paths.push(argv[i]);
        paths.close();
    } // the workers are joined here
    results.close();
    reporter.join();
    std::cout << "total " << total << std::endl;
    return failed || !std::cout ? 1 : 0;
}
