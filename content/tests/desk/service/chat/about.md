The tests start your program as `chat.py PORT` and come in as several people at once. It waits on `127.0.0.1` at this port. Threads, `asyncio` or `selectors` are all fine, because the tests see nothing but the lines.

- The first line that somebody sends is their name. From then on they are in the room, and all others in it get `* ana is here`.
- Every further line goes to all others in the room as `ana: hello`. Nobody gets their own lines back.
- When a connection ends, in whatever way, all others get `* ana has left`.
- Who has not said a name yet is not in the room: they hear nothing, and nobody hears of them.
- A line ends with a line break, however the network has cut it into pieces.
- The lines of one person arrive in the order in which they were sent.
- Whoever says nothing holds nobody up, and whoever does not read holds nobody up either.
- For somebody who does not read, the program keeps 1,000 lines at the most. When there would be more, it ends their connection. What the system has taken already does not count.
