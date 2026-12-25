#include <cerrno>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <system_error>

#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

/* A regular file that is open for reading as long as this object lives. */
class file {
public:
    explicit file(const char *path) : number(open(path, O_RDONLY | O_CLOEXEC))
    {
        struct stat s;
        if (number < 0 || fstat(number, &s) < 0)
            throw std::system_error(errno, std::generic_category(), path);
        if (!S_ISREG(s.st_mode))
            throw std::runtime_error(std::string(path) + ": not a regular file");
        bytes = static_cast<std::uint64_t>(s.st_size);
    }

    ~file()
    {
        close(number);
    }
    file(const file &) = delete;
    file &operator=(const file &) = delete;

    int fd() const
    {
        return number;
    }

    std::uint64_t size() const
    {
        return bytes;
    }

private:
    int number;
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
