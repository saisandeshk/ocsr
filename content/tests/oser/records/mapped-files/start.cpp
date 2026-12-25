#include <cstddef>
#include <iostream>
#include <span>
#include <string_view>
#include <system_error>

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

/* The bytes of a file, mapped for reading as long as this object lives. */
class mapping {
public:
    explicit mapping(const char *path)
    {
        (void)path;
    }

    std::span<const std::byte> bytes() const
    {
        return {};
    }
};

/* The bytes before the first line break, or all when there is none. */
std::string_view first_line(std::string_view text)
{
    (void)text;
    return {};
}

int main(int argc, char **argv)
{
    // Print the first line of the file at argv[1].
    (void)argc, (void)argv;
}
