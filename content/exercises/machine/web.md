# Send a page to a browser

**Platform** — Linux · C17

## Description

Write `web.c`, a web server without any library for it. It gets a folder and a port, and gives every browser that asks the file that it asks for.

What you begin with opens the port, accepts one visitor after the other, prints what each of them says, and sends everybody the same page. Start it, and look at `http://localhost:8000/` beside your code. Then make it a server, one piece at a time:

1. Read the question up to its empty line. It may come in pieces.
2. Take the first line apart: the method, the name and the version.
3. Find the file in the folder, or say with a status why there is none to send.
4. Send the head of the answer, with the kind and the number of bytes, and then the file.
5. Give each visitor a child process, so that nobody waits for a slow one.

`index.html` lies beside your program, and the server uses this folder when you name no other.

## Example

While it runs, ask it from a terminal:

```console
$ curl -i http://localhost:8000/index.html
HTTP/1.0 200 OK
Content-Type: text/html; charset=utf-8
Content-Length: 910
Connection: close

<!doctype html>
…
```

**Try first** — Start what is there, and open its page in the browser. Read in the terminal what the browser has sent. Which of these lines does a server need in order to find a file, and how does it know that no more will come?

**Go on** — Watch it at work: `Alt+Shift+Enter` shows every system call, with a lane for each child. Then let a browser ask for a name with a blank in it. It comes as `%20`. And when one visitor asks for ten pictures, your server makes ten connections and ten children. What would have to change so that one is enough?

## Concepts to learn

1. **A connection has no messages in it, only bytes** <!-- use tcp-stream-has-no-messages -->

   What the browser sends in one go may arrive in three pieces, or the other way round. So one `read` is not one question. Read on, keep what you have, and look for the empty line each time. `write` is the same from the other side: it says how many bytes it has taken, and the rest is up to you.\
   **Also** — [read(2)](https://man7.org/linux/man-pages/man2/read.2.html)

   <details><summary>Review questions</summary>
   <details><summary>Your server works with every browser on this machine although it calls <code>read</code> once. Why is it wrong all the same?</summary>Here the question mostly comes in one piece. Over a slow network it does not, and then the server answers half a question.</details>
   <details><summary>What does it mean when <code>read</code> returns 0?</summary>The other side will send nothing more.</details>
   </details>

2. **The head says where the body ends** <!-- use content-length-and-message-framing -->

   The browser reads lines up to the empty one, finds `Content-Length` among them, and then takes exactly as many bytes as it says. A picture may have any bytes in it, zeros and line breaks as well, so nothing inside could mark its end. `fstat` tells the size of an open file before you have read any of it.\
   **Also** — [MDN · HTTP messages](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Messages)

   <details><summary>Review questions</summary>
   <details><summary>Why is <code>strlen</code> wrong for the bytes of a file?</summary>It stops at the first zero, and a picture has many of them. The size comes from <code>fstat</code> or from what <code>read</code> returned.</details>
   <details><summary>What does the browser do when <code>Content-Length</code> is too large?</summary>It waits for the rest, until the connection ends, and then reports a page that broke off.</details>
   </details>

3. **A child for every visitor** <!-- use one-process-per-connection -->

   After `fork` both have the connection open, the parent and the child. The child answers and ends. The parent closes its copy at once: as long as one copy is open, the connection is not at its end, and the browser goes on waiting.\
   **Also** — [accept(2)](https://man7.org/linux/man-pages/man2/accept.2.html)

   <details><summary>Review questions</summary>
   <details><summary>What goes wrong first when the parent forgets to close its copy?</summary>Visitors who wait for the end of the connection wait for ever. Later the parent has no descriptors left.</details>
   <details><summary>A child crashes while it answers. What do the other visitors notice?</summary>Nothing. It had its own memory and its own copies.</details>
   </details>

4. **Who has ended has to be let go** <!-- use zombies-and-sigchld -->

   A child that has ended stays in the kernel's list until its parent asks how it ended. A shell wants to know that, a server does not. `signal(SIGCHLD, SIG_IGN)` says so once, before the first visitor, and the kernel forgets each child as soon as it is done.\
   **Also** — [wait(2), under NOTES](https://man7.org/linux/man-pages/man2/wait.2.html)

   <details><summary>Review questions</summary>
   <details><summary>Why not call <code>waitpid</code> right after <code>fork</code>, as a shell does?</summary>Then the server waits for that child, and all other visitors wait with it.</details>
   <details><summary>What is a zombie?</summary>A process that has ended and that nobody has asked about yet. It runs no more, but it keeps its place in the list.</details>
   </details>

5. **What a stranger asks for is not yet a path** <!-- use path-traversal -->

   Somebody may ask for `/../../etc/passwd`. If you put that behind the name of your folder and open it, you send them a file that you never meant to show. Look at a name before you use it.\
   **Also** — [OWASP · Path traversal](https://community.owasp.org/attacks/Path_Traversal)

   <details><summary>Review questions</summary>
   <details><summary>A browser turns <code>/a/../b</code> into <code>/b</code> before it asks. Why must the server look all the same?</summary>Not everybody who asks is a browser. Anyone can write any line into a connection.</details>
   <p><strong>Common misconception</strong> “My server listens on this machine only, so it does not matter.” Every program and every page on this machine can ask it as well.</p>
   </details>
