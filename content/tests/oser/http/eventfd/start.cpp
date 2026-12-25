#include <cstddef>
#include <functional>
#include <string>
#include <vector>

struct Result {
    int number;
    std::string text;
};

class Jobs {
public:
    /* Starts two workers. At most `most` jobs are in hand at a time. */
    explicit Jobs(std::size_t most)
    {
        (void)most;
    }

    /* An eventfd, readable as soon as deliver() has something to give. */
    int descriptor() const
    {
        return -1;
    }

    /* Gives a job to the workers. False when `most` are in hand already: then nothing has changed. */
    bool submit(int number, std::function<std::string()> work)
    {
        (void)number, (void)work;
        return true;
    }

    /* This job is not delivered any more. */
    void cancel(int number)
    {
        (void)number;
    }

    /* All results whose turn it is, in the order of the submits. */
    std::vector<Result> deliver()
    {
        return {};
    }
};

int main()
{
    // Submit two jobs of which the second one is done first.
    // Wait for the descriptor and print what is delivered.
}
