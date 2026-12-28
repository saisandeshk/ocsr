class Stream:
    """Turns pieces of bytes into events, wherever the pieces were cut."""

    def __init__(self):
        """Nothing has come yet."""
        self.done = False
        self.waiting = b""

    def feed(self, piece: bytes) -> list[str]:
        """The data of all events that are complete with this piece."""
        *events, self.waiting = (self.waiting + piece).split(b"\n\n")
        texts = []
        for event in events:
            lines = [
                x[5:].removeprefix(" ")
                for x in event.decode().split("\n")
                if x.startswith("data:")
            ]
            text = "\n".join(lines)
            if text == "[DONE]":
                self.done = True
            if lines and not self.done:
                texts.append(text)
        return texts
