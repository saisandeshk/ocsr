// A small website with what makes opening sites in a frame hard: policies against it, sign-ins, pages that change their own
// address or want the whole window, links that open windows, code worth copying, a long text.
import { website } from "./helper.ts";

const long = Array.from(
  { length: 120 },
  (_, i) =>
    `<p id="p${i}">Paragraph ${i}. A linked list keeps each value in a node of its own, with the address of the next one.</p>`,
).join("");
const page = (title: string, body: string) =>
  `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${title}</title><link rel="icon" href="/icon.svg" type="image/svg+xml"><style>body{font:16px/1.6 sans-serif;margin:0;padding:24px;background:#fff;color:#111}pre{background:#eee;padding:12px}</style></head><body>${body}</body></html>`;
const code = `<pre class="language-python"><code>def push(xs, x):\n    xs.append(x)\n    return xs\n</code></pre>`;

export const town = () =>
  website((q, r) => {
    const { pathname } = new URL(q.url!, "http://x");
    const cookies = q.headers.cookie || "";
    const html = (body: string, headers: Record<string, string | string[]> = {}) => {
      r.writeHead(200, { "Content-Type": "text/html", ...headers });
      r.end(body);
    };
    switch (pathname) {
      case "/":
        return html(
          page(
            "The first page",
            `<h1>First</h1><a id="two" href="/two">Two</a> <a id="blank" target="_blank" href="/three">Three</a> <a id="tube" href="https://youtu.be/aaaaaaaaaaa?t=12">Film</a> <a id="top" target="_top" href="/two">Top</a> <a id="pdf" href="/paper.pdf">Paper</a> <button id="push" onclick="history.pushState(1,'','/app/view');document.title='A view'">Push</button> <input id="name">${code}${long}`,
          ),
        );
      // A book on the web: every chapter has the title of the book.
      case "/book/1":
        return html(page("The guide", '<h1>1 Begin</h1><a id="next" href="/book/2">Next</a>'));
      case "/book/2":
        return html(page("The guide", "<h1>2  Pointers\n and arrays</h1><p>They are not the same.</p>"));
      case "/setup": // what one types, with what the shell answers; and a line that nobody has named
        return html(
          page(
            "Set up",
            `<h1>Set up</h1><pre class="console"><s>$ </s>mkdir made-here\nmkdir: created directory 'made-here'\n<s>$ </s>touch made-here/one</pre><style>s{user-select:none}</style><p>Then:</p><pre id="then">cd made-here && touch two</pre><pre id="script">#!/bin/sh\necho a script</pre>`,
          ),
        );
      case "/two":
        return html(page("The second page", `<h1>Second</h1><a id="one" href="/">One</a>${long}`));
      case "/bare": // as a first web server answers
        return html("<title>Bare</title><h1>Bare</h1><p>Nothing here says what color it is.</p>");
      case "/night": // dark by its own choice, without telling the browser
        return html(
          `<title>Night</title><style>html { background: #151515; color: #ddd }</style><h1>Night</h1><p style="height: 3000px">Words.</p>`,
        );
      case "/pending": // its styles take longer than the veil over a page waits; and only its body has a color
        return html(`<title>Pending</title><link rel="stylesheet" href="/pending.css"><h1>Pending</h1><p>Words.</p>`);
      case "/pending.css":
        return void setTimeout(() => {
          r.writeHead(200, { "Content-Type": "text/css" });
          r.end("body { background: #fdf6e3; max-width: 20em }");
        }, 1900);
      case "/slow": // time enough to turn to another tab
        return void setTimeout(() => html(page("Slow", `<h1>Slow</h1>${long}`)), 700);
      case "/three":
        return html(page("Page three", `<h1>Three</h1>${long}`));
      case "/own": // code inside an element of its own, as on MDN, after a folded menu
        return html(
          page(
            "Its own elements",
            `<nav style="height:0;overflow:hidden"><a href="/two">Reduce it</a></nav><h1>Own</h1><p>To reduce is to fold.</p><my-code class="brush: js"></my-code>${long}<script>document.querySelector("my-code").attachShadow({mode:"open"}).innerHTML="<pre style='height:300px'><code>const total = list.reduce(add);\\nlog(total);</code></pre>"</script>`,
          ),
        );
      case "/windows": // a window that signs someone in and tells the page that opened it, and a plain new tab by script
        return html(
          page(
            "Windows",
            `<h1>Windows</h1><button id="small" onclick="window.open('/small','_blank','width=420,height=300')">Sign in</button> <button id="tab" onclick="window.open('/three')">Tab</button><p id="said"></p><script>onmessage=(e)=>said.textContent=e.data</script>`,
          ),
        );
      case "/small":
        return html(
          page("Small", `<h1>Small</h1><script>opener.postMessage("signed in",location.origin);close()</script>`),
        );
      case "/files": // a file that nobody could tell from its address
        return html(page("Files", `<h1>Files</h1><button id="get" onclick="location.href='/give'">Get it</button>`));
      case "/give":
        r.writeHead(200, {
          "Content-Type": "application/octet-stream",
          "Content-Disposition": 'attachment; filename="given.c"',
        });
        return r.end("int given;\n");
      case "/members": {
        // asks for a name by itself, as the pages of a course sometimes do
        const right = q.headers.authorization === "Basic " + Buffer.from("ada:engine").toString("base64");
        if (right) return html(page("Members", "<h1>Come in</h1>"));
        r.writeHead(401, { "Content-Type": "text/html", "WWW-Authenticate": 'Basic realm="Solutions of the course"' });
        return r.end(page("No", "<h1>Not without a name</h1>"));
      }
      case "/pretender": // a picture that would like to have a password
        return html(page("Pretender", `<h1>Pretender</h1><img src="/members">`));
      // Three pages that are wider than half a screen: a course made for a whole one, a text with a large figure, and a game that
      // cuts itself off. Each knows how wide it was when it was first seen.
      case "/course/1":
      case "/course/2":
        return html(
          page(
            "The course " + pathname.at(-1),
            `<script>requestAnimationFrame(()=>began=innerWidth)</script><table width="940"><tr><td><h1>Course</h1><a id="next" href="/course/2">Next week</a>${long.replaceAll("</p>", " To find one, a program begins at the first and goes from node to node.</p>")}</table>`,
          ),
        );
      case "/figure":
        return html(page("A figure", `<h1>Figure</h1><div id="figure" style="width:1300px;height:90px"></div>${long}`));
      case "/game":
        return html(
          page("A game", `<style>html{overflow:hidden}</style><h1>Game</h1><div style="width:1500px">${long}</div>`),
        );
      case "/noisy":
        return html(
          page("Noisy", `<h1>Noisy</h1><div class="ad-banner">Buy this</div><script src="/ads/tag.js"></script>`),
        );
      case "/ads/tag.js":
        r.writeHead(200, { "Content-Type": "text/javascript" });
        return r.end("document.title = 'An advertisement ran'");
      case "/spy": // wants the desk: its address is a guess any page can make
        return html(page("Spy", "<h1>Spy</h1>"));
      case "/icon.svg":
        r.writeHead(200, { "Content-Type": "image/svg+xml" });
        return r.end(
          `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><circle cx="8" cy="8" r="7" fill="tomato"/></svg>`,
        );
      case "/login":
        return html(page("Signed in", "<h1>Signed in</h1>"), {
          "Set-Cookie": [
            "lax=1; Path=/; HttpOnly; SameSite=Lax; Max-Age=9999",
            "strict=1; Path=/; HttpOnly; SameSite=Strict; Max-Age=9999",
            "plain=1; Path=/; Max-Age=9999",
          ],
        });
      case "/me":
        return html(page("Me", `<h1 id="me">${cookies}</h1>`), { "X-Frame-Options": "DENY" });
      case "/deny":
        return html(page("Denied", `<h1>Shown all the same</h1>`), {
          "X-Frame-Options": "SAMEORIGIN",
          "Content-Security-Policy": "frame-ancestors 'none'; script-src 'self'",
        });
      case "/strict":
        return html(page("Strict", `<h1>Strict</h1><script>document.title="A script ran"</script>`), {
          "Content-Security-Policy": "script-src 'self'",
        });
      case "/bust":
        return html(
          page(
            "Wants the window",
            `<h1>Buster</h1><script>try{if(top!==self)top.location=self.location}catch(e){document.title="Could not leave"}</script>`,
          ),
        );
      case "/late": // writes itself anew when it is already there
        return html(
          `<!doctype html><title>Late</title><script>setTimeout(()=>{document.open();document.write('<!doctype html><title>Late</title><style>body{background:#fff;color:#111}</style><h1>Written late</h1><p>'+'words '.repeat(80));document.close()},300)</script><p>Wait`,
        );
      case "/silent":
        return;
      case "/paper.pdf":
        r.writeHead(200, { "Content-Type": "application/pdf" });
        return r.end("%PDF-1.4\n");
      default:
        r.writeHead(404, { "Content-Type": "text/html" });
        r.end(page("Not here", "<h1>404</h1>"));
    }
  });
