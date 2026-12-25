#include <fstream>
#include <iterator>
#include <cerrno>
#include <cstddef>
#include <functional>
#include <iostream>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <system_error>
#include <variant>
#include <vector>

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

enum class problem { short_header, short_body, too_long };

struct failure {
    problem what;
    std::size_t offset; /* where the record begins that is broken */
};
struct record {
    std::span<const std::byte> payload; /* borrowed from the input */
};
struct clean_end {};
using outcome = std::variant<record, clean_end, failure>;

/* Reads records from bytes that it borrows. */
class record_reader {
public:
    static constexpr std::size_t header = 2, longest = 4096;

    explicit record_reader(std::span<const std::byte> bytes) : input(bytes) {}

    /* The next record. After the end or a failure it stays where it is and says the same again. */
    outcome next()
    {
        const auto rest = input.subspan(at);
        if (rest.empty())
            return clean_end{};
        if (rest.size() < header)
            return failure{ problem::short_header, at };
        const auto length = std::to_integer<std::size_t>(rest[0]) << 8 | std::to_integer<std::size_t>(rest[1]);
        if (length > longest)
            return failure{ problem::too_long, at };
        if (length > rest.size() - header)
            return failure{ problem::short_body, at };
        at += header + length;
        return record{ rest.subspan(header, length) };
    }

private:
    std::span<const std::byte> input;
    std::size_t at = 0;
};

/* Where bytes come from. They are good as long as the source lives. */
class byte_source {
public:
    virtual ~byte_source() = default;
    virtual std::span<const std::byte> bytes() const = 0;
};

/* Borrows bytes that somebody else keeps. */
class memory_source : public byte_source {
public:
    explicit memory_source(std::span<const std::byte> bytes) : view(bytes) {}

    std::span<const std::byte> bytes() const override
    {
        return view;
    }

private:
    std::span<const std::byte> view;
};

/* Owns a mapping of a file. */
class file_source : public byte_source {
public:
    explicit file_source(const char *path) : file(path) {}

    std::span<const std::byte> bytes() const override
    {
        return file.bytes();
    }

private:
    mapping file;
};

/* Calls visit with each complete payload. Returns the failure at which it stopped, if there was one.
   It does not keep visit, so what that borrows only has to last until this returns. */
std::optional<failure> for_each_record(const byte_source &from,
                                       const std::function<void(std::span<const std::byte>)> &visit)
{
    std::span<const std::byte> bytes;
    if (const auto *m = dynamic_cast<const memory_source *>(&from))
        bytes = m->bytes();
    else if (const auto *f = dynamic_cast<const file_source *>(&from))
        bytes = f->bytes();
    record_reader reader(bytes);
    for (;;) {
        const outcome o = reader.next();
        if (const auto *r = std::get_if<record>(&o))
            visit(r->payload);
        else if (const auto *f = std::get_if<failure>(&o))
            return *f;
        else
            return {};
    }
}

int main(int argc, char **argv)
{
    const std::string kind = argc == 3 ? argv[1] : "";
    if (kind != "file" && kind != "memory") {
        std::cerr << "usage: count file|memory path\n";
        return 2;
    }
    try {
        std::vector<char> memory; // lives longer than the source that borrows it
        std::unique_ptr<byte_source> from;
        if (kind == "file") {
            from = std::make_unique<file_source>(argv[2]);
        } else {
            std::ifstream file(argv[2], std::ios::binary);
            if (!file)
                throw std::system_error(errno, std::generic_category(), argv[2]);
            memory.assign(std::istreambuf_iterator<char>(file), {});
            from = std::make_unique<memory_source>(std::as_bytes(std::span(memory)));
        }
        std::size_t records = 0, bytes = 0;
        const auto broken = for_each_record(*from, [&](std::span<const std::byte> payload) {
            records++;
            bytes += payload.size();
        });
        std::cout << records << " records, " << bytes << " bytes\n";
        if (broken) {
            std::cerr << "count: " << argv[2] << ": the record at offset " << broken->offset << " is broken\n";
            return 1;
        }
    } catch (const std::exception &e) {
        std::cerr << "count: " << e.what() << '\n';
        return 1;
    }
}
