The tests use these types. What a `Parser` has inside is up to you.

```cpp
struct Request {
    std::string method, target, version;
    /* Name and value, in the order in which they came. */
    std::vector<std::pair<std::string, std::string>> headers;
};

enum class Parse { More, Done, Bad };

class Parser {
public:
    /* Takes the next bytes of a connection, however few they are. */
    void feed(std::string_view bytes);

    /* Done: the next request was complete and is in r now.
       More: its end has not come yet.
       Bad: it cannot be used, and neither can anything after it. */
    Parse next(Request &r);
};
```

A request is good when all of this holds. Otherwise it is bad:

- It begins with `GET` or `HEAD`, a target that starts with `/`, and `HTTP/1.1`, with one space between them.
- Every header is a name, a colon and a value. There is no space in the name or before the colon. Spaces and tabs around the value do not belong to it.
- There is one `Host`, and it is not empty. Upper and lower case make no difference in names.
- There is no `Content-Length` and no `Transfer-Encoding`, because a request here has no body.
- It has at most 8192 bytes, the blank line at its end included. When more have come and the end is still not there, it is bad already.

All lines end with `\r\n`. What you make of a `\n` alone is not tested.

They also run your program. For each request it prints the first line and the headers as `name: value`, and then an empty line. At a bad request it ends with the exit code 1:

```console
$ printf 'GET / HTTP/1.1\r\nHost:  demo.test\r\n\r\n' | ./request-parser
GET / HTTP/1.1
Host: demo.test

```
