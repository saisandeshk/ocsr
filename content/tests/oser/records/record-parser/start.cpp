#include <cstddef>
#include <cstdint>
#include <span>
#include <string_view>
#include <variant>

/* The number in the first bytes, the high byte first. T still accepts every type. */
template <class T>
constexpr T read_big(std::span<const std::byte> from)
{
    (void)from;
    return T();
}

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
    explicit record_reader(std::span<const std::byte> input)
    {
        (void)input;
    }

    outcome next()
    {
        return clean_end{};
    }
};

/* The same bytes as text, without a copy. */
std::string_view as_text(std::span<const std::byte> bytes)
{
    (void)bytes;
    return {};
}

int main()
{
}
