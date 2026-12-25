#include "librecords.h"
#include <cerrno>
#include <stdexcept>
#include <string>
#include <system_error>
#include <utility>

#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

namespace {

constexpr std::size_t header = 2, longest = 4096;

/* A descriptor and the duty to close it. */
class descriptor {
public:
    explicit descriptor(int fd) : number(fd) {}
    ~descriptor()
    {
        if (number >= 0)
            close(number);
    }
    descriptor(const descriptor &) = delete;
    descriptor &operator=(const descriptor &) = delete;

    int get() const
    {
        return number;
    }

private:
    int number;
};

} // namespace

file_source::file_source(const char *path)
{
    // Closed at the end of this function, however it ends: a mapping does not need its descriptor.
    const descriptor fd(open(path, O_RDONLY | O_CLOEXEC));
    struct stat s;
    if (fd.get() < 0 || fstat(fd.get(), &s) < 0)
        throw std::system_error(errno, std::generic_category(), path);
    if (s.st_size == 0)
        return; // a mapping of no bytes would be an error
    const auto size = static_cast<std::size_t>(s.st_size);
    void *at = mmap(nullptr, size, PROT_READ, MAP_PRIVATE, fd.get(), 0);
    if (at == MAP_FAILED)
        throw std::system_error(errno, std::generic_category(), path);
    view = { static_cast<const std::byte *>(at), size };
}

file_source::~file_source()
{
    if (!view.empty())
        munmap(const_cast<std::byte *>(view.data()), view.size());
}

source_reader::source_reader(std::unique_ptr<byte_source> source) : now(checked(std::move(source))) {}

void source_reader::replace(std::unique_ptr<byte_source> source)
{
    in_use next = checked(std::move(source)); // everything that can fail
    now = std::move(next);                    // nothing here can
}

void source_reader::open(const char *path)
{
    replace(std::make_unique<file_source>(path));
}

outcome source_reader::next()
{
    return read(now);
}

/* Tries the first record. A source that is refused goes with the parameter that owns it. */
source_reader::in_use source_reader::checked(std::unique_ptr<byte_source> source)
{
    if (!source)
        throw std::invalid_argument("there is no source");
    in_use next{ std::move(source), {}, 0 };
    next.bytes = next.source->bytes();
    if (std::holds_alternative<failure>(read(next)))
        throw std::runtime_error("the record at offset 0 is broken");
    next.at = 0;
    return next;
}

outcome source_reader::read(in_use &from)
{
    const auto rest = from.bytes.subspan(from.at);
    if (rest.empty())
        return clean_end{};
    if (rest.size() < header)
        return failure{ problem::short_header, from.at };
    const auto length = std::to_integer<std::size_t>(rest[0]) << 8 | std::to_integer<std::size_t>(rest[1]);
    if (length > longest)
        return failure{ problem::too_long, from.at };
    if (length > rest.size() - header)
        return failure{ problem::short_body, from.at + header };
    from.at += header + length;
    return record{ rest.subspan(header, length) };
}
