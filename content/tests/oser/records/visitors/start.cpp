#include <cstddef>
#include <functional>
#include <optional>
#include <span>

enum class problem { short_header, short_body, too_long };

struct failure {
    problem what;
    std::size_t offset; /* where the record begins that is broken */
};

/* What can be called with a payload. This still says yes to everything. */
template <class V>
concept record_visitor = true;

/* Calls visit with each complete payload. Returns the failure at which it stopped, if there was one. */
template <record_visitor V>
std::optional<failure> visit_records(std::span<const std::byte> input, V &&visit)
{
    (void)input, (void)visit;
    return {};
}

/* The same with a visitor that can be exchanged while the program runs. */
class record_parser {
public:
    using visitor = std::function<void(std::span<const std::byte>)>;

    explicit record_parser(visitor v)
    {
        (void)v;
    }

    void set_visitor(visitor v)
    {
        (void)v;
    }

    std::optional<failure> parse(std::span<const std::byte> input)
    {
        (void)input;
        return {};
    }
};

int main()
{
}
