"""A room in which people talk to each other, one line at a time."""

import contextlib
import queue
import socket
import sys
import threading

MOST = 1000  # so many lines may wait for one person

room = {}  # the connection of everybody who is in the room, and the lines that wait for it
key = threading.RLock()  # whoever looks into the room or changes it holds this, and may call who does so too


def tell(text, besides):
    """Puts a line into the queue of everybody in the room, except one. It never waits for any of them."""
    with key:
        for person, waiting in room.items():
            if person is not besides:
                try:
                    waiting.put_nowait(text)
                except queue.Full:
                    show_out(person)


def show_out(person):
    """Ends a connection. The two threads that look after it notice, and stop."""
    with contextlib.suppress(OSError):  # it may be broken already
        person.shutdown(socket.SHUT_RDWR)


def send(person, waiting):
    """Sends one person what waits for them. When they do not read, nobody but this thread stands still."""
    with contextlib.suppress(OSError):
        while (text := waiting.get()) is not None:
            person.sendall(f"{text}\n".encode())


def talk(person):
    """Looks after one person, from the first line that they send to the last."""
    waiting = queue.Queue(MOST)
    with person, person.makefile("r", encoding="utf-8", errors="replace", newline="\n") as lines:
        with contextlib.suppress(OSError):
            name = lines.readline().strip()
        if not name:
            return
        threading.Thread(target=send, args=(person, waiting), daemon=True).start()
        with key:  # nobody comes in between, who would hear of somebody who was there before them
            room[person] = waiting
            tell(f"* {name} is here", person)
        with contextlib.suppress(OSError):  # they may break off, and that is a way to leave too
            for line in lines:
                tell(f"{name}: {line.rstrip()}", person)
        with key:
            del room[person]
            tell(f"* {name} has left", person)
        show_out(person)
        with contextlib.suppress(queue.Full):  # if it is full, sending fails anyway
            waiting.put_nowait(None)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9000
    with socket.create_server(("127.0.0.1", port)) as server:
        print(f"Come in with nc localhost {port}, and end the program with Ctrl+C.", flush=True)
        while True:
            person, _ = server.accept()
            threading.Thread(target=talk, args=(person,), daemon=True).start()
