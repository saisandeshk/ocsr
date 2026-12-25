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

/* Reads records from a source that it owns and that can be replaced. */
class source_reader {
public:
    explicit source_reader(std::unique_ptr<byte_source> source)
    {
        (void)source;
    }

    /* Goes over to another source, or throws and stays as it is. */
    void replace(std::unique_ptr<byte_source> source)
    {
        (void)source;
    }

    /* The same with the file at this path. */
    void open(const char *path)
    {
        (void)path;
    }

    /* The next record of the source that is in use now. */
    outcome next()
    {
        return clean_end{};
    }
};

int main()
{
}
