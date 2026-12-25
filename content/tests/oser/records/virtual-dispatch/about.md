This step uses your mapping and your record reader. Copy them into this file. `problem` and `failure` are the types of [the record parser](08d.md). The tests use the following:

```cpp
class byte_source {
public:
    virtual ~byte_source();
    virtual std::span<const std::byte> bytes() const = 0;
};

class memory_source : public byte_source {  /* borrows the bytes */
public:
    explicit memory_source(std::span<const std::byte> bytes);
};

class file_source : public byte_source {    /* owns a mapping */
public:
    explicit file_source(const char *path);
};

/* Calls visit with each complete payload, in order. Returns the failure at
   which it stopped, or nothing after a clean end. */
std::optional<failure> for_each_record(
    const byte_source &from,
    const std::function<void(std::span<const std::byte>)> &visit);
```

- `file_source` throws when the file cannot be mapped, as your mapping does.
- The tests also bring a source of their own.

They also run your program with the kind of the source and a path. For `memory` it reads the whole file into memory first. It prints the number of complete records and the bytes in their payloads together. When a record is broken, it says at which offset on standard error and ends with status 1:

```console
$ printf '\0\2Hi\0\0' > six
$ ./count file six
2 records, 2 bytes
$ ./count memory six
2 records, 2 bytes
```
