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
    if (length > bytes.size() - header)
        return state::cut;
    std::string_view value = bytes.substr(header, length);
    if (get32(bytes, 12) != crc32(value, crc32(bytes.substr(0, 12))))
        return state::damaged;
    r = { get32(bytes, 4), std::string(value) };
    return state::whole;
}

/* The whole records at the beginning of a journal, and what comes behind them. */
struct recovered {
    struct found {
        std::size_t at;
        record r;
    };
    std::vector<found> records;
    std::size_t end = 0; /* of the last whole record */
    state rest = state::whole;
};

/* Whether a whole record begins somewhere behind `at`. Then the one at `at` is not the last, and no write was
   interrupted there: its length is damaged. */
static bool more_behind(std::string_view bytes, std::size_t at)
{
    record r;
    while (++at + header <= bytes.size())
        if (decode(bytes.substr(at), r) == state::whole)
            return true;
    return false;
}

static recovered recover(std::string_view bytes)
{
    recovered all;
    while (all.end < bytes.size()) {
        record r;
        all.rest = decode(bytes.substr(all.end), r);
        if (all.rest == state::cut && more_behind(bytes, all.end))
            all.rest = state::damaged;
        if (all.rest == state::damaged && get32(bytes, all.end + 8) <= bytes.size() - all.end - header) {
            all.end += header + get32(bytes, all.end + 8);
            all.rest = state::whole;
            continue;
        }
        if (all.rest != state::whole)
            break;
        std::size_t size = header + r.value.size();
        all.records.push_back({ all.end, std::move(r) });
        all.end += size;
    }
    return all;
}

/* Adds a record for each value to the end of the journal. */
static void append(const std::string &path, const std::vector<std::string> &values)
{
    file journal(path, O_RDWR | O_CREAT | O_APPEND);
    const recovered before = recover(journal.read_all());
    if (before.rest != state::whole)
        throw std::runtime_error("the journal has to be repaired first");
    std::uint32_t number = before.records.empty() ? 0 : before.records.back().r.number;
    std::string more;
    for (const std::string &value : values)
        more += encode({ ++number, value });
    journal.write_all(more);
}

int main(int argc, char **argv)
{
    std::vector<std::string> args(argv + 1, argv + argc);
    try {
        if (args.size() >= 2 && args[0] == "append") {
            append(args[1], { args.begin() + 2, args.end() });
            return 0;
        }
        if (args.size() != 2 || args[0] != "recover") {
            std::cerr << "usage: recovery append FILE VALUE... | recover FILE\n";
            return 2;
        }
        const recovered all = recover(file(args[1], O_RDONLY).read_all());
        for (const auto &[at, r] : all.records)
            std::cout << at << ' ' << r.number << " \"" << r.value << "\"\n";
        if (all.rest == state::whole)
            std::cout << "complete\n";
        else
            std::cout << (all.rest == state::cut ? "partial" : "damaged") << " at " << all.end << '\n';
        return all.rest == state::damaged;
    } catch (const std::exception &e) {
        std::cerr << "recovery: " << e.what() << '\n';
        return 1;
    }
}
