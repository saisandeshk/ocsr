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

/* Reads records from a source that it owns and that can be replaced. */
class source_reader {
public:
    explicit source_reader(std::unique_ptr<byte_source> source) : now(checked(std::move(source))) {}

    /* Goes over to another source, or throws and stays as it is. */
    void replace(std::unique_ptr<byte_source> source)
    {
        in_use next = checked(std::move(source)); // everything that can fail
        now = std::move(next);                    // nothing here can
    }

    /* The same with the file at this path. */
    void open(const char *path)
    {
        replace(std::make_unique<file_source>(path));
    }

    /* The next record of the source that is in use now. */
    outcome next()
    {
        return now.records.next();
    }

private:
    /* A source and how far it was read belong together: they change in one step. */
    struct in_use {
        std::unique_ptr<byte_source> source;
        record_reader records;
    };
    static_assert(std::is_nothrow_move_assignable_v<in_use>);

    /* Tries the first record. A source that is refused goes with the parameter that owns it. */
    static in_use checked(std::unique_ptr<byte_source> source)
    {
        if (!source)
            throw std::invalid_argument("there is no source");
        const record_reader from_the_start(source->bytes());
        record_reader trial = from_the_start;
        if (std::holds_alternative<failure>(trial.next()))
            throw std::runtime_error("the first record is broken");
        return { std::move(source), from_the_start };
    }

    in_use now;
};

/* Prints the records of each file as text. A file that is refused does not keep the ones before from being read. */
int main(int argc, char **argv)
{
    source_reader reader(std::make_unique<memory_source>(std::span<const std::byte>()));
    int status = 0;
    for (int i = 1; i < argc; i++) {
        try {
            reader.open(argv[i]);
        } catch (const std::exception &e) {
            std::cerr << argv[i] << ": " << e.what() << '\n';
            status = 1;
        }
        for (outcome o = reader.next(); const auto *r = std::get_if<record>(&o); o = reader.next()) {
            std::cout.write(reinterpret_cast<const char *>(r->payload.data()), static_cast<std::streamsize>(r->payload.size()));
            std::cout << '\n';
        }
    }
    return status;
}
