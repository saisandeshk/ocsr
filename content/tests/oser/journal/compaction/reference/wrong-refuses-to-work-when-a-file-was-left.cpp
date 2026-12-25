#include <cerrno>
#include <cstdio>
#include <fcntl.h>
#include <filesystem>
#include <iostream>
#include <map>
#include <string>
#include <string_view>
#include <system_error>
#include <unistd.h>

[[noreturn]] static void fail(const std::string &what)
{
    throw std::system_error(errno, std::generic_category(), what);
}

/* An open file, which is closed when this object goes. */
class file {
    int fd;

public:
    file(const std::string &path, int flags) : fd(open(path.c_str(), flags | O_CLOEXEC, 0666))
    {
        if (fd < 0)
            fail(path);
    }
    file(const file &) = delete;
    file &operator=(const file &) = delete;
    ~file()
    {
        close(fd);
    }

    std::string read_all() const
    {
        std::string all;
        char some[65536];
        for (ssize_t n; (n = read(fd, some, sizeof some)) != 0;) {
            if (n < 0 && errno != EINTR)
                fail("read");
            if (n > 0)
                all.append(some, std::size_t(n));
        }
        return all;
    }

    /* One call may take only a part of the bytes. */
    void write_all(std::string_view bytes) const
    {
        while (!bytes.empty()) {
            ssize_t n = write(fd, bytes.data(), bytes.size());
            if (n < 0 && errno != EINTR)
                fail("write");
            if (n > 0)
                bytes.remove_prefix(std::size_t(n));
        }
    }

    void sync() const
    {
        if (fsync(fd) < 0)
            fail("fsync");
    }
};

/* Puts these bytes at `path`. Whoever looks there, also after a crash, finds the old file or the new one, and never
   a part of one. */
static void replace_file(const std::string &path, std::string_view bytes)
{
    const std::string fresh = path + ".new"; /* beside it: rename does not go from one file system to another */
    try {
        file f(fresh, O_WRONLY | O_CREAT | O_EXCL);
        f.write_all(bytes);
        f.sync(); /* first the content, then the name */
        if (rename(fresh.c_str(), path.c_str()) < 0)
            fail("rename");
    } catch (const std::system_error &e) {
        if (e.code() != std::errc::file_exists)
            unlink(fresh.c_str());
        throw;
    }
    const std::string folder = std::filesystem::path(path).parent_path();
    file(folder.empty() ? "." : folder, O_RDONLY | O_DIRECTORY).sync(); /* the name is kept there */
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        std::cerr << "usage: compaction SNAPSHOT < HISTORY\n";
        return 2;
    }
    std::map<std::string, std::string> values;
    for (std::string line; std::getline(std::cin, line);) {
        std::size_t equals = line.find('=');
        if (equals != std::string::npos)
            values[line.substr(0, equals)] = line.substr(equals + 1);
        else if (line.starts_with("delete "))
            values.erase(line.substr(7));
    }
    std::string snapshot;
    for (const auto &[key, value] : values)
        snapshot += key + '=' + value + '\n';
    try {
        replace_file(argv[1], snapshot);
    } catch (const std::exception &e) {
        std::cerr << "compaction: " << e.what() << '\n';
        return 1;
    }
}
