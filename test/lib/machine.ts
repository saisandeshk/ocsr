// A machine to connect to that does as it is told: an SSH server that wants a password or a code, is slow, hangs up, or shows
// another key, with a small desk behind it. The real sshd can do none of that without being root.
import { spawn } from "node:child_process";
import { createHash, createHmac, timingSafeEqual } from "node:crypto";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer, type Server } from "node:http";
import { createRequire } from "node:module";
import { connect, createServer as connections, type AddressInfo, type Socket } from "node:net";
import { join } from "node:path";
import { root } from "./desk.ts";
import { scratch } from "./scratch.ts";
import { free } from "./setup.ts";

const app = createRequire(join(root, "app/link.js"));
/** Nothing when the packages of the app are not here: then its tests are left out. */
export const ssh2 = (() => {
  try {
    return app("ssh2") as any;
  } catch {
    return null;
  }
})();

export type Rules = {
  /** What gets in, besides the keys in ~/.ssh/authorized_keys. */
  password?: string;
  /** The machine's own questions, with the answers it wants. */
  questions?: { prompt: string; echo: boolean; answer: string }[];
  /** After a right password it wants these too. */
  both?: boolean;
  /** So many wrong tries, and it hangs up, as sshd does. */
  tries?: number;
  /** It hangs up on whoever has not got in after so long. */
  grace?: number;
  /** It takes its time over a password. */
  slow?: number;
};

/** The program that a laptop talks to, with only what a laptop asks of it. */
const OCSR = `#!/bin/bash
cd; case $1 in
  _hello) shift; [ "$1" != --still ] || shift
    if [ "$1" ] && ! grep -qF "$1" .ssh/authorized_keys 2>/dev/null; then mkdir -p .ssh; echo "restrict,port-forwarding $1" >>.ssh/authorized_keys; fi
    [ ! -e broken ] || { printf '\\n  ocsr does not start.\\n  Its disk is full.\\n\\n' >&2; exit 1; }
    read -r name port key socket <desk
    printf 'ocsr-laptop 1\\nname %s\\nport %s\\nkey %s\\nversion 1\\n' $name $port $key
    [ ! "$socket" ] || echo "socket $socket" ;;
  _forget) grep -vF "$2" .ssh/authorized_keys >keys; cat keys >.ssh/authorized_keys ;;
  update) [ ! -e broken ] || { printf '\\n  The new version cannot be fetched.\\n\\n' >&2; exit 1; }
    echo '  Fetch      looked for a new version'; echo '  Desk       running the new version' ;;
esac
`;

/** A desk that says who it is, sends as much as it is asked for, and echoes what comes over a socket. `says`: the port it is on,
 *  as far as that machine knows. `old`: from before it could show that it knows the key. `socket`: where it listens besides. */
export async function smallDesk(key: string, port = 0, says = port, old = false, socket = "") {
  const asked: string[] = [];
  /** How many have come in each way. */
  const came = { port: 0, socket: 0 };
  const s: Server = createServer((q, r) => {
    asked.push(q.url!);
    const word = /^\/health(?:\?prove=(\w+))?$/.exec(q.url!);
    if (word) {
      const proof = createHmac("sha256", key).update(`desk ${says} ${word[1]}`).digest("hex");
      return void r.end(JSON.stringify({ ok: true, app: "ocsr", ...(old ? {} : { port: says, proof }) }));
    }
    if (q.headers.authorization !== "Bearer " + key) return void r.writeHead(401).end();
    if (q.url === "/api/about") return void r.end("{}");
    const big = /^\/big\/(\d+)/.exec(q.url!);
    if (!big) return void r.writeHead(404).end();
    let left = Number(big[1]);
    const block = Buffer.alloc(64 * 1024, "x");
    r.writeHead(200, { "content-length": left });
    const go = () => {
      while (left > 0) {
        const part = block.subarray(0, Math.min(left, block.length));
        left -= part.length;
        if (!r.write(part)) return void r.once("drain", go);
      }
      r.end();
    };
    go();
  });
  s.on("upgrade", (_, sock) => {
    sock.write("HTTP/1.1 101 ok\r\nupgrade: echo\r\nconnection: upgrade\r\n\r\n");
    sock
      .on("data", (d) => sock.write(d))
      .on("end", () => sock.end())
      .on("error", () => {});
  });
  await new Promise<void>((done, fail) => s.once("error", fail).listen(port, "127.0.0.1", done));
  s.on("connection", (c) => came[c.localPort ? "port" : "socket"]++);
  const beside = connections({ allowHalfOpen: true }, (c) => s.emit("connection", c));
  if (socket) {
    rmSync(socket, { force: true });
    await new Promise<void>((done) => beside.listen(socket, done));
  }
  return {
    port: (s.address() as AddressInfo).port,
    key,
    asked,
    came,
    close: () => {
      if (socket) beside.close();
      return new Promise<void>((done) => (s.close(() => done()), s.closeAllConnections()));
    },
  };
}

export async function machine(rules: Rules = {}) {
  const home = scratch("ocsr-machine");
  const pair = () => ssh2.utils.generateKeyPairSync("ed25519");
  const m = {
    rules,
    home,
    host: pair(),
    port: 0,
    /** Everything it was asked: the ways in that were tried, and the commands. */
    tried: [] as string[],
    ran: [] as string[],
    connections: 0,
    live: new Set<Socket>(),
    desk: null as Awaited<ReturnType<typeof smallDesk>> | null,
    /** What the desk there is, whether it runs or not. Its port is one of that machine: nobody answers at it here. */
    is: { name: "atlas", port: await free(), key: "key-of-" + home.slice(-6) },
    /** Does it do what it is told: start the desk? */
    starts: true,
    /** Is its desk from before the app? */
    old: false,
    /** The desk's socket, where it has one, and whether this machine lets a laptop go there. */
    socket: "",
    sockets: true,
    async up(port = m.is.port, key = m.is.key) {
      await m.desk?.close();
      m.desk = await smallDesk(key, 0, port, m.old, m.socket);
      Object.assign(m.is, { port, key });
      m.note();
    },
    async down() {
      await m.desk?.close();
      m.desk = null;
    },
    note: () => writeFileSync(join(home, "desk"), `${m.is.name} ${m.is.port} ${m.is.key} ${m.socket}\n`),
    install() {
      mkdirSync(join(home, ".local/bin"), { recursive: true });
      writeFileSync(join(home, ".local/bin/ocsr"), OCSR, { mode: 0o755 });
    },
    uninstall: () => rmSync(join(home, ".local/bin/ocsr"), { force: true }),
    keys: () => {
      try {
        return readFileSync(join(home, ".ssh/authorized_keys"), "utf8").split("\n").filter(Boolean);
      } catch {
        return [];
      }
    },
    /** The network goes away, or the machine does. */
    async off() {
      m.live.forEach((s) => s.destroy());
      await new Promise((done) => (server ? server.close(done) : done(0)));
      server = null;
    },
    async on() {
      server = make();
      await new Promise<void>((done) => server.listen(m.port, "127.0.0.1", done));
      m.port = server.address().port;
    },
    async close() {
      await m.off();
      await m.down();
      rmSync(home, { recursive: true, force: true });
    },
    fingerprint: () =>
      "SHA256:" +
      createHash("sha256")
        .update(ssh2.utils.parseKey(m.host.public).getPublicSSH())
        .digest("base64")
        .replace(/=+$/, ""),
  };
  let server: any = null;
  const same = (a: string, b: string) => a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b));
  const make = () =>
    new ssh2.Server({ hostKeys: [m.host.private] }, (c: any) => {
      m.connections++;
      let wrong = 0,
        half = false;
      const sock: Socket = c._sock;
      m.live.add(sock);
      sock.once("close", () => m.live.delete(sock));
      c.on("error", () => {});
      if (m.rules.grace) setTimeout(() => c.authenticated || sock.destroy(), m.rules.grace).unref();
      c.on("authentication", (x: any) => {
        const methods = [
          "publickey",
          ...(m.rules.password !== undefined ? ["password"] : []),
          ...(m.rules.questions ? ["keyboard-interactive"] : []),
        ];
        const no = () => {
          // Only what is signed counts as a try, or a wrong word.
          if (x.method !== "none" && ++wrong >= (m.rules.tries ?? 6))
            return void (c._protocol.disconnect(14), sock.end());
          x.reject(half ? ["keyboard-interactive"] : methods);
        };
        if (x.method === "publickey") {
          const k = m.keys().find((l) => l.includes(x.key.data.toString("base64")));
          if (!x.signature) m.tried.push("key");
          if (!k) return no();
          if (
            x.signature &&
            !ssh2.utils.parseKey(k.replace(/^.*?(?=ssh-)/, "")).verify(x.blob, x.signature, x.hashAlgo)
          )
            return no();
          return x.accept();
        }
        if (x.method === "password") {
          m.tried.push("password " + x.password);
          return void setTimeout(() => {
            if (!same(x.password, m.rules.password ?? "")) return no();
            if (!m.rules.both) return x.accept();
            half = true;
            x.reject(["keyboard-interactive"], true);
          }, m.rules.slow ?? 0);
        }
        if (x.method === "keyboard-interactive" && m.rules.questions && (!m.rules.both || half)) {
          const all = m.rules.questions;
          return x.prompt(
            all.map(({ prompt, echo }) => ({ prompt, echo })),
            (answers: string[]) => {
              m.tried.push("answers " + answers.join(","));
              if (answers.length === all.length && answers.every((a, i) => same(a, all[i].answer))) x.accept();
              else no();
            },
          );
        }
        no();
      });
      c.on("ready", () => {
        c.on("session", (accept: any) => {
          accept().on("exec", async (accept: any, _: any, info: any) => {
            const ch = accept();
            m.ran.push(info.command);
            if (/ocsr _hello(?! --still)/.test(info.command) && m.starts && !m.desk) await m.up();
            const p = spawn("bash", ["-c", info.command], {
              env: { HOME: home, PATH: process.env.PATH, LANG: "C.UTF-8" },
              stdio: ["ignore", "pipe", "pipe"],
            });
            p.stdout.on("data", (d) => ch.write(d));
            p.stderr.on("data", (d) => ch.stderr.write(d));
            p.on("close", async (code) => {
              if (/ocsr update$/.test(info.command) && !code) {
                m.old = false;
                await m.up();
              }
              ch.exit(code ?? 1);
              ch.end();
            });
            ch.on("error", () => {});
          });
        });
        if (m.sockets)
          c.on("openssh.streamlocal", (accept: any, reject: any, info: any) => {
            let there = false;
            const s = connect(info.socketPath, () => {
              there = true;
              const ch = accept();
              ch.on("error", () => {});
              s.pipe(ch).pipe(s);
              ch.on("close", () => s.destroy());
            });
            s.on("error", () => there || reject());
          });
        c.on("tcpip", (accept: any, reject: any, info: any) => {
          if (!m.desk || info.destPort !== m.is.port) return void reject();
          const s = connect(m.desk.port, "127.0.0.1", () => {
            const ch = accept();
            ch.on("error", () => {});
            s.pipe(ch).pipe(s);
            ch.on("close", () => s.destroy());
          });
          let there = false;
          s.on("connect", () => (there = true));
          s.on("error", () => there || reject());
        });
      });
    });
  m.install();
  await m.up();
  await m.on();
  return m;
}
export type Machine = Awaited<ReturnType<typeof machine>>;
