#include <cstddef>
#include <iostream>
#include <memory>
#include <system_error>
#include <utility>

#include <fcntl.h>
#include <unistd.h>

/* Owns an open descriptor, or none. */
class descriptor {
public:
    explicit descriptor(int fd = -1)
    {
        (void)fd;
    }

    int get() const
    {
        return -1;
    }
};

/* Owns an array of bytes, or nothing. */
class buffer {
public:
    buffer() {}

    explicit buffer(std::size_t size)
    {
        (void)size;
    }

    std::byte *data()
    {
        return nullptr;
    }

    std::size_t size() const
    {
        return 0;
    }
};

/* Reads this many bytes, fewer only when the input ends before that. */
buffer read_bytes(const descriptor &from, std::size_t size)
{
    (void)from, (void)size;
    return buffer();
}

int main(int argc, char **argv)
{
    // Read the file at argv[1] into a buffer of argv[2] bytes and move that into another one.
    (void)argc, (void)argv;
}
