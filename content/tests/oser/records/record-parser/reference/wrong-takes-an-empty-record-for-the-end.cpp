#include <concepts>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <iterator>
#include <span>
#include <string>
#include <string_view>
#include <variant>

template <class T>
concept wire_integer = std::same_as<T, std::uint16_t> || std::same_as<T, std::uint32_t>;

/* The number in the first bytes, the high byte first. The caller has made sure that there are enough. */
template <wire_integer T>
constexpr T read_big(std::span<const std::byte> from)
{
    T n = 0;
    for (std::byte b : from.first(sizeof(T)))
        n = static_cast<T>(n << 8 | std::to_integer<T>(b));
    return n;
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
    static constexpr std::size_t header = sizeof(std::uint16_t), longest = 4096;

    explicit record_reader(std::span<const std::byte> bytes) : input(bytes) {}

    /* The next record. After the end or a failure it stays where it is and says the same again. */
    outcome next()
    {
        const auto rest = input.subspan(at);
        if (rest.empty())
            return clean_end{};
        if (rest.size() < header)
            return failure{ problem::short_header, at };
        const std::size_t length = read_big<std::uint16_t>(rest);
        if (length > longest)
            return failure{ problem::too_long, at };
        if (length > rest.size() - header)
            return failure{ problem::short_body, at };
        if (length == 0)
            return clean_end{};
        at += header + length;
        return record{ rest.subspan(header, length) };
    }

private:
    std::span<const std::byte> input;
    std::size_t at = 0;
};

/* The same bytes as text, without a copy. */
std::string_view as_text(std::span<const std::byte> bytes)
{
    return { reinterpret_cast<const char *>(bytes.data()), bytes.size() };
}

/* Prints the records of the standard input as text. */
int main()
{
    const std::string input{ std::istreambuf_iterator<char>(std::cin), {} };
    record_reader reader(std::as_bytes(std::span(input)));
    for (;;) {
        const outcome o = reader.next();
        if (std::holds_alternative<clean_end>(o))
            return 0;
        if (const auto *f = std::get_if<failure>(&o)) {
            std::cerr << "the record at offset " << f->offset << " is broken\n";
            return 1;
        }
        std::cout << as_text(std::get<record>(o).payload) << '\n';
    }
}
