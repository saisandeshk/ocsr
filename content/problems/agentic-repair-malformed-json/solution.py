import json


def complete(text: str) -> object | None:
    """What is known from the beginning of a JSON text,
    with everything closed that is still open."""
    closing: list[str] = []  # what closes the open brackets, the innermost last
    known = ""  # the longest beginning that could be closed, closed
    is_key = False  # whether a text in quotes would be a key here
    i = 0
    while i < len(text):
        c = text[i]
        i += 1
        if c == '"':
            while i < len(text) and text[i] != '"':
                size = 6 if text.startswith("\\u", i) else 2 if text[i] == "\\" else 1
                if i + size > len(text):
                    break
                i += size
            if text[i : i + 1] != '"':
                if not is_key:
                    known = text[:i] + '"' + "".join(reversed(closing))
                break
            i += 1
            if is_key:
                continue
        elif c in "[{":
            closing.append("]" if c == "[" else "}")
            is_key = c == "{"
        elif c in "]}":
            closing.pop()
        elif c in ",:":
            is_key = c == "," and closing[-1] == "}"
            continue
        elif c.isspace():
            continue
        else:
            while i < len(text) and text[i] not in ",]} \t\r\n":
                i += 1
            if i == len(text):
                break
        known = text[:i] + "".join(reversed(closing))
    return json.loads(known) if known else None
