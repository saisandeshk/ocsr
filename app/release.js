// node release.js FROM TO VERSION : makes a release out of what electron-builder has put into FROM. TO then holds the files under the
// names they are offered as, and latest.json, which says what the newest version is and what each file has to be. update.js and the
// scripts in laptop/ read it; ocsr.sh does so without a parser, so every file has a line of its own.
import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const [from, to, version] = process.argv.slice(2);
if (!/^\d+\.\d+\.\d+$/.test(version ?? "")) throw new Error("node release.js FROM TO VERSION");
mkdirSync(to, { recursive: true });
const lines = readdirSync(from)
  .filter((f) => /^ocsr-.*\.(exe|AppImage|deb)$/.test(f))
  .sort()
  .map((f) => {
    const name = f.replace("-setup-x64", "-setup"), // the one that nearly everybody needs
      data = readFileSync(join(from, f));
    copyFileSync(join(from, f), join(to, name));
    return `    "${name}": { "size": ${data.length}, "sha512": "${createHash("sha512").update(data).digest("hex")}" }`;
  });
writeFileSync(join(to, "latest.json"), `{\n  "version": "${version}",\n  "files": {\n${lines.join(",\n")}\n  }\n}\n`);
console.log(readFileSync(join(to, "latest.json"), "utf8"));
