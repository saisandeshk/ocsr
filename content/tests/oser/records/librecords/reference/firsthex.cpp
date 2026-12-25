/* Prints the first payload in hex. The formatter is C: it gets a pointer and a length and returns a status. */
#include "hex.h"
#include "librecords.h"
#include <cerrno>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>
#include <system_error>
#include <vector>

int main(int argc, char **argv)
{
    const std::string kind = argc == 3 ? argv[1] : "";
    if (kind != "file" && kind != "memory") {
        std::cerr << "usage: firsthex file|memory path\n";
        return 2;
    }
    try {
        std::vector<char> memory; // lives longer than the reader that borrows from it
        std::unique_ptr<byte_source> from;
        if (kind == "file") {
            from = std::make_unique<file_source>(argv[2]);
        } else {
            std::ifstream file(argv[2], std::ios::binary);
            if (!file)
                throw std::system_error(errno, std::generic_category(), argv[2]);
            memory.assign(std::istreambuf_iterator<char>(file), {});
            from = std::make_unique<memory_source>(std::as_bytes(std::span(memory)));
        }
        source_reader reader(std::move(from));
        const outcome first = reader.next();
        if (const auto *r = std::get_if<record>(&first)) {
            std::vector<char> text(3 * r->payload.size() + 1);
            const auto *bytes = reinterpret_cast<const unsigned char *>(r->payload.data());
            if (format_hex(bytes, r->payload.size(), text.data(), text.size()) != 0)
                throw std::length_error("no room for the text");
            std::cout << text.data() << '\n';
        }
    } catch (const std::exception &e) {
        std::cerr << "firsthex: " << argv[2] << ": " << e.what() << '\n';
        return 1;
    }
}
