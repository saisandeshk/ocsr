// A small, real PDF: lines of text, drawings, links between pages, and a password if asked.
import { createHash } from "node:crypto";

export type Leaf = {
  lines: [x: number, y: number, size: number, text: string, font?: "F1" | "F2" | "F3" | "F4"][];
  /** To a page, to a height on a page, or to an address. */
  links?: [x: number, y: number, w: number, to: number | string | [page: number, y: number]][];
  /** Drawn first, in the operators of the file itself. */ paint?: string;
};
const rc4 = (key: Buffer, data: Buffer) => {
  const s = Array.from({ length: 256 }, (_, i) => i);
  const out = Buffer.alloc(data.length);
  for (let i = 0, j = 0; i < 256; i++) {
    j = (j + s[i] + key[i % key.length]) & 255;
    [s[i], s[j]] = [s[j], s[i]];
  }
  for (let k = 0, i = 0, j = 0; k < data.length; k++) {
    i = (i + 1) & 255;
    j = (j + s[i]) & 255;
    [s[i], s[j]] = [s[j], s[i]];
    out[k] = data[k] ^ s[(s[i] + s[j]) & 255];
  }
  return out;
};
const md5 = (...b: Buffer[]) => createHash("md5").update(Buffer.concat(b)).digest();
export function makePdf(pages: Leaf[], o: { title?: string; password?: string } = {}): Buffer {
  const pad = Buffer.from("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A", "hex");
  const id = md5(Buffer.from(JSON.stringify(pages)));
  const pw = Buffer.concat([Buffer.from(o.password || ""), pad]).subarray(0, 32);
  const owner = rc4(md5(pw).subarray(0, 5), pw);
  const rights = Buffer.from([252, 255, 255, 255]);
  const key = md5(pw, owner, rights, id).subarray(0, 5);
  const seal = (n: number, b: Buffer) =>
    o.password ? rc4(md5(key, Buffer.from([n & 255, n >> 8, 0, 0, 0])).subarray(0, 10), b) : b;
  const text = (n: number, s: string) => `<${seal(n, Buffer.from(s, "latin1")).toString("hex")}>`;
  const out: Buffer[] = [Buffer.from("%PDF-1.4\n%\xe2\xe3\n", "latin1")];
  const at: number[] = [];
  let size = out[0].length;
  const put = (n: number, ...body: (string | Buffer)[]) => {
    const b = Buffer.concat(
      [`${n} 0 obj\n`, ...body, "\nendobj\n"].map((x) => (typeof x === "string" ? Buffer.from(x, "latin1") : x)),
    );
    at[n] = size;
    out.push(b);
    size += b.length;
  };
  const page = (i: number) => 10 + i * 2;
  put(1, "<</Type/Catalog/Pages 2 0 R>>");
  put(2, `<</Type/Pages/Count ${pages.length}/Kids[${pages.map((_, i) => page(i) + " 0 R").join(" ")}]>>`);
  [
    ["Helvetica", 3],
    ["Courier", 4],
    ["Helvetica-Bold", 5],
    ["Helvetica-Oblique", 8],
  ].forEach(([f, n]) => put(n as number, `<</Type/Font/Subtype/Type1/BaseFont/${f}/Encoding/WinAnsiEncoding>>`));
  put(6, o.title ? `<</Title ${text(6, o.title)}>>` : "<<>>");
  if (o.password)
    put(7, `<</Filter/Standard/V 1/R 2/P -4/O<${owner.toString("hex")}>/U<${rc4(key, pad).toString("hex")}>>>`);
  pages.forEach((p, i) => {
    const body =
      (p.paint || "") +
      p.lines
        .map(([x, y, s, t, f = "F1"]) => `BT /${f} ${s} Tf ${x} ${y} Td (${t.replace(/[\\()]/g, "\\$&")}) Tj ET`)
        .join("\n");
    const n = page(i) + 1;
    const data = seal(n, Buffer.from(body, "latin1"));
    const links = (p.links || []).map(
      ([x, y, w, to]) =>
        `<</Type/Annot/Subtype/Link/Border[0 0 0]/Rect[${x} ${y - 3} ${x + w} ${y + 11}]${typeof to === "string" ? `/A<</S/URI/URI ${text(page(i), to)}>>` : `/Dest[${page((typeof to === "number" ? to : to[0]) - 1)} 0 R/XYZ 0 ${typeof to === "number" ? 700 : to[1]} 0]`}>>`,
    );
    put(
      page(i),
      `<</Type/Page/Parent 2 0 R/MediaBox[0 0 468 648]/Resources<</Font<</F1 3 0 R/F2 4 0 R/F3 5 0 R/F4 8 0 R>>>>/Contents ${n} 0 R/Annots[${links.join("")}]>>`,
    );
    put(n, `<</Length ${data.length}>>stream\n`, data, "\nendstream");
  });
  const list = Object.keys(at).map(Number);
  const refs = list.map((n) => `${n} 1\n${String(at[n]).padStart(10, "0")} 00000 n \n`).join("");
  return Buffer.concat([
    ...out,
    Buffer.from(
      `xref\n0 1\n0000000000 65535 f \n${refs}trailer\n<</Size ${Math.max(...list) + 1}/Root 1 0 R/Info 6 0 R/ID[<${id.toString("hex")}><${id.toString("hex")}>]${o.password ? "/Encrypt 7 0 R" : ""}>>\nstartxref\n${size}\n%%EOF`,
    ),
  ]);
}
