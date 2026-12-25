/* Prints how many records there are and how long each of them is. */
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
        std::cerr << "usage: records file|memory path\n";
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
        std::vector<std::size_t> lengths;
        outcome o = reader.next();
        for (; const auto *r = std::get_if<record>(&o); o = reader.next())
            lengths.push_back(r->payload.size());
        std::cout << lengths.size() << " records:";
        for (std::size_t n : lengths)
            std::cout << ' ' << n;
        std::cout << std::endl;
        if (const auto *f = std::get_if<failure>(&o)) {
            std::cerr << "records: " << argv[2] << ": the record at offset " << f->offset << " is broken\n";
            return 1;
        }
    } catch (const std::exception &e) {
        std::cerr << "records: " << e.what() << '\n';
        return 1;
    }
}
