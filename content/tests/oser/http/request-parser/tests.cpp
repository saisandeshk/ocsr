#define main your_main
#include YOURS
#undef main
#include "check.h"

/* What a parser says next: "more", "bad", or the request on one line: "GET / HTTP/1.1 [Host=demo.test]". */
static std::string next(Parser &p)
{
    Request r; Parse said = p.next(r); if (said != Parse::Done) return said == Parse::More ? "more" : "bad";
    std::string s = r.method + " " + r.target + " " + r.version; for (const auto &[name, value] : r.headers) s += " [" + name + "=" + value + "]"; return s;
}
static std::string only(std::string_view bytes) { Parser p; p.feed(bytes); return next(p); }
/* A request with this first line and a Host, and one with these headers. */
static std::string with_line(std::string first) { return only(first + "\r\nHost: demo.test\r\n\r\n"); }
static std::string with_headers(std::string headers) { return only("GET / HTTP/1.1\r\n" + headers + "\r\n"); }
/* A good request of so many bytes. */
static std::string of_size(std::size_t bytes) { std::string s = "GET / HTTP/1.1\r\nHost: demo.test\r\nPad: "; return s + std::string(bytes - s.size() - 4, 'x') + "\r\n\r\n"; }

TEST(one_request_is_read)
{
    CHECK_EQ(only("GET / HTTP/1.1\r\nHost: demo.test\r\n\r\n"), "GET / HTTP/1.1 [Host=demo.test]");
}
TEST(wherever_a_request_is_cut_in_two_it_is_the_same)
{
    std::string all = "GET /a?b=c HTTP/1.1\r\nHost: demo.test\r\nAccept: */*\r\n\r\n";
    for (std::size_t cut = 0; cut < all.size(); cut++) {
        Parser p; p.feed(std::string_view(all).substr(0, cut));
        CHECK_EQ(next(p), "more");
        p.feed(std::string_view(all).substr(cut));
        CHECK_EQ(next(p), "GET /a?b=c HTTP/1.1 [Host=demo.test] [Accept=*/*]");
        CHECK_EQ(next(p), "more");
    }
}
TEST(a_request_can_come_byte_by_byte)
{
    std::string all = "HEAD /x HTTP/1.1\r\nHost: demo.test\r\n\r\n"; Parser p;
    for (std::size_t i = 0; i < all.size(); i++) { CHECK_EQ(next(p), "more"); p.feed(std::string_view(all).substr(i, 1)); }
    CHECK_EQ(next(p), "HEAD /x HTTP/1.1 [Host=demo.test]");
}
TEST(two_requests_in_one_piece_come_out_one_by_one)
{
    Parser p; p.feed("GET /1 HTTP/1.1\r\nHost: a\r\n\r\nGET /2 HTTP/1.1\r\nHost: b\r\n\r\n");
    CHECK_EQ(next(p), "GET /1 HTTP/1.1 [Host=a]");
    CHECK_EQ(next(p), "GET /2 HTTP/1.1 [Host=b]");
    CHECK_EQ(next(p), "more");
}
TEST(bytes_behind_a_request_belong_to_the_next_one)
{
    Parser p; p.feed("GET /1 HTTP/1.1\r\nHost: a\r\n\r\nGET /2 HT");
    CHECK_EQ(next(p), "GET /1 HTTP/1.1 [Host=a]");
    CHECK_EQ(next(p), "more");
    p.feed("TP/1.1\r\nHost: b\r\n\r\nG");
    CHECK_EQ(next(p), "GET /2 HTTP/1.1 [Host=b]");
    p.feed("ET /3 HTTP/1.1\r\nHost: c\r\n\r\n");
    CHECK_EQ(next(p), "GET /3 HTTP/1.1 [Host=c]");
}
TEST(headers_keep_their_order_and_their_colons)
{
    CHECK_EQ(with_headers("B: 2\r\nHost: demo.test:8080\r\nA: 1\r\nB: 3\r\nEmpty:\r\n"), "GET / HTTP/1.1 [B=2] [Host=demo.test:8080] [A=1] [B=3] [Empty=]");
}
TEST(spaces_around_a_value_are_not_part_of_it)
{
    CHECK_EQ(with_headers("Host:demo.test\r\nAccept: \t text/html, */*  \t\r\n"), "GET / HTTP/1.1 [Host=demo.test] [Accept=text/html, */*]");
}
TEST(only_get_and_head_are_methods_here)
{
    CHECK_EQ(with_line("HEAD / HTTP/1.1"), "HEAD / HTTP/1.1 [Host=demo.test]");
    for (std::string method : { "POST", "get", "GETS", "GE", "DELETE" }) CHECK_EQ(with_line(method + " / HTTP/1.1"), "bad");
}
TEST(a_first_line_that_is_not_right_is_bad)
{
    for (std::string line : { "", "GET", "GET /", "GET / HTTP/1.0", "GET / HTTP/2", "GET / http/1.1", "GET / HTTP/1.1 ", " GET / HTTP/1.1", "GET  / HTTP/1.1", "GET /  HTTP/1.1", "GET /a b HTTP/1.1", "GET index.html HTTP/1.1" }) CHECK_EQ(with_line(line), "bad");
}
TEST(there_is_one_host_and_it_says_something)
{
    CHECK_EQ(with_headers("Accept: */*\r\n"), "bad");
    CHECK_EQ(only("GET / HTTP/1.1\r\n\r\n"), "bad");
    CHECK_EQ(with_headers("Host: a\r\nHost: b\r\n"), "bad");
    CHECK_EQ(with_headers("Host:  \r\n"), "bad");
}
TEST(names_are_the_same_in_capitals)
{
    CHECK_EQ(with_headers("hOsT: demo.test\r\n"), "GET / HTTP/1.1 [hOsT=demo.test]");
    CHECK_EQ(with_headers("Host: a\r\nHOST: a\r\n"), "bad");
    CHECK_EQ(with_headers("Host: a\r\ntransfer-encoding: chunked\r\n"), "bad");
}
TEST(a_request_with_a_body_is_refused)
{
    Parser p; p.feed("GET / HTTP/1.1\r\nHost: a\r\nContent-Length: 5\r\n\r\nhello");
    CHECK_EQ(next(p), "bad");
    CHECK_EQ(with_headers("Host: a\r\nTransfer-Encoding: chunked\r\n"), "bad");
}
TEST(a_header_that_is_not_right_is_bad)
{
    for (std::string line : { "no colon", ": no name", "Two words: x", "Space : x", " Folded: x", "\tFolded: x" }) CHECK_EQ(with_headers("Host: a\r\n" + line + "\r\n"), "bad");
    CHECK_EQ(with_headers("Host: a\r\nAccept: text/html,\r\n  text/plain\r\n"), "bad"); /* a line that goes on in the next one */
}
TEST(after_a_bad_request_nothing_can_be_trusted)
{
    Parser p; p.feed("POST / HTTP/1.1\r\nHost: a\r\n\r\nGET / HTTP/1.1\r\nHost: a\r\n\r\n");
    CHECK_EQ(next(p), "bad");
    CHECK_EQ(next(p), "bad");
    p.feed("GET / HTTP/1.1\r\nHost: a\r\n\r\n");
    CHECK_EQ(next(p), "bad");
}
TEST(a_request_has_at_most_8192_bytes)
{
    CHECK(only(of_size(8192)).starts_with("GET / HTTP/1.1 [Host=demo.test] [Pad=xxx"));
    CHECK_EQ(only(of_size(8193)), "bad");
    Parser p; p.feed(of_size(8192) + of_size(8192)); /* the limit is for each one */
    CHECK(next(p) != "bad"); CHECK(next(p) != "bad");
}
TEST(a_request_that_never_ends_is_bad_and_not_kept_waiting_for)
{
    Parser p; p.feed("GET / HTTP/1.1\r\nHost: a\r\nPad: ");
    CHECK_EQ(next(p), "more");
    for (int i = 0; i < 100; i++) p.feed(std::string(100, 'x'));
    CHECK_EQ(next(p), "bad");
}
