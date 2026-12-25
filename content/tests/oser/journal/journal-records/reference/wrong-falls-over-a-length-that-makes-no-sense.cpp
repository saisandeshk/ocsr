#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <fcntl.h>
#include <iostream>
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

/* A record is a header of four numbers, each four bytes with the low one first, and then the value:
   version, number of the record, length of the value, and a CRC-32 of these three and the value. */
constexpr std::uint32_t version = 1;
constexpr std::size_t header = 16;

struct record {
    std::uint32_t number;
    std::string value;
};

static std::uint32_t crc32(std::string_view bytes, std::uint32_t before = 0)
{
    std::uint32_t crc = ~before;
    for (unsigned char byte : bytes) {
        crc ^= byte;
        for (int bit = 0; bit < 8; bit++)
            crc = crc >> 1 ^ (crc & 1 ? 0xEDB88320u : 0);
    }
    return ~crc;
}

static void put32(std::string &to, std::uint32_t n)
{
    for (int i = 0; i < 4; i++)
        to += char(n >> 8 * i & 0xff);
}

static std::uint32_t get32(std::string_view from, std::size_t at)
{
    std::uint32_t n = 0;
    for (int i = 0; i < 4; i++)
        n |= std::uint32_t(static_cast<unsigned char>(from[at + std::size_t(i)])) << 8 * i;
    return n;
}

static std::string encode(const record &r)
{
    std::string bytes;
    put32(bytes, version);
    put32(bytes, r.number);
    put32(bytes, std::uint32_t(r.value.size()));
    put32(bytes, crc32(r.value, crc32(bytes)));
    return bytes + r.value;
}

enum class state { whole, cut, damaged };

/* Reads the record that these bytes begin with. It is cut when it goes on behind the last byte. */
static state decode(std::string_view bytes, record &r)
{
    if (bytes.size() < header)
        return state::cut;
    if (get32(bytes, 0) != version)
        return state::damaged;
    std::uint32_t length = get32(bytes, 8);
    std::string room(length, ' ');
    if (length > bytes.size() - header)
        return state::cut;
    std::string_view value = bytes.substr(header, length);
    if (get32(bytes, 12) != crc32(value, crc32(bytes.substr(0, 12))))
        return state::damaged;
    r = { get32(bytes, 4), std::string(value) };
    return state::whole;
}

/* Adds a record for each value to the end of the journal. */
static void append(const std::string &path, const std::vector<std::string> &values)
{
    file journal(path, O_RDWR | O_CREAT | O_APPEND);
    const std::string before = journal.read_all();
    std::uint32_t number = 0;
    for (std::size_t at = 0; at < before.size();) {
        record r;
        if (decode(std::string_view(before).substr(at), r) != state::whole)
            throw std::runtime_error("no whole record at " + std::to_string(at) + ": nothing is added behind it");
        number = r.number;
        at += header + r.value.size();
    }
    std::string more;
    for (const std::string &value : values)
        more += encode({ ++number, value });
    journal.write_all(more);
}

/* Prints where each record begins, its number and its value. */
static void list(const std::string &path)
{
    const std::string bytes = file(path, O_RDONLY).read_all();
    for (std::size_t at = 0; at < bytes.size();) {
        record r;
        if (decode(std::string_view(bytes).substr(at), r) != state::whole)
            throw std::runtime_error("no whole record at " + std::to_string(at));
        std::cout << at << ' ' << r.number << " \"" << r.value << "\"\n";
        at += header + r.value.size();
    }
}

int main(int argc, char **argv)
{
    std::vector<std::string> args(argv + 1, argv + argc);
    try {
        if (args.size() >= 2 && args[0] == "append")
            append(args[1], { args.begin() + 2, args.end() });
        else if (args.size() == 2 && args[0] == "list")
            list(args[1]);
        else {
            std::cerr << "usage: journal-records append FILE VALUE... | list FILE\n";
            return 2;
        }
    } catch (const std::runtime_error &e) {
        std::cout.flush();
        std::cerr << "journal-records: " << e.what() << '\n';
        return 1;
    }
}
