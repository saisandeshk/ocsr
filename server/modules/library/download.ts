// Fetches a PDF from the web for the reader. Follows redirects, and never lets an address lead back into this machine or its network.
import { createWriteStream, rmSync } from "node:fs";
import { lookup } from "node:dns";
import { request as http, type IncomingMessage } from "node:http";
import { request as https } from "node:https";
import { BlockList, isIP, type LookupFunction } from "node:net";
import { lastOf } from "../../../shared/pdf.ts";
import { Fail } from "../../http.ts";
import { nameIn } from "../web.ts";

const MOST = 600 << 20;
const inner = new BlockList();
for (const [net, bits] of [
  ["0.0.0.0", 8],
  ["10.0.0.0", 8],
  ["100.64.0.0", 10],
  ["127.0.0.0", 8],
  ["169.254.0.0", 16],
  ["172.16.0.0", 12],
  ["192.0.0.0", 24],
  ["192.168.0.0", 16],
  ["198.18.0.0", 15],
  ["224.0.0.0", 3],
] as const)
  inner.addSubnet(net, bits);
for (const [net, bits] of [
  ["::", 127],
  ["64:ff9b::", 96],
  ["fc00::", 7],
  ["fe80::", 10],
  ["ff00::", 8],
] as const)
  inner.addSubnet(net, bits, "ipv6");
/** Addresses of this machine and its network. IPv4 written as IPv6 is unwrapped first. */
export function isPrivate(ip: string) {
  const v4 = /^::ffff:(\d+\.\d+\.\d+\.\d+)$/i.exec(ip)?.[1] || ip;
  const kind = isIP(v4);
  return !kind || inner.check(v4, kind === 6 ? "ipv6" : "ipv4") || /^::ffff:/i.test(v4);
}
// Tests serve their files from this machine; nothing else sets this.
const open = process.env.OCSR_ALLOW_PRIVATE === "1";
const refuse = () => new Fail(400, "That address is inside a private network, so it was not opened.");

// The check sits where the connection is made: a name that answers differently the second time gains nothing.
const guarded: LookupFunction = (name, options, done) =>
  lookup(name, { ...options, all: true }, (e, all) => {
    if (e) return done(e, "", 4);
    const good = open ? all : all.filter((a) => !isPrivate(a.address));
    if (!good.length) return done(refuse() as any, "", 4);
    (options as any).all ? (done as any)(null, good) : done(null, good[0].address, good[0].family);
  });

/** Opens an address for reading. What it answers comes as it arrives. */
export async function get(
  address: string,
  signal: AbortSignal,
  accept: string,
): Promise<{ res: IncomingMessage; url: URL }> {
  let url: URL;
  try {
    url = new URL(address);
  } catch {
    throw new Fail(400, "That does not look like an address.");
  }
  for (let hops = 0; hops < 9; hops++) {
    if (!/^https?:$/.test(url.protocol)) throw new Fail(400, "Only web addresses can be opened.");
    const host = url.hostname.replace(/^\[|\]$/g, "");
    if (!open && isIP(host) && isPrivate(host)) throw refuse();
    const res = await new Promise<IncomingMessage>((done, fail) =>
      (url.protocol === "https:" ? https : http)(
        url,
        {
          lookup: guarded,
          signal,
          timeout: 30_000,
          headers: { "User-Agent": "Mozilla/5.0 (compatible; ocsr)", Accept: accept, "Accept-Encoding": "identity" },
        },
        done,
      )
        .on("timeout", function (this: any) {
          this.destroy(new Fail(504, `${url.hostname} did not answer.`));
        })
        .on("error", fail)
        .end(),
    );
    if (res.statusCode! >= 300 && res.statusCode! < 400 && res.headers.location) {
      res.resume();
      url = new URL(res.headers.location, url);
      continue;
    }
    if (res.statusCode !== 200) {
      res.resume();
      throw new Fail(
        res.statusCode === 401 || res.statusCode === 403 ? 403 : 502,
        res.statusCode === 404
          ? "Nothing is at that address."
          : res.statusCode === 401 || res.statusCode === 403
            ? `${url.hostname} keeps this for people who have signed in. Download it in your browser and drop it here.`
            : `${url.hostname} answered ${res.statusCode}.`,
      );
    }
    return { res, url };
  }
  throw new Fail(502, "That address keeps sending us elsewhere.");
}
export const said = (e: any, address: string) =>
  e instanceof Fail
    ? e
    : e?.code === "ENOTFOUND" || e?.code === "EAI_AGAIN"
      ? new Fail(502, `${new URL(address).hostname} could not be found.`)
      : /^(ETIMEDOUT|ECONNREFUSED|ENETUNREACH|EHOSTUNREACH)$/.test(e?.code)
        ? new Fail(502, `${new URL(address).hostname} does not answer.`)
        : new Fail(502, "The download stopped before it was complete. Try again.");

/** The text of a page, or nothing: only used for names and for finding the PDF behind a page. */
export async function page(address: string, limit = 3 << 20): Promise<string> {
  try {
    const { res } = await get(address, AbortSignal.timeout(12_000), "text/html");
    let s = "";
    res.setEncoding("utf8");
    for await (const d of res) {
      s += d;
      if (s.length > limit) {
        res.destroy();
        break;
      }
    }
    return s;
  } catch {
    return "";
  }
}
export const isPdf = async (address: string) => {
  try {
    const { res } = await get(address, AbortSignal.timeout(4000), "application/pdf,*/*");
    const type = String(res.headers["content-type"]);
    res.destroy();
    return /application\/(x-)?pdf/.test(type);
  } catch {
    return false;
  }
};
/** The PDF a paper's own page names, in the tag that scholarly search engines read. */
export const pdfIn = (html: string, base: string) => {
  const tag = html.match(/<meta[^>]+citation_pdf_url[^>]*>/i)?.[0];
  const to = tag && /content\s*=\s*["']([^"']+)/i.exec(tag)?.[1];
  try {
    return to ? new URL(to.replace(/&amp;/g, "&"), base).href : null;
  } catch {
    return null;
  }
};

/** Downloads into `file`. A web page is searched for the PDF it stands for, once. */
export async function download(
  address: string,
  file: string,
  progress: (got: number, total: number) => void,
  again = true,
): Promise<{ url: string; name?: string }> {
  try {
    const { res, url } = await get(address, AbortSignal.timeout(20 * 60_000), "application/pdf,*/*;q=0.8");
    const total = Number(res.headers["content-length"]) || 0;
    if (total > MOST) {
      res.destroy();
      throw new Fail(413, `That file is ${Math.round(total / 1e6)} MB, which is more than ocsr downloads.`);
    }
    let got = 0;
    let head = Buffer.alloc(0);
    let out: ReturnType<typeof createWriteStream> | undefined;
    res.setTimeout(45_000, () => res.destroy(new Fail(504, `${url.hostname} stopped sending.`)));
    for await (const d of res as AsyncIterable<Buffer>) {
      got += d.length;
      if (got > MOST) {
        res.destroy();
        throw new Fail(413, "That file is larger than ocsr downloads.");
      }
      if (!out) {
        head = Buffer.concat([head, d]);
        if (head.length < 1024 && got !== total) continue;
        if (!head.subarray(0, 1024).includes("%PDF-")) break;
        out = createWriteStream(file);
        out.on("error", (e) => res.destroy(e));
        out.write(head);
      } else if (!out.write(d)) await new Promise((go) => out!.once("drain", go));
      progress(got, total);
    }
    if (!out && head.includes("%PDF-")) {
      out = createWriteStream(file);
      out.write(head);
    }
    if (!out) {
      const html = again ? await page(url.href) : "";
      const to = pdfIn(html, url.href);
      if (to && to !== address) return await download(to, file, progress, false);
      throw new Fail(415, "That address gives a web page, not a PDF.");
    }
    await new Promise<void>((done, fail) => out!.on("error", fail).end(() => done()));
    if (total && got < total) throw new Error("short");
    return {
      url: url.href,
      name: nameIn(res.headers) || lastOf(url),
    };
  } catch (e) {
    rmSync(file, { force: true });
    throw said(e, address);
  }
}
