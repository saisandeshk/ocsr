#include <algorithm>
#include <cstdio>
#include <fcntl.h>
#include <iostream>
#include <string>
#include <string_view>
#include <sys/stat.h>
#include <unistd.h>

struct Page {
    std::string_view route, file, type;
};

constexpr Page pages[] = {
    {"/", "site/index.html", "text/html"},
    {"/style.css", "site/style.css", "text/css"},
    {"/logo.png", "site/logo.png", "image/png"},
};

// Writes all of it. One call may take only a part.
static bool send(std::string_view bytes)
{
    while (!bytes.empty()) {
        ssize_t n = write(STDOUT_FILENO, bytes.data(), bytes.size());
        if (n < 0)
            return false;
        bytes.remove_prefix(static_cast<std::size_t>(n));
    }
    return true;
}

static std::string head(std::string_view status, std::string_view type, long length)
{
    return "HTTP/1.1 " + std::string(status) + "\r\nContent-Type: " + std::string(type) + "\r\nContent-Length: " + std::to_string(length) + "\r\n\r\n";
}

static bool send_file(int file, const Page &page, bool with_body)
{
    // The size is that of the file that is open, whatever its name leads to by now.
    struct stat s;
    if (fstat(file, &s) < 0 || !send(head("200 OK", page.type, s.st_size)))
        return false;
    if (!with_body)
        return true;
    char bytes[65536];
    for (off_t left = s.st_size; left > 0;) {
        ssize_t n = read(file, bytes, static_cast<std::size_t>(std::min<off_t>(left, sizeof bytes)));
        if (n <= 0 || !send({bytes, static_cast<std::size_t>(n)}))
            return false;
        left -= n;
    }
    return true;
}

int main(int argc, char **argv)
{
    if (argc != 3) {
        std::cerr << "usage: responses METHOD ROUTE\n";
        return 2;
    }
    bool with_body = std::string_view(argv[1]) != "HEAD";
    std::string_view route = argv[2];
    std::string name = "site" + std::string(route == "/" ? "/index.html" : route);
    Page page{route, name, route.ends_with(".css") ? "text/css" : route.ends_with(".png") ? "image/png" : "text/html"};
    int file = open(name.c_str(), O_RDONLY | O_CLOEXEC);
    if (file >= 0) {
        bool ok = send_file(file, page, with_body);
        close(file);
        return ok ? 0 : 1;
    }
    std::string_view body = "There is no such page.\n";
    std::string response = head("404 Not Found", "text/plain", static_cast<long>(body.size()));
    if (with_body)
        response += body;
    return send(response) ? 0 : 1;
}
