#include <algorithm>
#include <cctype>
#include <iostream>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

struct Request {
    std::string method, target, version;
    std::vector<std::pair<std::string, std::string>> headers;
};

enum class Parse { More, Done, Bad };

class Parser {
public:
    void feed(std::string_view bytes)
    {
        waiting += bytes;
    }

    Parse next(Request &r)
    {
        if (broken)
            return Parse::Bad;
        // The end may have begun in bytes that were looked at before: "\r\n\r" and now "\n".
        std::size_t end = waiting.find("\r\n\r\n", searched < 3 ? 0 : searched - 3);
        if (end == std::string::npos) {
            searched = waiting.size();
            broken = waiting.size() >= most;
            return broken ? Parse::Bad : Parse::More;
        }
        Request request;
        // The first \r\n of the end closes the last line.
        if (end + 4 > most || !read(std::string_view(waiting).substr(0, end + 2), request)) {
            broken = true;
            return Parse::Bad;
        }
        waiting.erase(0, end + 4); // what follows belongs to the next request
        searched = 0;
        r = std::move(request);
        return Parse::Done;
    }

private:
    static constexpr std::size_t most = 8192;
    std::string waiting;
    std::size_t searched = 0; // no end begins in this many bytes, except perhaps in the last three
    bool broken = false;

    // Cuts off a line and its \r\n.
    static std::string_view line(std::string_view &text)
    {
        std::size_t end = text.find("\r\n");
        std::string_view first = text.substr(0, end);
        text.remove_prefix(end + 2);
        return first;
    }

    static bool visible(unsigned char c)
    {
        return c > ' ' && c != 127;
    }

    static bool name_letter(unsigned char c)
    {
        return std::isalnum(c) || std::string_view("!#$%&'*+-.^_`|~").find(static_cast<char>(c)) != std::string_view::npos;
    }

    static std::string_view trimmed(std::string_view s)
    {
        std::size_t from = s.find_first_not_of(" \t");
        if (from == std::string_view::npos)
            return {};
        return s.substr(from, s.find_last_not_of(" \t") - from + 1);
    }

    static bool same_name(std::string_view a, std::string_view b)
    {
        return std::ranges::equal(a, b, [](unsigned char x, unsigned char y) { return std::tolower(x) == std::tolower(y); });
    }

    static bool read(std::string_view text, Request &r)
    {
        std::string_view first = line(text);
        std::size_t space = first.find(' '), last = first.rfind(' ');
        if (space == std::string_view::npos || space == last)
            return false;
        r.method = first.substr(0, space);
        r.target = first.substr(space + 1, last - space - 1);
        r.version = first.substr(last + 1);
        if ((r.method != "GET" && r.method != "HEAD") || r.version != "HTTP/1.1")
            return false;
        if (!r.target.starts_with('/') || !std::ranges::all_of(r.target, visible))
            return false;

        int hosts = 0;
        while (!text.empty()) {
            std::string_view header = line(text);
            std::size_t colon = header.find(':');
            if (colon == std::string_view::npos || colon == 0)
                return false;
            std::string_view name = trimmed(header.substr(0, colon)), value = trimmed(header.substr(colon + 1));
            if (!std::ranges::all_of(name, name_letter))
                return false;
            if (!std::ranges::all_of(value, [](unsigned char c) { return visible(c) || c == ' ' || c == '\t'; }))
                return false;
            if (same_name(name, "Content-Length") || same_name(name, "Transfer-Encoding"))
                return false;
            if (same_name(name, "Host") && (value.empty() || ++hosts > 1))
                return false;
            r.headers.emplace_back(name, value);
        }
        return hosts == 1;
    }
};

int main()
{
    Parser parser;
    Request r;
    char piece[7];
    while (std::cin.read(piece, sizeof piece), std::cin.gcount() > 0) {
        parser.feed(std::string_view(piece, static_cast<std::size_t>(std::cin.gcount())));
        Parse result;
        while ((result = parser.next(r)) == Parse::Done) {
            std::cout << r.method << ' ' << r.target << ' ' << r.version << '\n';
            for (const auto &[name, value] : r.headers)
                std::cout << name << ": " << value << '\n';
            std::cout << '\n';
        }
        if (result == Parse::Bad) {
            std::cerr << "bad request\n";
            return 1;
        }
    }
}
