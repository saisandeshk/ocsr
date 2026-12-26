The tests start `./web FOLDER PORT`, wait until the port is open, and ask as a browser does.

| Asked for | Status | What comes |
| --- | --- | --- |
| `/words.txt` | 200 | The bytes of that file in the folder, with the kind that `kind_of` says |
| `/` and `/more/` | 200 | The `index.html` that lies there |
| `/words.txt?a=1` | 200 | The same as without the `?` and what follows it |
| what is not there, or is a folder | 404 | a short text of yours |
| anything with `..` in it | 404 | the same |
| another method than `GET` | 405 | a short text |
| something that is no question at all | 400 | a short text |

- Every answer has a `Content-Length` with the number of bytes that come after the empty line. Its lines end with `\r\n`.
- After its answer the server closes the connection.
- A question can come in pieces. It is complete with its empty line, and not before. The tests never send more than 4000 bytes.
- While one visitor says nothing, others are served.
- A child process that has ended does not stay behind.
- What your program prints is up to you.

In one test a connection takes and gives only two or three bytes in each call, as a slow network may. How many bytes went through is what `read` and `write` return.
