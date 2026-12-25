// What holds the desk shut against the machine's network and the browser's other sites. These guard the defenses an
// attacker's page or a page on the reader's own network would lean on; a change that opens one fails here.
import assert from "node:assert/strict";
import { connect } from "node:net";
import { after, before, test } from "node:test";
import { startDesk, type Desk } from "./lib/desk.ts";

let d: Desk;
let port = 0;
before(async () => {
  d = await startDesk();
  port = Number(new URL(d.base).port);
});
after(async () => await d.stop());

/** A raw request, so the Host header can be set (fetch forbids it). Returns the status line and headers. */
function raw(lines: string[]) {
  return new Promise<{ status: number; head: string }>((done, fail) => {
    const s = connect(port, "127.0.0.1", () => s.write(lines.join("\r\n") + "\r\n\r\n"));
    let buf = "";
    s.on("data", (b) => (buf += b));
    s.on("error", fail);
    s.on("end", () => done({ status: Number(buf.split(" ")[1]) || 0, head: buf.split("\r\n\r\n")[0] }));
  });
}
const bearer = () => `Authorization: Bearer ${d.key}`;

test("a name pointed at this machine cannot speak for the desk (DNS rebinding)", async () => {
  const auth = bearer();
  for (const host of ["evil.example.com", "attacker.test", "ocsr.attacker.com:" + port])
    assert.equal(
      (await raw([`GET /api/system HTTP/1.1`, `Host: ${host}`, auth, "Connection: close"])).status,
      421,
      `Host ${host} was accepted`,
    );
  assert.equal(
    (await raw([`GET /api/system HTTP/1.1`, `Host: 127.0.0.1:${port}`, auth, "Connection: close"])).status,
    200,
  );
});

test("the key alone is not enough from another site (CSRF)", async () => {
  // A cross-site page can neither read the cookie (SameSite=Strict) nor set the header, but even with the key a non-GET
  // request from another origin is refused.
  const r = await raw([
    `POST /api/workspaces HTTP/1.1`,
    `Host: 127.0.0.1:${port}`,
    bearer(),
    `Origin: https://evil.example.com`,
    `Content-Type: application/json`,
    `Content-Length: 2`,
    "Connection: close",
    "",
    "{}",
  ]);
  assert.equal(r.status, 403, "a cross-origin write with the key went through");
});

test("without the key the desk is locked", async () => {
  const r = await raw([`GET /api/workspaces HTTP/1.1`, `Host: 127.0.0.1:${port}`, "Connection: close"]);
  assert.equal(r.status, 401);
});

test("an address on the reader's own machine or network is not fetched for a page", async () => {
  // web.ts looks pages up and refuses private targets. The server does not import the test's DNS, so a numeric private
  // address is the honest probe.
  for (const url of [
    "http://127.0.0.1:1/",
    "http://169.254.169.254/latest/meta-data/",
    "http://[::1]:80/",
    "http://10.0.0.1/",
  ]) {
    const r = await d.api("GET", "/web/look?url=" + encodeURIComponent(url));
    assert.equal(r.status, 403, `${url} was looked at`);
  }
});

test("paths from the client stay inside their workspace", async () => {
  const id = (await d.api("POST", "/workspaces", { name: "paths" })).data.id;
  for (const p of ["..%2f..%2f..%2f..%2fetc%2fpasswd", "%2fetc%2fpasswd", "..%2f.ssh%2fid_ed25519"]) {
    const r = await d.api("GET", `/workspaces/${id}/file/${p}?raw=1`);
    assert.ok(r.status === 400 || r.status === 404, `${p} gave ${r.status}`);
  }
});

test("a program result page is reachable only behind the key", async () => {
  // Notebook results that carry scripts are served from /api/cells/frame, sandboxed (covered by the cells tests). It must
  // not be reachable without the key, and another site in the browser gets nothing from it.
  const open = await raw([`GET /api/cells/frame/none HTTP/1.1`, `Host: 127.0.0.1:${port}`, "Connection: close"]);
  assert.equal(open.status, 401, "cell frames are reachable without the key");
});
