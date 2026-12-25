#include <iostream>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

struct Request {
    std::string method, target, version;
    /* Name and value, in the order in which they came. */
    std::vector<std::pair<std::string, std::string>> headers;
};

enum class Parse { More, Done, Bad };

class Parser {
public:
    /* Takes the next bytes of a connection, however few they are. */
    void feed(std::string_view bytes)
    {
        (void)bytes;
    }

    /* Done: the next request was complete and is in r now. More: its end has not come yet.
       Bad: it cannot be used, and neither can anything after it. */
    Parse next(Request &r)
    {
        (void)r;
        return Parse::More;
    }
};

int main()
{
    // Read a few bytes at a time from the standard input and print every request that is complete.
}
