#include <algorithm>
#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <fcntl.h>
#include <filesystem>
#include <iostream>
#include <map>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <unistd.h>
#include <vector>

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
        file f(fresh, O_WRONLY | O_CREAT | O_TRUNC);
        f.write_all(bytes);
        f.sync(); /* first the content, then the name */
        if (rename(fresh.c_str(), path.c_str()) < 0)
            fail("rename");
    } catch (...) {
        unlink(fresh.c_str());
        throw;
    }
    const std::string folder = std::filesystem::path(path).parent_path();
    file(folder.empty() ? "." : folder, O_RDONLY | O_DIRECTORY).sync(); /* the name is kept there */
}

/* A record is a header of four numbers, each four bytes with the low one first, and then the key and the value:
   a CRC-32 of all that follows, the operation, and the two lengths. */
constexpr std::size_t header = 16, longest_key = 1000, longest_value = 100000;

enum operation : std::uint32_t { put = 1, remove_key = 2 }; /* another layout would get other numbers */

static std::uint32_t crc32(std::string_view bytes)
{
    std::uint32_t crc = ~0u;
    for (unsigned char byte : bytes) {
        crc ^= byte;
        for (int bit = 0; bit < 8; bit++)
            crc = crc >> 1 ^ (crc & 1 ? 0xEDB88320u : 0);
    }
    return ~crc;
}

static std::string number(std::size_t n)
{
    std::string bytes;
    for (int i = 0; i < 4; i++)
        bytes += char(n >> 8 * i & 0xff);
    return bytes;
}

static std::uint32_t number_at(std::string_view bytes, std::size_t at)
{
    std::uint32_t n = 0;
    for (int i = 0; i < 4; i++)
        n |= std::uint32_t(static_cast<unsigned char>(bytes[at + std::size_t(i)])) << 8 * i;
    return n;
}

static std::string encode(operation what, std::string_view key, std::string_view value)
{
    std::string rest = number(what) + number(key.size()) + number(value.size());
    rest.append(key).append(value);
    return number(crc32(rest)) + rest;
}

struct record {
    operation what;
    std::string_view key, value; /* in the bytes that it was read from */

    std::size_t size() const
    {
        return header + key.size() + value.size();
    }
};

enum class state { whole, cut, damaged };

/* Reads the record that these bytes begin with. It is cut when it goes on behind the last byte. */
static state decode(std::string_view bytes, record &r)
{
    if (bytes.size() < header)
        return state::cut;
    const std::uint32_t what = number_at(bytes, 4), key = number_at(bytes, 8), value = number_at(bytes, 12);
    if ((what != put && what != remove_key) || key > longest_key || value > longest_value)
        return state::damaged;
    if (key + value > bytes.size() - header)
        return state::cut;
    if (number_at(bytes, 0) != crc32(bytes.substr(4, header - 4 + key + value)))
        return state::damaged;
    r = { operation(what), bytes.substr(header, key), bytes.substr(header + key, value) };
    return state::whole;
}

/* Whether a whole record begins somewhere behind the first byte. */
static bool more_behind(std::string_view bytes)
{
    record r;
    for (std::size_t at = 1; at + header <= bytes.size(); at++)
        if (decode(bytes.substr(at), r) == state::whole)
            return true;
    return false;
}

/* The keys and values of the journal in the current directory. */
class store {
    static constexpr const char *path = "kv.log";

    std::string bytes;                               /* all of the journal */
    std::size_t end = 0;                             /* of its last whole record */
    std::map<std::string_view, std::string_view> index; /* the last value of each key, in `bytes` */

    /* When this returns, the record is on the disk. */
    void append(const std::string &fresh)
    {
        if (end < bytes.size()) /* a record that was interrupted: nobody was told that it is there */
            std::filesystem::resize_file(path, end);
        const file journal(path, O_WRONLY | O_CREAT | O_APPEND);
        journal.write_all(fresh);
        journal.sync();
        /* The name too. It can be new even if the file was there: the run that made it may have been killed. */
        file(".", O_RDONLY | O_DIRECTORY).sync();
    }

public:
    store()
    {
        if (std::filesystem::exists(path))
            bytes = file(path, O_RDONLY).read_all();
        while (end < bytes.size()) {
            const std::string_view rest = std::string_view(bytes).substr(end);
            record r;
            state s = decode(rest, r);
            if (s == state::cut && !more_behind(rest))
                break;
            if (s != state::whole)
                throw std::runtime_error("the record at byte " + std::to_string(end) + " of the journal is damaged");
            if (r.what == ::put)
                index.insert_or_assign(r.key, r.value);
            else
                index.erase(r.key);
            end += r.size();
        }
    }
    store(const store &) = delete; /* the index points into the bytes */
    store &operator=(const store &) = delete;

    std::optional<std::string_view> get(std::string_view key) const
    {
        auto at = index.find(key);
        return at == index.end() ? std::nullopt : std::optional(at->second);
    }

    void put(std::string_view key, std::string_view value)
    {
        if (key.empty() || key.size() > longest_key || value.size() > longest_value)
            throw std::length_error("a key has 1 to 1000 bytes, and a value at most 100000");
        append(encode(::put, key, value));
    }

    void remove(std::string_view key)
    {
        /* Also when the key is gone: the record that says so may be from a killed run, and not on the disk. */
        append(encode(remove_key, key, ""));
    }

    /* A new journal with one record for each key takes the place of the old one. */
    void compact() const
    {
        std::string all;
        for (const auto &[key, value] : index)
            all += encode(::put, key, value);
        replace_file(path, all);
    }
};

int main(int argc, char **argv)
{
    const std::vector<std::string> args(argv + 1, argv + argc);
    try {
        if (args.size() == 3 && args[0] == "put") {
            store().put(args[1], args[2]);
        } else if (args.size() == 2 && args[0] == "delete") {
            store().remove(args[1]);
        } else if (args.size() == 1 && args[0] == "compact") {
            store().compact();
        } else if (args.size() == 2 && args[0] == "get") {
            const store all;
            const auto value = all.get(args[1]);
            if (!value)
                return 1;
            if (!(std::cout << *value << '\n' << std::flush))
                throw std::runtime_error("the value could not be printed");
        } else {
            std::cerr << "usage: kv put KEY VALUE | get KEY | delete KEY | compact\n";
            return 2;
        }
        return 0;
    } catch (const std::exception &e) {
        std::cerr << "kv: " << e.what() << '\n';
        return 2;
    }
}
