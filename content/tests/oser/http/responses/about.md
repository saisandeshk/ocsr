The tests start your program with a method and a route, as in `./responses GET /`. It writes the whole response to its standard output. The files are in a folder `site`, inside the folder in which it is started. This is the fixed table:

| Route | File | `Content-Type` |
| --- | --- | --- |
| `/` | `site/index.html` | `text/html` |
| `/style.css` | `site/style.css` | `text/css` |
| `/logo.png` | `site/logo.png` | `image/png` |

```console
$ printf hello > site/index.html
$ ./responses GET /
HTTP/1.1 200 OK
Content-Type: text/html
Content-Length: 5

hello
```

- The first line, every header and the blank line end with `\r\n`. After the blank line come the bytes of the file and nothing else.
- `HEAD` gets the same first line and the same headers as `GET`, and no body.
- Any other route gets `404 Not Found`, and so does one whose file is not there. What you write into the body is up to you, but its `Content-Length` has to be right.
- The order of the headers, and further ones, are up to you. Other methods than `GET` and `HEAD` are not tested.

Whether `sendfile` is worth it is for you to find out.
