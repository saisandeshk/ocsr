# Put the book on a website

**Platform** — Python 3

## Description

Until now only you could ask your programs something. Write `serve.py`, a website that knows the words of the book. A person opens it, types a word and reads how often it occurs. Another program asks the same with an address, and gets an answer that it can take apart.

The part that speaks to the browser is there already. Yours is `answer`: an address goes in, and out come a status, the kind of text, and the text.

Start it, and look at `http://localhost:8000/` beside your code. The desk offers to open it as soon as the program listens. When the offer is gone, press Ctrl+K, type `localhost:8000`, and press Enter.

## Example

While it runs, ask it from a terminal:

```console
$ curl -i http://localhost:8000/words/alice
HTTP/1.0 200 OK
Content-Type: application/json; charset=utf-8
Content-Length: 31

{"word": "alice", "count": 386}
```

You will see two lines more, `Server` and `Date`. Python writes them by itself.

**Try first** — Start what is there, open the page, and type `<b>alice</b>` into the box. Look at the address that the browser asks for now: your program writes a line for it under Output. What would happen if your program put those letters into the page just as they came?

**Go on** — Put `HTTPServer` in the place of `ThreadingHTTPServer`, where it is imported and in the last line. In a terminal, open a connection and say nothing: `nc localhost 8000`. Now ask for the page in the browser. Who is waiting for whom? Do the same with the server that was there before.

## Concepts to learn

1. **HTTP is a question and an answer in plain text** <!-- use http-request-and-response -->

   The browser sends a line such as `GET /?word=alice HTTP/1.1`, a few more lines about itself, and an empty line. The server sends a status, a few lines about what it sends, an empty line, and then the text. That is all there is to it.\
   **Also** — [MDN · An overview of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview)

   <details><summary>Review questions</summary>
   <details><summary>How does the browser know where the text of an answer ends?</summary><code>Content-Length</code> says how many bytes come.</details>
   <details><summary>What stands between the lines about an answer and its text?</summary>An empty line.</details>
   </details>

2. **An address has parts** <!-- use url-path-query-and-percent-encoding -->

   In `/?word=Alice`, the path is `/` and what stands behind the question mark is the query, `word=Alice`. `parse_qs` makes a dictionary of a query. Each name has a list, because it can come more than once: `{"word": ["Alice"]}`. An address has no room for blanks and most other signs, so they are written as `%` and their number: `%27` is an apostrophe. `parse_qs` turns them back by itself. For a path you call `unquote`, and `don%27t` becomes `don't` again.\
   **Also** — [Python · urllib.parse](https://docs.python.org/3/library/urllib.parse.html)

   <details><summary>Review questions</summary>
   <details><summary>What does <code>parse_qs("word=")</code> give?</summary>An empty dictionary: names without a value are left out. So ask it with <code>get</code>.</details>
   <details><summary>Somebody types <code>a&amp;b</code> into the box. Why does the browser not send it as it is?</summary><code>&amp;</code> stands between two parts of a query. So it is sent as <code>%26</code>.</details>
   </details>

3. **The status is meant for programs** <!-- use http-status-codes -->

   200 says that all went well, 404 that there is nothing at this address, and 500 that the server failed. A person sees the page. A program looks at the status first, and has to be able to rely on it.

   <details><summary>Review questions</summary>
   <details><summary>Your page says "not found" and its status is 200. Who is misled?</summary>Every program that asks: search engines, caches, and other people's code.</details>
   <details><summary>Which status has an answer when the server itself made a mistake?</summary>One that begins with 5, such as 500.</details>
   </details>

4. **What a stranger types is text, not a part of your page** <!-- use html-escaping-and-xss -->

   Somebody can type a tag into your box, or send others a link that has one in it. If you put it into the page as it came, their script runs in the browser of whoever opens it, with everything that person may do on your site. `html.escape` turns `<` into `&lt;`, and the browser shows it as a sign.\
   **Also** — [MDN · Cross-site scripting](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/XSS)

   <details><summary>Review questions</summary>
   <details><summary>What does <code>html.escape("&lt;b&gt;")</code> give?</summary><code>&amp;lt;b&amp;gt;</code>. The browser shows it as &lt;b&gt;, and makes nothing bold.</details>
   <details><summary>Why use <code>json.dumps</code> and not put the JSON together by hand?</summary>A quotation mark in the word would end the text early. <code>dumps</code> writes it as <code>\"</code>.</details>
   <p><strong>Common misconception</strong> “Only bad people type strange signs.” Names have apostrophes, and people paste whatever they have copied.</p>
   </details>

5. **One server, many visitors** <!-- use one-thread-per-connection -->

   A server that serves one visitor after the other stands still while the first one says nothing. `ThreadingHTTPServer` gives each connection a thread of its own. That works for hundreds. For tens of thousands it takes other ways, and those are where the study of systems begins.

   <details><summary>Review questions</summary>
   <details><summary>What happens to everybody else when a server with one thread waits for a slow visitor?</summary>They wait too, until that visitor is done or gone.</details>
   </details>
