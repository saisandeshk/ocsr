"""A room in which people talk to each other, one line at a time."""

import socket
import sys
import threading

room = set()  # the connections of everybody who is in the room


def tell(text, besides):
    """Sends a line to everybody in the room, except one."""


def talk(person):
    """Looks after one person, from the first line that they send to the last."""
    with person, person.makefile("r", encoding="utf-8", errors="replace", newline="\n") as lines:
        name = lines.readline().strip()
        print(f"* {name} is here", flush=True)  # until now only the window of the server shows it
        for line in lines:
            print(f"{name}: {line.rstrip()}", flush=True)
        print(f"* {name} has left", flush=True)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9000
    with socket.create_server(("127.0.0.1", port)) as server:
        print(f"Come in with nc localhost {port}, and end the program with Ctrl+C.", flush=True)
        while True:
            person, _ = server.accept()
            talk(person)
