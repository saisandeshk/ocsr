/* The library. The declarations belong in librecords.h, for records.cpp and firsthex.cpp too. */
#include <cstddef>
#include <memory>
#include <span>
#include <variant>

enum class problem { short_header, short_body, too_long };

struct failure {
    problem what;
    std::size_t offset; /* where the record begins that is broken */
};
struct record {
    std::span<const std::byte> payload; /* borrowed from the source */
};
struct clean_end {};
using outcome = std::variant<record, clean_end, failure>;

/* Where bytes come from. They are good as long as the source lives. */
class byte_source {
public:
    virtual ~byte_source() = default;
    virtual std::span<const std::byte> bytes() const = 0;
};

/* Borrows bytes that somebody else keeps. */
class memory_source : public byte_source {
public:
    explicit memory_source(std::span<const std::byte> bytes)
    {
        (void)bytes;
    }

    std::span<const std::byte> bytes() const override
    {
        return {};
    }
};

/* Owns a mapping of a file. */
class file_source : public byte_source {
public:
    explicit file_source(const char *path);
    ~file_source() override;
    std::span<const std::byte> bytes() const override
    {
        return {};
    }
};

/* Reads records from a source that it owns and that can be replaced. */
class source_reader {
public:
    explicit source_reader(std::unique_ptr<byte_source> source);
    void replace(std::unique_ptr<byte_source> source);
    void open(const char *path);
    outcome next();
};

/* What follows stays in this file. */

file_source::file_source(const char *path)
{
    (void)path;
}

file_source::~file_source() {}

source_reader::source_reader(std::unique_ptr<byte_source> source)
{
    (void)source;
}

void source_reader::replace(std::unique_ptr<byte_source> source)
{
    (void)source;
}

void source_reader::open(const char *path)
{
    (void)path;
}

outcome source_reader::next()
{
    return clean_end{};
}
