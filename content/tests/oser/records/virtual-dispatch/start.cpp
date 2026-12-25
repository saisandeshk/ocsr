#include <cstddef>
#include <functional>
#include <iostream>
#include <memory>
#include <optional>
#include <span>

enum class problem { short_header, short_body, too_long };

struct failure {
    problem what;
    std::size_t offset; /* where the record begins that is broken */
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
    explicit file_source(const char *path)
    {
        (void)path;
    }

    std::span<const std::byte> bytes() const override
    {
        return {};
    }
};

/* Calls visit with each complete payload. Returns the failure at which it stopped, if there was one. */
std::optional<failure> for_each_record(const byte_source &from,
                                       const std::function<void(std::span<const std::byte>)> &visit)
{
    (void)from, (void)visit;
    return {};
}

int main(int argc, char **argv)
{
    // Take the source that argv[1] names, "file" or "memory", and count the records in argv[2].
    (void)argc, (void)argv;
}
