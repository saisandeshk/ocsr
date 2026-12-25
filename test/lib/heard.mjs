// Loaded into a desk of the tests: writes down what it is asked, and which requests came with its key or with the pass for the
// reader's own programs. A proxy in front of it could not: the app refuses a desk that is not on the port it speaks of.
import { appendFileSync } from "node:fs";
import http from "node:http";

const { emit } = http.Server.prototype;
http.Server.prototype.emit = function (name, q, ...rest) {
  if (name === "request" || name === "upgrade") {
    const key = q.headers.authorization || q.headers["x-ocsr-pass"] ? " with the key" : "";
    appendFileSync(process.env.OCSR_HEARD, `${q.method} ${q.headers.host}${q.url}${key}\n`);
  }
  return emit.call(this, name, q, ...rest);
};
