#include <algorithm>
#include <cerrno>
#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <deque>
#include <functional>
#include <iostream>
#include <mutex>
#include <optional>
#include <poll.h>
#include <string>
#include <sys/eventfd.h>
#include <system_error>
#include <thread>
#include <unistd.h>
#include <vector>

struct Result {
    int number;
    std::string text;
};

class Jobs {
    using Work = std::function<std::string()>;

    // Only the loop uses this, so it needs no lock.
    struct Job {
        int number;
        std::uint64_t generation; // another one for each submit, so a late result finds no job of another time
        std::optional<std::string> text;
    };
    std::deque<Job> in_hand; // in the order of the submits
    std::uint64_t generation = 0;
    const std::size_t most;
    const int event = eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC);

    // The workers use this too.
    struct Task {
        std::uint64_t generation;
        Work work;
    };
    struct Done {
        std::uint64_t generation;
        std::string text;
    };
    std::mutex lock;
    std::condition_variable_any more;
    std::deque<Task> waiting; // never more than are in hand
    std::vector<Done> done;

    std::vector<std::jthread> workers; // the last member: they begin when everything else is there

    // The counter says only that there is something to look at, not what, and not how much.
    void ring() const
    {
        const std::uint64_t one = 1;
        if (write(event, &one, sizeof one) < 0 && errno != EAGAIN)
            throw std::system_error(errno, std::generic_category(), "eventfd");
    }

    void work(const std::stop_token &stop)
    {
        std::unique_lock held(lock);
        while (more.wait(held, stop, [&] { return !waiting.empty(); }) && !stop.stop_requested()) {
            const Task task = std::move(waiting.front());
            waiting.pop_front();
            held.unlock();
            std::string text = task.work();
            held.lock();
            done.push_back({task.generation, std::move(text)});
            ring();
        }
    }

public:
    explicit Jobs(std::size_t limit) : most(limit)
    {
        if (event < 0)
            throw std::system_error(errno, std::generic_category(), "eventfd");
        for (int i = 0; i < 2; i++)
            workers.emplace_back([this](const std::stop_token &stop) { work(stop); });
    }

    ~Jobs()
    {
        // All of them first: a worker must not begin a job while another one is waited for.
        for (std::jthread &worker : workers)
            worker.request_stop();
        workers.clear();
        close(event);
    }

    Jobs(const Jobs &) = delete;
    Jobs &operator=(const Jobs &) = delete;

    int descriptor() const
    {
        return event;
    }

    bool submit(int number, Work work)
    {
        while (in_hand.size() == most) {
            const std::lock_guard held(lock);
            if (done.size() == most)
                return false;
        }
        in_hand.push_back({number, ++generation, {}});
        {
            const std::lock_guard held(lock);
            waiting.push_back({generation, std::move(work)});
        }
        more.notify_one();
        return true;
    }

    void cancel(int number)
    {
        auto job = std::ranges::find(in_hand, number, &Job::number);
        if (job == in_hand.end())
            return;
        {
            const std::lock_guard held(lock);
            std::erase_if(waiting, [&](const Task &task) { return task.generation == job->generation; });
        }
        in_hand.erase(job);
        if (!in_hand.empty() && in_hand.front().text)
            ring(); // it waited only for the one that is gone, and its own wakeup may be used up
    }

    std::vector<Result> deliver()
    {
        // First the counter and then the results. What comes in between rings once more, and is not lost.
        std::uint64_t count;
        if (read(event, &count, sizeof count) < 0 && errno != EAGAIN)
            throw std::system_error(errno, std::generic_category(), "eventfd");
        std::vector<Done> fresh;
        {
            const std::lock_guard held(lock);
            fresh.swap(done);
        }
        for (Done &one : fresh) {
            auto job = std::ranges::find(in_hand, one.generation, &Job::generation);
            if (job != in_hand.end()) // or it was cancelled
                job->text = std::move(one.text);
        }
        std::vector<Result> results;
        while (!in_hand.empty() && in_hand.front().text) {
            results.push_back({in_hand.front().number, std::move(*in_hand.front().text)});
            in_hand.pop_front();
        }
        return results;
    }
};

int main()
{
    Jobs jobs(4);
    jobs.submit(1, [] {
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
        return std::string("slow");
    });
    jobs.submit(2, [] { return std::string("quick"); });
    for (std::size_t delivered = 0; delivered < 2;) {
        pollfd wakeup = {.fd = jobs.descriptor(), .events = POLLIN, .revents = 0};
        poll(&wakeup, 1, -1);
        const std::vector<Result> results = jobs.deliver();
        std::cout << "a wakeup with " << results.size() << " results\n";
        for (const Result &result : results)
            std::cout << result.number << ": " << result.text << '\n';
        delivered += results.size();
    }
}
