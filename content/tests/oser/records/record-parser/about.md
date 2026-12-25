The tests use the following. What the reader keeps in private is up to you.

```cpp
/* The number in the first bytes, the high byte first. The caller has made
   sure that there are enough. Usable at compile time. T is std::uint16_t or
   std::uint32_t; signed and floating types and bool are refused. */
template </* your concept */ T>
constexpr T read_big(std::span<const std::byte> from);

enum class problem { short_header, short_body, too_long };
struct failure { problem what; std::size_t offset; };
struct record { std::span<const std::byte> payload; };
struct clean_end {};
using outcome = std::variant<record, clean_end, failure>;

class record_reader {
public:
    explicit record_reader(std::span<const std::byte> input);
    outcome next();
};

/* The same bytes as text, without a copy. */
std::string_view as_text(std::span<const std::byte> bytes);
```

- A record is a length of two bytes and then that many bytes. The payload is a view into the input.
- The offset of a failure is the place of the first byte of the record that is broken.
- A length above 4096 is `too_long`, also when so many bytes are there, and also when they are not.
- After the end and after a failure, `next` gives the same again.

What `main` does is up to you.
