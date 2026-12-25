#include <cerrno>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <system_error>

#include <fcntl.h>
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

/* A regular file that is open for reading as long as this object lives. */
class file {
public:
    // The descriptor has an owner before anything else can fail: a member that is complete is destroyed
    // when the constructor throws, the file itself is not.
    explicit file(const char *path) : owned(open(path, O_RDONLY | O_CLOEXEC))
    {
        struct stat s;
        if (owned.get() < 0 || fstat(owned.get(), &s) < 0)
            throw std::system_error(errno, std::generic_category(), path);
        if (!S_ISREG(s.st_mode))
            throw std::runtime_error(std::string(path) + ": not a regular file");
        bytes = static_cast<std::uint64_t>(s.st_size);
    }

    int fd() const
    {
        return owned.get();
    }

    std::uint64_t size() const
    {
        return bytes;
    }

private:
    descriptor owned;
    std::uint64_t bytes;
};

int main(int argc, char **argv)
{
    int status = 0;
    for (int i = 1; i < argc; i++) {
        try {
            std::cout << file(argv[i]).size() << '\n';
        } catch (const std::exception &e) {
            std::cerr << "fdinfo: " << e.what() << '\n';
            status = 1;
        }
    }
    return status;
}
