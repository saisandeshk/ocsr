Six files stand side by side: the library `librecords.cpp` with its public header `librecords.h`, the two clients `records.cpp` and `firsthex.cpp`, and the formatter `hex.c` with `hex.h`. The tests build the library into `librecords.a` as C++20, `hex.c` as C17, and each client with both of them. This is what the header of the library offers, all of it from your earlier steps:

```cpp
enum class problem { short_header, short_body, too_long };
struct failure { problem what; std::size_t offset; };
struct record { std::span<const std::byte> payload; };
struct clean_end {};
using outcome = std::variant<record, clean_end, failure>;

class byte_source;     /* as in the step on virtual dispatch */
class memory_source;
class file_source;

class source_reader {  /* as in the step on exception safety */
public:
    explicit source_reader(std::unique_ptr<byte_source> source);
    void replace(std::unique_ptr<byte_source> source);
    void open(const char *path);
    outcome next();
};
```

And this is all of `hex.h`, which C and C++ can both include:

```c
/* Writes the bytes as text, "48 69", with a zero at the end. Returns 0, or
   -1 when that does not fit into `room` characters. */
int format_hex(const unsigned char *bytes, size_t size,
               char *to, size_t room);
```

- `./records file <path>` and `./records memory <path>` print the number of complete records, a colon and the length of each. `memory` reads the file into memory first.
- `./firsthex file <path>` and `./firsthex memory <path>` print the first payload in hex, and nothing when there are no records.
- A client that meets a broken record says `offset` and the number on standard error and ends with status 1. `firsthex` does not look behind the first record.
- Several files of a program may include `librecords.h`.

```console
$ printf '\0\2Hi\0\0\0\5cut' > broken
$ ./records file broken
2 records: 2 0
records: broken: the record at offset 6 is broken
$ ./firsthex memory broken
48 69
```

The visitors and the memory resources are not tested.
