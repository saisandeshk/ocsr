#include <concepts>
#include <cstddef>
#include <functional>
#include <iostream>
#include <iterator>
#include <optional>
#include <span>
#include <string>
#include <utility>
#include <variant>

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

/* What can be called with a payload. The result is not used. */
template <class V>
concept record_visitor = std::invocable<V &, std::span<const std::byte>>;

/* Calls visit with each complete payload. Returns the failure at which it stopped, if there was one. */
template <record_visitor V>
std::optional<failure> visit_records(std::span<const std::byte> input, V &&visit)
{
    record_reader reader(input);
    for (;;) {
        const outcome o = reader.next();
        if (const auto *r = std::get_if<record>(&o))
            std::invoke(visit, r->payload); // not forwarded: it is called again for the next one
        else if (const auto *f = std::get_if<failure>(&o))
            return *f;
        else
            return {};
    }
}

/* The same with a visitor that can be exchanged while the program runs. It is kept until then, so what it borrows has to
   live as long. */
class record_parser {
public:
    using visitor = std::function<void(std::span<const std::byte>)>;

    explicit record_parser(const visitor &v) : visit(&v) {}

    void set_visitor(const visitor &v)
    {
        visit = &v;
    }

    std::optional<failure> parse(std::span<const std::byte> input)
    {
        return visit_records(input, *visit);
    }

private:
    const visitor *visit;
};

/* Counts the records of the standard input in both ways. */
int main()
{
    const std::string input{ std::istreambuf_iterator<char>(std::cin), {} };
    const auto bytes = std::as_bytes(std::span(input));
    std::size_t records = 0, total = 0;
    const auto count = [&](std::span<const std::byte> payload) {
        records++;
        total += payload.size();
    };
    visit_records(bytes, count);
    std::cout << "template: " << records << " records, " << total << " bytes\n";
    records = total = 0;
    record_parser(count).parse(bytes);
    std::cout << "function: " << records << " records, " << total << " bytes\n";
}
