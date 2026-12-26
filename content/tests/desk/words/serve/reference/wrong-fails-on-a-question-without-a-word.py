"""A website that knows the words of a book."""

import json
import re
import sys
from collections import Counter
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

PAGE = """<!doctype html>
<meta charset="utf-8">
<title>The words of a book</title>
<style>body { font: 18px/1.6 system-ui; max-width: 34em; margin: 4em auto; padding: 0 1em }</style>
<h1>The words of a book</h1>
<form>
  <input name="word" placeholder="a word" autofocus> <button>How often?</button>
</form>
"""


def answer(address, counts):
    """What the browser gets for an address: the status, the kind of text, and the text.
    counts says how often each word occurs: {"alice": 386, …}"""
    parts = urlsplit(address)  # of /?word=Alice the path is "/", the query "word=Alice"
    if parts.path == "/":
        page = PAGE
        asked = (parse_qs(parts.query)["word"][0] if parts.query else "")
        if asked:
            page += f"<p><b>{escape(asked)}</b> occurs {counts.get(asked.lower(), 0)} times.</p>\n"
        best = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:10]
        rows = "".join(f'<li><a href="/?word={w}">{w}</a> {n}</li>\n' for w, n in best)
        return 200, "text/html", f"{page}<ol>\n{rows}</ol>\n"
    if parts.path.startswith("/words/"):
        word = unquote(parts.path.removeprefix("/words/")).lower()
        if word in counts:
            return 200, "application/json", json.dumps({"word": word, "count": counts[word]})
        return 404, "application/json", json.dumps({"word": word, "count": 0})
    return 404, "text/plain", "There is nothing at this address.\n"


class Site(BaseHTTPRequestHandler):
    """Speaks HTTP: takes a request from a browser, and sends what answer() says."""

    counts = Counter()

    def do_GET(self):
        status, kind, text = answer(self.path, self.counts)
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    here = Path(__file__).parent
    file = sys.argv[1] if len(sys.argv) > 1 else here / "book.txt"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
    text = Path(file).read_text(encoding="utf-8").lower()
    Site.counts = Counter(re.findall(r"[a-z]+(?:'[a-z]+)*", text))
    print(f"Open http://localhost:{port}/ and end it with Ctrl+C.", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Site).serve_forever()
