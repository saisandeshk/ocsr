#include <cerrno>
#include <cstddef>
#include <iostream>
#include <memory>
#include <string>
#include <system_error>
#include <utility>

#include <fcntl.h>
#include <unistd.h>

/* Owns an open descriptor, or none. */
class descriptor {
public:
    explicit descriptor(int fd = -1) noexcept : number(fd) {}
    ~descriptor()
    {
        release();
    }
    descriptor(descriptor &&from) noexcept : number(std::exchange(from.number, -1)) {}
    descriptor &operator=(descriptor &&from) noexcept
    {
        // What it had is closed, but not when that is what comes.
        if (this != &from) {
            release();
            number = std::exchange(from.number, -1);
        }
        return *this;
    }

    int get() const
    {
        return number;
    }

private:
    void release()
    {
        if (number >= 0)
            close(number);
    }

    int number;
};

/* Owns an array of bytes, or nothing. The pointer releases the array and forbids copies. The length has to
   follow it by hand: a number that is moved is copied. */
class buffer {
public:
    buffer() = default;
    explicit buffer(std::size_t size) : bytes(std::make_unique<std::byte[]>(size)), length(size) {}
    buffer(buffer &&from) noexcept : bytes(std::move(from.bytes)), length(std::exchange(from.length, 0)) {}
    buffer &operator=(buffer &&from) noexcept
    {
        bytes = std::move(from.bytes);
        length = std::exchange(from.length, 0);
        return *this;
    }

    std::byte *data()
    {
        return bytes.get();
    }

    std::size_t size() const
    {
        return length;
    }

    /* Forgets everything behind the first `size` bytes. */
    void shorten(std::size_t size)
    {
        length = std::min(length, size);
    }

private:
    std::unique_ptr<std::byte[]> bytes;
    std::size_t length = 0;
};

/* Reads this many bytes, fewer only when the input ends before that. */
buffer read_bytes(const descriptor &from, std::size_t size)
{
    buffer b(size);
    std::size_t have = 0;
    while (have < size) {
        ssize_t n = read(from.get(), b.data() + have, size - have);
        if (n < 0 && errno == EINTR)
            continue;
        if (n < 0)
            throw std::system_error(errno, std::generic_category(), "read");
        if (n == 0)
            break;
        have += static_cast<std::size_t>(n);
    }
    b.shorten(have);
    return b;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: move file size\n";
        return 2;
    }
    try {
        descriptor file(open(argv[1], O_RDONLY | O_CLOEXEC));
        if (file.get() < 0)
            throw std::system_error(errno, std::generic_category(), argv[1]);
        buffer first = read_bytes(file, std::stoul(argv[2]));
        const std::byte *before = first.data();
        buffer second = std::move(first);
        std::cout << second.size() << " bytes\n"
                  << "same allocation: " << (second.data() == before ? "yes" : "no") << '\n';
    } catch (const std::exception &e) {
        std::cerr << "move: " << e.what() << '\n';
        return 1;
    }
}
