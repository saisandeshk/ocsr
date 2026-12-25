// What ocsr fetches, exactly: the version, the address and the checksum for each kind of machine.
// To update a tool, change its version and its checksums together. Checksums are SHA-256 in hex, or npm's SHA-512 in base64.
export type Pack = {
  url: string;
  sum: string;
  as: "zip" | "tgz" | "txz" | "gz" | "file";
  /** Where it goes inside the tool's folder. */ into?: string;
  /** Leading folders to drop. */ strip?: number;
};
export type Arch = "x64" | "arm64";
export type Tool = {
  version: string;
  /** For people: "Fetching C and C++ support". */
  what: string;
  /** The program inside the tool's folder. Empty: the folder itself. */
  bin: string;
  /** Roughly what is downloaded, in bytes, until the server says exactly. */
  size: number;
  packs: (arch: Arch) => Pack[];
  /** The machine's own copy will do from this version on, and below `below` when that matters. */
  own?: { cmd: string; args?: string[]; from: string; below?: string };
  /** Other tools it needs first. */
  needs?: string[];
};

const npm = (name: string, version: string, sum: string): Pack => ({
  url: `https://registry.npmjs.org/${name}/-/${name.split("/").pop()}-${version}.tgz`,
  sum,
  as: "tgz",
  into: "node_modules/" + name,
  strip: 1,
});
const github = (repo: string, tag: string, file: string) =>
  `https://github.com/${repo}/releases/download/${tag}/${file}`;
const pick = <T>(arch: Arch, x64: T, arm64: T) => (arch === "x64" ? x64 : arm64);
/** The names other people give the two machines. */
const gnu = (a: Arch) => pick(a, "x86_64", "aarch64");
const go = (a: Arch) => pick(a, "amd64", "arm64");

export const pins: Record<string, Tool> = {
  // From PyPI rather than GitHub: a fifth of the size, clang's own headers included, and built for arm64 too.
  clangd: {
    version: "22.1.1",
    what: "C and C++ support",
    bin: "clangd/data/bin/clangd",
    size: 25_650_313,
    own: { cmd: "clangd", from: "19" },
    packs: (a) => [
      {
        url:
          "https://files.pythonhosted.org/packages/" +
          pick(
            a,
            "9d/90/7febb5da8fe7130772f2d881aa69b806fabb4655da384b9aff9735b20fd2/clangd-22.1.1-py2.py3-none-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl",
            "ff/6e/bb87d4ebf958b63d0a1a1bc148c013d9b5471211eff75cc49681034b8842/clangd-22.1.1-py2.py3-none-manylinux_2_27_aarch64.manylinux_2_28_aarch64.whl",
          ),
        sum: pick(
          a,
          "861ccf58c143bcfcb3afd23c1e6c5d09144d3d634152221065d84102dfc35d4a",
          "672338afbbb5989b66cd0c1354eb2406f77fdc2a97d5b594ee8dd26c745b250f",
        ),
        as: "zip",
      },
    ],
  },
  basedpyright: {
    version: "1.40.3",
    what: "Python support",
    bin: "node_modules/basedpyright/langserver.index.js",
    size: 7_400_000,
    packs: () => [
      npm(
        "basedpyright",
        "1.40.3",
        "9UpRumDWevPhAe/wf2a1TBYOfaRdQ6xpYuUevrxYFCVHen05rH+tDCGMNCsSneq8y/S0OJzl9KWMWzNa8lmk+A==",
      ),
    ],
  },
  ruff: {
    version: "0.17.8",
    what: "Python formatting",
    bin: "ruff",
    size: 10_288_236,
    own: { cmd: "ruff", from: "0.9" },
    packs: (a) => [
      {
        url: github("astral-sh/ruff", "0.17.8", `ruff-${gnu(a)}-unknown-linux-gnu.tar.gz`),
        sum: pick(
          a,
          "eb8f0373b712c82e328f85665d1db98ca3442c7e3a7bf6ba64bc9cbaaf94d5d5",
          "331d7d3e4a1c2f2faf54336f796c5b77f31befd57fab370b9eeec02b29c46e19",
        ),
        as: "tgz",
        strip: 1,
      },
    ],
  },
  uv: {
    version: "0.14.0",
    what: "Python's installer",
    bin: "uv",
    size: 17_300_110,
    own: { cmd: "uv", from: "0.8" },
    packs: (a) => [
      {
        url: github("astral-sh/uv", "0.14.0", `uv-${gnu(a)}-unknown-linux-gnu.tar.gz`),
        sum: pick(
          a,
          "5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9",
          "8c02faed8eca1fba99194a9ee56c4795ff78d894bb28559cc2898257d7a88fef",
        ),
        as: "tgz",
        strip: 1,
      },
    ],
  },
  // What pandas, scikit-learn and others do not say about their types themselves (lsp/python/types.ts).
  "python-types": {
    version: "2026-12-02",
    what: "types for Python packages",
    bin: "",
    size: 692_084,
    packs: () => [
      {
        url: "https://files.pythonhosted.org/packages/bd/b7/dd19b78bd7425b317571f01b3beb154dfbe492b92b41dfac17863c989a34/pandas_stubs-3.1.2.261202-py3-none-any.whl",
        sum: "062b0a108edc34b058e05b0cd3a6a9ee5d61be2648574b7d9ab4ebf546dffec5",
        as: "zip",
        into: "pandas",
      },
      {
        url: "https://codeload.github.com/microsoft/python-type-stubs/tar.gz/19affca5d5d75e3271267221c5da6611cb13791c",
        sum: "71eb0728daeceaca0c814fd96fccaf154b112ccb000b6fa537c3ba8ba9d8a036",
        as: "tgz",
        into: "more",
        strip: 1,
      },
    ],
  },
  // A folder to put on PYTHONPATH, so it works with whichever Python runs the program.
  debugpy: {
    version: "1.8.23",
    what: "the Python debugger",
    bin: "",
    size: 3_359_241,
    packs: () => [
      {
        url: "https://files.pythonhosted.org/packages/04/90/727107de3bd0293183e511ef2dd89b2997b115593dfb8b0f58307f2ef11c/debugpy-1.8.23-py2.py3-none-any.whl",
        sum: "3de923cdca73124a59f380cef34fbfd7c04d1b9640128247551959f85a9c9813",
        as: "zip",
      },
    ],
  },
  "rust-analyzer": {
    version: "2026-12-21",
    what: "Rust support",
    bin: "rust-analyzer",
    size: 15_782_390,
    own: { cmd: "rust-analyzer", from: "1.90" },
    packs: (a) => [
      {
        url: github("rust-lang/rust-analyzer", "2026-12-21", `rust-analyzer-${gnu(a)}-unknown-linux-gnu.gz`),
        sum: pick(
          a,
          "bd94a6cf8f3487179a19b5d3f398670ea21054b0e27c75ca69fae6f2dbd6c84c",
          "4f541d0f7a0d2960bceb84429d4bf572ae50bc5aca9dc05034cb5529e3ab257d",
        ),
        as: "gz",
      },
    ],
  },
  // zls reads Zig's own library, so the two must be the same version.
  zig: {
    version: "0.17.1",
    what: "the Zig compiler",
    bin: "zig",
    size: 57_411_036,
    own: { cmd: "zig", args: ["version"], from: "0.17", below: "0.18" },
    packs: (a) => [
      {
        url: `https://ziglang.org/download/0.17.1/zig-${gnu(a)}-linux-0.17.1.tar.xz`,
        sum: pick(
          a,
          "3581863e3cbcfd0fce0efc682ce7e9e93da96668a977791d356a26d2a7e9b17a",
          "a1546d5646eb184437918d6635ca6b762a0e889eac09cef720ee7a1ed3fe7795",
        ),
        as: "txz",
        strip: 1,
      },
    ],
  },
  zls: {
    version: "0.17.1",
    what: "Zig support",
    bin: "zls",
    size: 4_079_264,
    needs: ["zig"],
    own: { cmd: "zls", from: "0.17", below: "0.18" },
    packs: (a) => [
      {
        url: github("zigtools/zls", "0.17.1", `zls-${gnu(a)}-linux.tar.xz`),
        sum: pick(
          a,
          "ea33f60cf1dc01bffd8c3894ebbef1979268b4e3377851fa1beb5366d369c183",
          "b3db1b59665c43843dd903c8212c325e140892cb61c474b36745e41129ed5ccc",
        ),
        as: "txz",
      },
    ],
  },
  go: {
    version: "1.27.5",
    what: "the Go compiler",
    bin: "bin/go",
    size: 70_771_336,
    own: { cmd: "go", args: ["version"], from: "1.27" },
    packs: (a) => [
      {
        url: `https://go.dev/dl/go1.27.5.linux-${go(a)}.tar.gz`,
        sum: pick(
          a,
          "174b28eaedab04ef98bf14ee72d24122d14f66fcde618c76028b61d9f88fff91",
          "6646f0fca41f88090aef3ebbfc2b93a80b33c329f16f8a140302809eea0ebbdb",
        ),
        as: "tgz",
        strip: 1,
      },
    ],
  },
  // Go's team publishes it as source; it is built here, once, and Go checks what it downloads by itself.
  gopls: {
    version: "0.25.0",
    what: "Go support",
    bin: "gopls",
    size: 0,
    needs: ["go"],
    own: { cmd: "gopls", args: ["version"], from: "0.20" },
    packs: () => [],
  },
  // The native compiler, which is its own language server. One package per machine, typings of the language included.
  typescript: {
    version: "7.1.2",
    what: "JavaScript and TypeScript support",
    bin: "lib/tsc",
    size: 11_185_715,
    packs: (a) => [
      {
        ...npm(
          `@typescript/typescript-linux-${a}`,
          "7.1.2",
          pick(
            a,
            "LSv/JtN5OWFCbptROBUlqgGaYF1f7oF8jDCvrZiGIUQJZZEfCWI6QPVzV3L/o8at0PavPSzrjVhfUPdpJvg0cg==",
            "zq0kYEeJC23DfgGqh8muxOJEAhNxbWpsHpjz1iSex7sO7mX5tGZsLPmIGQO7IkJPQYNLxSQRX4FHpvH094uT1w==",
          ),
        ),
        into: "",
      },
    ],
  },
  shellcheck: {
    version: "0.12.0",
    what: "checks for shell scripts",
    bin: "shellcheck",
    size: 2_030_480,
    own: { cmd: "shellcheck", from: "0.9" },
    packs: (a) => [
      {
        url: github("koalaman/shellcheck", "v0.12.0", `shellcheck-v0.12.0.linux.${gnu(a)}.tar.gz`),
        sum: pick(
          a,
          "11b3672390576d2dc9d7172d52d51a90f917100b07e0f840a1a96bcc6bc9294e",
          "67c620344c90f87fe229844d537bc45499c9e6bb93efeb136d0ccf05b6f51aed",
        ),
        as: "tgz",
        strip: 1,
      },
    ],
  },
  shfmt: {
    version: "3.15.0",
    what: "formatting for shell scripts",
    bin: "shfmt",
    size: 3_682_464,
    own: { cmd: "shfmt", from: "3.7" },
    packs: (a) => [
      {
        url: github("mvdan/sh", "v3.15.0", `shfmt_v3.15.0_linux_${go(a)}`),
        sum: pick(
          a,
          "f2492d84c0608cccadabf7b1f94f0b669352f17c5d19ecac5f1418b6835f5e41",
          "80d76b688845a088c186a33842ab92678de473535e8c4a52a8777d0c69bd435a",
        ),
        as: "file",
      },
    ],
  },
  "bash-language-server": {
    version: "5.8.1",
    what: "Shell support",
    bin: "node_modules/bash-language-server/out/cli.js",
    size: 2_600_000,
    needs: ["shellcheck", "shfmt"],
    packs: () =>
      (
        [
          [
            "@mixmark-io/domino",
            "2.3.0",
            "O6F8Yv5+hw4yegCsSNg52Jc7r3JSL1S5ZnO6uY5AHtEMz0ujWQOwpT43l0TAzW/HoK3HokTsZD32fPqnDl0l7w==",
          ],
          [
            "@nodelib/fs.scandir",
            "2.1.5",
            "vq24Bq3ym5HEQm2NKCr3yXDwjc7vTsEThRDnkp2DK9p1uqLR+DHurm/NOTo0KG7HYHU7eppKZj3MyqYuMBf62g==",
          ],
          [
            "@nodelib/fs.stat",
            "2.0.5",
            "RkhPPp2zrqDAQA/2jNhnztcPAlv64XdhIp7a7454A5ovI7Bukxgt7MX7udwAu3zg1DcpPU0rz3VV1SeaqvY4+A==",
          ],
          [
            "@nodelib/fs.walk",
            "1.2.8",
            "oGB+UxlgWcgQkgwo8GcEGwemoTFt3FIO9ababBmaGwXIoBKZ+GTy0pP185beGg7Llih/NSHSV2XAs1lnznocSg==",
          ],
          [
            "@one-ini/wasm",
            "0.2.1",
            "TUqERXGNTifZ9y2g3wPxQrw3HpHv/02DsW3D90T9x0hhonrL1ZqpSmNrU2XkoIq0fP1N6gZfVQzy2Fw1ZvGBNg==",
          ],
          [
            "balanced-match",
            "4.0.4",
            "BLrgEcRTwX2o6gGxGOCNyMvGSp35YofuYzw9h1IMTRmKqttAZZVU67bdb9Pr2vUHA8+j3i2tJfjO6C6+4myGTA==",
          ],
          [
            "bash-language-server",
            "5.8.1",
            "F3g0hKZhCiKbLUf9wkrST6+ZypsHvJqaJxw/+J7WK2ywhFyc8+7jSHSTU1UDYncZkyWgbKV6+eZy5qWTZtoXww==",
          ],
          [
            "brace-expansion",
            "5.1.6",
            "5lEFQ+l0ycwynRkc7f9Cny32Pe2tmBvE2G7qtlXR+bFo270j9N0v5pUDuJQDzbzFPwVjEEijs70FMeAnv4bsSw==",
          ],
          [
            "braces",
            "3.0.3",
            "yQbXgO/OSZVD2IsiLlro+7Hf6Q18EJrKSEsdoMzKePKXct3gvD8oLcOQdIzGupr5Fj+EDe8gO/lxc1BzfMpxvA==",
          ],
          [
            "commander",
            "14.0.3",
            "H+y0Jo/T1RZ9qPP4Eh1pkcQcLRglraJaSLoyOtHxu6AapkjWVCy2Sit1QQ4x3Dng8qDlSsZEet7g5Pq06MvTgw==",
          ],
          [
            "editorconfig",
            "3.0.2",
            "T0ix8GhtxyKVfUFEcvdNDt3YGqlwkFHbD4/5bgFUDgFmxhI/cSRAeJ87/Sz//Cq8Eam6JX/e23RkoFO71P7aAA==",
          ],
          [
            "fast-glob",
            "3.3.3",
            "7MptL8U0cqcFdzIzwOTHoilX9x5BrNqye7Z/LuC7kCMRio1EMSyqRK3BEAUD7sXRq4iT4AzTVuZdhgQ2TCvYLg==",
          ],
          [
            "fastq",
            "1.20.5",
            "+dv5giXJKX0KDuv811PTv40wzmuwvan6gane0VJdtiThfHRFUzPIKp+Q9e1kT/oanUDCgj7ppIp8X2E2JWt8KQ==",
          ],
          [
            "fill-range",
            "7.1.1",
            "YsGpe3WHLK8ZYi4tWDg2Jy3ebRz2rXowDxnld4bkQB00cc/1Zw9AWnC0i9ztDJitivtQvaI9KaLyKrc+hBW0yg==",
          ],
          [
            "fuzzy-search",
            "3.2.1",
            "vAcPiyomt1ioKAsAL2uxSABHJ4Ju/e4UeDM+g1OlR0vV4YhLGMNsdLNvZTpEDY4JCSt0E4hASCNM5t2ETtsbyg==",
          ],
          [
            "glob-parent",
            "5.1.2",
            "AOIgSQCepiJYwP3ARnGx+5VnTu2HBYdzbGP45eLw1vr3zB3vZLeyed1sC9hnbcOc9/SrMyM5RPQrkGz4aS9Zow==",
          ],
          [
            "is-extglob",
            "2.1.1",
            "SbKbANkN603Vi4jEZv49LeVJMn4yGwsbzZworEoyEiutsN3nJYdbO36zfhGJ6QEDpOZIFkDtnq5JRxmvl3jsoQ==",
          ],
          [
            "is-glob",
            "4.0.3",
            "xelSayHH36ZgE7ZWhli7pW34hNbNl8Ojv5KVmkJD4hBdD3th8Tfk9vYasLM+mXWOZhFkgZfxhLSnrwRr4elSSg==",
          ],
          [
            "is-number",
            "7.0.0",
            "41Cifkg6e8TylSpdtTpeLVMqvSBEVzTttHvERD741+pnZ8ANv0004MRL43QKPDlK9cGvNp6NZWZUBlbGXYxxng==",
          ],
          [
            "merge2",
            "1.4.1",
            "8q7VEgMJW4J8tcfVPy8g09NcQwZdbwFEqhe/WZkoIzjn/3TGDwtOCYtXGxA3O8tPzpczCCDgv+P2P5y00ZJOOg==",
          ],
          [
            "micromatch",
            "4.0.8",
            "PXwfBhYu0hBCPw8Dn0E+WDYb7af3dSLVWKi3HGv84IdF4TyFoC0ysxFd0Goxw7nSv4T/PzEJQxsYsEiFCKo2BA==",
          ],
          [
            "minimatch",
            "10.2.6",
            "vpLQEs+VLCr1nU0BXS07maYoFwlDAH0gngQuuttxIwutDFEMHq2blX+8vpgxDdK3J1PwjCJiep77OitTZ4Ll1A==",
          ],
          [
            "picomatch",
            "2.3.2",
            "V7+vQEJ06Z+c5tSye8S+nHUfI51xoXIXjHQ99cQtKUkQqqO1kO/KCJUfZXuB47h/YBlDhah2H3hdUGXn8ie0oA==",
          ],
          [
            "queue-microtask",
            "1.2.3",
            "NuaNSa6flKT5JaSYQzJok04JzTL1CA6aGhv5rfLW3PgqA+M2ChpZQnAC8h8i4ZFkBS8X5RqkDBHA7r4hej3K9A==",
          ],
          [
            "reusify",
            "1.1.0",
            "g6QUff04oZpHs0eG5p83rFLhHeV00ug/Yf9nZM6fLeUrPguBTkTQOdpAWWspMh55TZfVQDPaN3NQJfbVRAxdIw==",
          ],
          [
            "run-parallel",
            "1.2.0",
            "5l4VyZR86LZ/lDxZTR6jqL8AFE2S0IFLMP26AbjsLVADxHdhB/c0GUsH+y39UfCi3dzz8OlQuPmnaJOMoDHQBA==",
          ],
          [
            "semver",
            "7.8.6",
            "9lpSSU4Mly3mrtruwLs1eLK6+gzbzqeBFwRNjIjE+9LuDpWdYctrQlQ3ej1Ilgi7gknpsTRnPoLP8DpCHqHIJw==",
          ],
          [
            "to-regex-range",
            "5.0.1",
            "65P7iz6X5yEr1cwcgvQxbbIw7Uk3gOy5dIdtZ4rDveLqhrdJP+Li/Hx6tyK0NEb+2GCyneCMJiGqrADCSNk8sQ==",
          ],
          [
            "turndown",
            "7.2.4",
            "I8yFsfRzmzK0WV1pNNOA4A7y4RDfFxPRxb3t+e3ui14qSGOxGtiSP6GjeX+Y6CHb7HYaFj7ECUD7VE5kQMZWGQ==",
          ],
          [
            "vscode-jsonrpc",
            "9.0.2",
            "SbQSV9yRemARxeXw6LU5sS6Zq0e9/DgCCX5yelH263ZQWukbTk8EF8fjTrr1dziasf4GwlJbvTwFnTrnQFWZXQ==",
          ],
          [
            "vscode-languageserver",
            "10.1.1",
            "/cG04Fiq99rEtoDrfPpv0k6NyUFlck5GNtZLQZv1rxkBkc/4FrJNvEKTN5k1Si3O1hRguP++ciYlX9cdjdYxFQ==",
          ],
          [
            "vscode-languageserver-protocol",
            "3.18.3",
            "DF49+WeV5py4zO5hhobp60jjsDSK0lAqA0OuKBLBvp423HPWQcCbhZz3JgyfIewsEz2f8U+X75xNIFHdiXZm2w==",
          ],
          [
            "vscode-languageserver-textdocument",
            "1.0.14",
            "EQyqJMi552E4ZTf46izQ4Fj6XquqxCySR3J5ZSD1SisMf6RfpeOWHxGBE8Gr6V0/3GHIGdAzDn8F8+1nTGCnoQ==",
          ],
          [
            "vscode-languageserver-types",
            "3.18.3",
            "XIlzJ7Qp/jzSI1ds7/FwPAWrPeTZA7pAtlW4hdJ1J6xXWJL6dR9QYnDhJOdLzdKhUQ5Mm6mvUMw+3DcOQQasPw==",
          ],
          [
            "web-tree-sitter",
            "0.27.0",
            "XK08gj6RwTMQatAG7uVRP8MunqotL/XC19vHgkSPKmELgbGPBj4ECvB8haHOUnyj6ls2B8t42UTro14zxGgAHg==",
          ],
          [
            "zod",
            "3.25.76",
            "gzUt/qt81nXsFGKIFcC3YnfEAx5NkunCfnDlvuBSSFS02bcXu4Lmea0AFIUwbLWxWPx3d9p8S5QoaujKcNQxcQ==",
          ],
        ] as const
      ).map(([n, v, s]) => npm(n, v, s)),
  },
  // Only for a machine without Rust. It installs the toolchain below into the tool's own folder.
  rust: {
    version: "1.100.0",
    what: "the Rust compiler",
    bin: "cargo/bin/rustc",
    size: 95_000_000,
    own: { cmd: "rustc", from: "1.70" },
    packs: (a) => [
      {
        url: `https://static.rust-lang.org/rustup/archive/1.29.4/${gnu(a)}-unknown-linux-gnu/rustup-init`,
        sum: pick(
          a,
          "dd881cd289f588cae10e098b675fe77e2dc66cba7246a2ef2381f33a0f363c13",
          "62688ed6e38d7331725d3d7d6029811188350be85d74f07f6edf22929a8a9125",
        ),
        as: "file",
      },
    ],
  },
};

/** What the managed Python starts with. Nothing published after `before` is considered, which pins every package at once. */
export const python = {
  version: "3.14",
  before: "2026-12-20",
  packages: ["numpy", "scipy", "pandas", "matplotlib", "scikit-learn", "pytest"],
  imports: ["numpy", "scipy", "pandas", "matplotlib", "sklearn", "pytest"],
};
