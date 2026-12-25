/* librecords: records of a length and that many bytes, in files and in memory.

   Who lives longer: the payload of a record is borrowed from its source, so the source has to outlive it. In a
   source_reader that is until the source is replaced. A memory_source borrows as well: its bytes have to outlive the
   source. A file_source owns its mapping. */
#pragma once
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
    std::span<const std::byte> payload;
};
struct clean_end {};
using outcome = std::variant<record, clean_end, failure>;

class byte_source {
public:
    virtual ~byte_source() = default;
    virtual std::span<const std::byte> bytes() const = 0;
};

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

class file_source : public byte_source {
public:
    /* Throws a std::system_error when the file cannot be mapped. */
    explicit file_source(const char *path);
    ~file_source() override;
    file_source(const file_source &) = delete;
    file_source &operator=(const file_source &) = delete;
    std::span<const std::byte> bytes() const override
    {
        return view;
    }

private:
    std::span<const std::byte> view;
};

/* Reads records from a source that it owns. A source whose first record is broken is refused with an exception, and then
   the reader is what it was before. */
class source_reader {
public:
    explicit source_reader(std::unique_ptr<byte_source> source);
    void replace(std::unique_ptr<byte_source> source);
    void open(const char *path);

    /* The next record. After the end or a failure it says the same again. */
    outcome next();

private:
    struct in_use {
        std::unique_ptr<byte_source> source;
        std::span<const std::byte> bytes;
        std::size_t at = 0;
    };
    static in_use checked(std::unique_ptr<byte_source> source);
    static outcome read(in_use &from);

    in_use now;
};
