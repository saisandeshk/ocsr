#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <system_error>

#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

/* A regular file that is open for reading as long as this object lives. */
class file {
public:
    explicit file(const char *path)
    {
        (void)path;
    }

    int fd() const
    {
        return -1;
    }

    std::uint64_t size() const
    {
        return 0;
    }
};

int main(int argc, char **argv)
{
    // Print the size of the file at each path.
    (void)argc, (void)argv;
}
