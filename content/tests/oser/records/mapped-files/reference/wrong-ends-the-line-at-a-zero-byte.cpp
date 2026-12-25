#include <cerrno>
#include <cstddef>
#include <iostream>
#include <span>
#include <string_view>
#include <system_error>

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

/* A descriptor and the duty to close it. */
class descriptor {
public:
    explicit descriptor(int fd) : number(fd) {}
    ~descriptor()
    {
        if (number >= 0)
            close(number);
    }
    descriptor(const descriptor &) = delete;
    descriptor &operator=(const descriptor &) = delete;

    int get() const
    {
        return number;
    }

private:
    int number;
};

/* The bytes of a file, mapped for reading as long as this object lives. */
class mapping {
public:
    explicit mapping(const char *path)
    {
        // Closed at the end of this function, however it ends: a mapping does not need its descriptor.
        const descriptor fd(open(path, O_RDONLY | O_CLOEXEC));
        struct stat s;
        if (fd.get() < 0 || fstat(fd.get(), &s) < 0)
            throw std::system_error(errno, std::generic_category(), path);
        if (s.st_size == 0)
            return; // a mapping of no bytes would be an error
        const auto size = static_cast<std::size_t>(s.st_size);
        void *at = mmap(nullptr, size, PROT_READ, MAP_PRIVATE, fd.get(), 0);
        if (at == MAP_FAILED)
            throw std::system_error(errno, std::generic_category(), path);
        view = { static_cast<const std::byte *>(at), size };
    }
    ~mapping()
    {
        if (!view.empty())
            munmap(const_cast<std::byte *>(view.data()), view.size());
    }
    mapping(const mapping &) = delete;
    mapping &operator=(const mapping &) = delete;

    std::span<const std::byte> bytes() const
    {
        return view;
    }

private:
    std::span<const std::byte> view;
};

/* The bytes before the first line break, or all when there is none. */
std::string_view first_line(std::string_view text)
{
    std::size_t n = 0;
    while (text.data()[n] != '\n' && text.data()[n] != '\0')
        n++;
    return { text.data(), n };
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: firstline file\n";
        return 2;
    }
    try {
        const mapping file(argv[1]);
        const auto bytes = file.bytes();
        if (bytes.empty())
            std::cout << "0 bytes\n";
        else
            std::cout << first_line({ reinterpret_cast<const char *>(bytes.data()), bytes.size() }) << '\n';
    } catch (const std::exception &e) {
        std::cerr << "firstline: " << e.what() << '\n';
        return 1;
    }
}
