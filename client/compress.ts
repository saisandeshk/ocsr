// Brotli copies beside the built files, so the app loads fast over an SSH tunnel.
import { readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { brotliCompress, constants } from "node:zlib";
import { promisify } from "node:util";
const br = promisify(brotliCompress);
const dist = join(import.meta.dirname, "dist");
let before = 0;
let after = 0;
await Promise.all(
  (readdirSync(dist, { recursive: true }) as string[])
    .filter((f) => /\.(js|css|html|svg|json|wasm|ttf|mjs)$/.test(f))
    .map(async (f) => {
      const p = join(dist, f);
      const b = readFileSync(p);
      if (statSync(p).size < 1024) return;
      // Seconds here, once, for a tenth less on the way each time. The last step (11) takes twice as long for a hundredth more.
      const c = await br(b, { params: { [constants.BROTLI_PARAM_QUALITY]: 10 } });
      writeFileSync(p + ".br", c);
      before += b.length;
      after += c.length;
    }),
);
console.log(`Compressed ${(before / 1e6).toFixed(1)} MB to ${(after / 1e6).toFixed(1)} MB`);
