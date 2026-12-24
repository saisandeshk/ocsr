// Assembly in words: what one x86-64 instruction does, said with the operands it has and with the comparison it depends
// on. Reads both ways of writing it, AT&T (gcc, CS:APP) and Intel.
export type AsmOptions = {
  opt?: string;
  std?: string;
  flags?: string;
  syntax?: "att" | "intel";
  /** Keep what the distribution's compiler adds against attacks. */ hardening?: boolean;
};
/** `src`, `col`: where it comes from in the reader's file. `lib`: it comes from a header. `to`: the line of the label it names. `note`: the number a constant stands for. */
export type AsmLine = {
  t: "fn" | "label" | "op" | "data" | "gap";
  op?: string;
  text: string;
  src?: number;
  col?: number;
  lib?: string;
  to?: number;
  note?: string;
};
export type Asm = {
  ok: boolean;
  lang: string;
  arch: "x86-64" | "aarch64";
  syntax: "att" | "intel";
  command: string;
  ms: number;
  lines: AsmLine[];
  /** Functions that come from libraries, left out. */ hidden: number;
  error?: { message: string; line?: number; column?: number };
};
export type Explained = { title: string; text: string; registers: { name: string; role: string }[] };

/* ── Operands ──────────────────────────────────────────────────────────── */
type Operand = {
  kind: "reg" | "imm" | "mem" | "sym";
  text: string;
  /** An address in words: "rdi + rax × 4". */ at: string;
  size: number;
  reg?: string;
  star?: boolean;
  value?: bigint;
  /** Nothing but a name: its address is known when the program is linked. */ name?: string;
};
const wide: Record<string, string> = {};
const bytesOf: Record<string, number> = {};
for (const [r, e, w, b, h] of [
  ["rax", "eax", "ax", "al", "ah"],
  ["rbx", "ebx", "bx", "bl", "bh"],
  ["rcx", "ecx", "cx", "cl", "ch"],
  ["rdx", "edx", "dx", "dl", "dh"],
  ["rsi", "esi", "si", "sil"],
  ["rdi", "edi", "di", "dil"],
  ["rbp", "ebp", "bp", "bpl"],
  ["rsp", "esp", "sp", "spl"],
  ...[8, 9, 10, 11, 12, 13, 14, 15].map((n) => [`r${n}`, `r${n}d`, `r${n}w`, `r${n}b`]),
])
  [
    [r, 8],
    [e, 4],
    [w, 2],
    [b, 1],
    [h, 1],
  ].forEach(([n, s]) => {
    if (n) {
      wide[n as string] = r!;
      bytesOf[n as string] = s as number;
    }
  });
for (let n = 0; n < 32; n++)
  for (const [p, s] of [
    ["x", 16],
    ["y", 32],
    ["z", 64],
  ] as const) {
    wide[`${p}mm${n}`] = `xmm${n}`;
    bytesOf[`${p}mm${n}`] = s;
  }
bytesOf.rip = 8;
wide.rip = "rip";
const nth = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th"];
const passed = ["rdi", "rsi", "rdx", "rcx", "r8", "r9"];
const roles: Record<string, string> = {
  rax: "carries the value a function returns",
  rsp: "points to the top of the stack",
  rbp: "marks this function's part of the stack, or holds a value that survives calls",
  rbx: "keeps its value across calls",
  r10: "free to use, lost in a call",
  r11: "free to use, lost in a call",
  ...Object.fromEntries(["r12", "r13", "r14", "r15"].map((r) => [r, "keeps its value across calls"])),
  ...Object.fromEntries(passed.map((r, i) => [r, `carries the ${nth[i]} argument into a function`])),
  rdx: "carries the 3rd argument into a function; the upper half in multiplication and division",
  ...Object.fromEntries(
    nth.map((n, i) => [
      `xmm${i}`,
      `carries the ${n} floating-point argument${i ? "" : ", and a floating-point result"}`,
    ]),
  ),
};

const num = (v: bigint) => {
  const s = String(v).replace("-", "−");
  return v > 255n || v < -4096n ? `${s} (${hex(v)}${letters(v)})` : s;
};
const hex = (v: bigint) => "0x" + BigInt.asUintN(v < -(1n << 31n) || v > 0xffffffffn ? 64 : 32, v).toString(16);
// A string that fits in a register is written as a number: 7955816 is "hey".
function letters(v: bigint) {
  let s = "";
  for (let n = v; n > 0n; n >>= 8n) {
    const c = Number(n & 255n);
    if (c < 32 || c > 126) return "";
    s += String.fromCharCode(c);
  }
  return s.length > 2 ? `, the text "${s}"` : "";
}
const int = (s: string) => {
  try {
    return s[0] === "-" ? -BigInt(s.slice(1)) : BigInt(s);
  } catch {
    return undefined;
  }
};
const sum = (parts: string[]) =>
  parts.map((p, i) => (p[0] === "-" ? (i ? " − " : "−") + p.slice(1) : (i ? " + " : "") + p)).join("") || "0";
const ptr: Record<string, number> = {
  BYTE: 1,
  WORD: 2,
  DWORD: 4,
  QWORD: 8,
  TBYTE: 10,
  XMMWORD: 16,
  YMMWORD: 32,
  ZMMWORD: 64,
};

function split(args: string) {
  const out: string[] = [];
  let depth = 0;
  let from = 0;
  for (let i = 0; i < args.length; i++) {
    const c = args[i];
    if ("([<{".includes(c)) depth++;
    else if (")]>}".includes(c)) depth--;
    else if (c === "," && depth <= 0) {
      out.push(args.slice(from, i).trim());
      from = i + 1;
    }
  }
  if (args.slice(from).trim()) out.push(args.slice(from).trim());
  return out;
}
function operand(raw: string, intel: boolean): Operand {
  let s = raw.trim();
  let star = false;
  let size = 0;
  if (s[0] === "*") {
    star = true;
    s = s.slice(1);
  }
  const bareReg = s.replace(/^%/, "").toLowerCase();
  if ((intel || s[0] === "%") && bytesOf[bareReg] && !/[:([]/.test(s))
    return { kind: "reg", text: bareReg, at: bareReg, size: bytesOf[bareReg], reg: bareReg, star };
  if (!intel && s[0] === "$") {
    const v = int(s.slice(1));
    return v === undefined
      ? { kind: "sym", text: `the address of ${s.slice(1)}`, at: s.slice(1), size: 8 }
      : { kind: "imm", text: num(v), at: String(v), size: 0, value: v };
  }
  if (intel) {
    const v = /^-?(0x[\da-f]+|\d+)$/i.test(s) ? int(s) : undefined;
    if (v !== undefined) return { kind: "imm", text: num(v), at: String(v), size: 0, value: v };
    const off = /^offset\s+(?:flat:)?\s*(.+)$/i.exec(s);
    if (off) return { kind: "sym", text: `the address of ${off[1]}`, at: off[1], size: 8 };
    const p = /^(\w+) PTR\s+/i.exec(s);
    if (p) {
      size = ptr[p[1].toUpperCase()] || 0;
      s = s.slice(p[0].length);
    }
  }
  const seg = /^%?([fg]s):/.exec(s);
  if (seg) s = s.slice(seg[0].length);
  let parts: string[] = [];
  let relative = false;
  if (intel) {
    const m = /^([^[]*)\[([^\]]*)\](.*)$/.exec(s);
    if (!m && !seg && !size) return { kind: "sym", text: s, at: s, size: 0, star };
    if (m?.[1]) parts.push(m[1]);
    for (const t of (m ? m[2] : s).match(/[+-]?[^+-]+/g) || []) {
      const neg = t[0] === "-";
      const x = t.replace(/^[+-]/, "").trim();
      if (x === "rip") relative = true;
      else parts.push((neg ? "-" : "") + x.replace(/^(\w+)\*(\d)$/, "$1 × $2").replace(/^(\d)\*(\w+)$/, "$2 × $1"));
    }
    // The symbol reads best first: "table + rax × 4".
    parts.sort((a, b) => Number(/^-?\d/.test(a)) - Number(/^-?\d/.test(b)));
  } else {
    const m = /^([^(]*)(?:\(([^)]*)\))?$/.exec(s);
    if (!m || (m[2] === undefined && !seg))
      return { kind: star ? "mem" : "sym", text: star ? `the 8 bytes at ${s}` : s, at: s, size: star ? 8 : 0, star };
    const [base = "", index = "", scale = "1"] = (m[2] || "").split(",").map((x) => x.trim().replace(/^%/, ""));
    const disp = m[1].trim();
    const n = /^-?(0x[\da-f]+|\d+)$/i.test(disp);
    relative = base === "rip";
    if (disp && !n) parts.push(disp);
    if (base && !relative) parts.push(base);
    if (index) parts.push(scale === "1" ? index : `${index} × ${scale}`);
    if (n && int(disp) !== 0n) parts.push(String(int(disp)));
  }
  const at = (seg ? `${seg[1]}:` : "") + sum(parts);
  const name =
    !seg && parts.length === 1 && !/^-?\d/.test(parts[0]) && !wide[parts[0]] && !/ × \d$/.test(parts[0])
      ? parts[0]
      : undefined;
  return { kind: "mem", text: at, at, size, star, name };
}

/* ── Conditions ────────────────────────────────────────────────────────── */
const same: Record<string, string> = {
  z: "e",
  nz: "ne",
  nge: "l",
  ng: "le",
  nle: "g",
  nl: "ge",
  c: "b",
  nae: "b",
  na: "be",
  nbe: "a",
  nc: "ae",
  nb: "ae",
  pe: "p",
  po: "np",
};
/** For each: the comparison, whether it is unsigned, and what it says of a result. */
const conditions: Record<string, [string, boolean, string]> = {
  e: ["=", false, "is 0"],
  ne: ["≠", false, "is not 0"],
  l: ["<", false, "is negative"],
  le: ["≤", false, "is 0 or negative"],
  g: [">", false, "is positive"],
  ge: ["≥", false, "is 0 or positive"],
  b: ["<", true, "carried out of the top bit"],
  be: ["≤", true, "carried out of the top bit, or is 0"],
  a: [">", true, "is not 0 and did not carry"],
  ae: ["≥", true, "did not carry out of the top bit"],
  s: ["", false, "is negative"],
  ns: ["", false, "is not negative"],
  o: ["", false, "overflowed"],
  no: ["", false, "did not overflow"],
  p: ["", false, "has an even number of ones in its low byte"],
  np: ["", false, "has an odd number of ones in its low byte"],
};
const cond = (s: string) => {
  const c = same[s] ?? s;
  return conditions[c] ? c : "";
};
const keepsFlags =
  /^(v?mov|lea|push|pop|j|set|cmov|nop|endbr|v?cvt|v?pxor|v?xorp|xchg|not$|bswap|leave|cltq|cqto|cltd|cdqe|cqo|cdq|v?unpck|v?pshuf|v?add[sp][sd]|v?sub[sp][sd]|v?mul[sp][sd]|v?div[sp][sd]|v?sqrt)/;
/** "rax < rsi", from the instruction that set the flags before line `i`. */
function when(c: string, lines: AsmLine[], i: number, intel: boolean): string {
  const [sign, unsigned, result] = conditions[c];
  let from: Read | null = null;
  for (let j = i - 1; j >= 0 && j > i - 24; j--) {
    const l = lines[j];
    if (l.t === "fn" || l.t === "gap" || (l.t === "label" && !from)) break;
    if (l.t !== "op" || keepsFlags.test(l.op!)) continue;
    if (/^call/.test(l.op!)) break;
    from = read(l, intel);
    break;
  }
  const [a, b] = from?.ops ?? [];
  if (!from || !a) return `the last comparison said ${sign || result}${unsigned ? " (unsigned)" : ""}`;
  if (from.name === "cmp" || (from.name === "sub" && sign))
    return sign
      ? `${short(a)} ${sign} ${short(b)}${unsigned ? " (unsigned)" : ""}`
      : `${short(a)} − ${short(b)} ${result}`;
  if (/^v?u?comis[sd]$/.test(from.name))
    return c === "p"
      ? `${short(a)} or ${short(b)} is not a number (NaN)`
      : c === "np"
        ? "both are numbers, not NaN"
        : `${short(a)} ${sign} ${short(b)}`;
  if (from.name === "test")
    return a.text === b.text
      ? sign === "=" || sign === "≠" || !sign
        ? `${short(a)} ${result}`
        : `${short(a)} ${sign} 0`
      : c === "e"
        ? `${short(a)} & ${short(b)} is 0`
        : c === "ne"
          ? `${short(a)} & ${short(b)} is not 0`
          : `${short(a)} & ${short(b)} ${result}`;
  if (/^bt/.test(from.name)) return c === "b" ? "that bit was 1" : c === "ae" ? "that bit was 0" : result;
  return `the result in ${short(a)} ${result}`;
}
const short = (o?: Operand) =>
  !o ? "?" : o.kind === "mem" ? `[${o.at}]` : o.kind === "imm" ? o.at.replace("-", "−") : o.at;

/* ── Instructions ──────────────────────────────────────────────────────── */
// {a} is what changes, {b} and {c} what it is made from. A second sentence is for when there are three operands.
type Entry = [title: string, text: string, three?: string];
const table: Record<string, Entry> = {
  mov: ["Copy", "Copies {b} to {a}."],
  movabs: ["Copy", "Puts the 8-byte number {b} in {a}."],
  movsx: [
    "Copy and widen, signed",
    "Copies {b} to {a} and fills the new upper bits with its sign, so a negative number stays the same number.",
  ],
  movzx: ["Copy and widen, unsigned", "Copies {b} to {a} and fills the new upper bits with zeros."],
  lea: [
    "Compute an address",
    "Computes {b@} and puts it in {a}. Memory is not read: compilers use this for plain arithmetic too.",
  ],
  push: ["Push", "Lowers rsp by 8 and stores {a} there, on top of the stack."],
  pop: ["Pop", "Takes the 8 bytes on top of the stack into {a} and raises rsp by 8."],
  xchg: ["Exchange", "Exchanges {a} and {b}."],
  leave: ["Leave", "Copies rbp to rsp and pops rbp: gives back this function's part of the stack."],
  add: ["Add", "Adds {b} to {a}."],
  sub: ["Subtract", "Subtracts {b} from {a}."],
  inc: ["Increment", "Adds 1 to {a}."],
  dec: ["Decrement", "Subtracts 1 from {a}."],
  neg: ["Negate", "Changes the sign of {a}."],
  not: ["Bitwise not", "Turns every bit of {a} over."],
  and: ["Bitwise and", "Keeps only the bits of {a} that are also 1 in {b}."],
  or: ["Bitwise or", "Sets the bits of {a} that are 1 in {b}."],
  xor: ["Bitwise exclusive or", "Turns over the bits of {a} that are 1 in {b}."],
  adc: ["Add with carry", "Adds {b} and the carry of the addition before to {a}. For numbers wider than a register."],
  sbb: ["Subtract with borrow", "Subtracts {b} and the borrow of the subtraction before from {a}."],
  imul: ["Multiply, signed", "Multiplies {a} by {b}.", "Multiplies {b} by {c} and puts the product in {a}."],
  mul: [
    "Multiply, unsigned",
    "Multiplies rax by {a}. The product takes two registers: rdx has the upper half, rax the lower.",
  ],
  idiv: ["Divide, signed", "Divides rdx:rax by {a}. The quotient goes to rax, the remainder to rdx."],
  div: ["Divide, unsigned", "Divides rdx:rax by {a}. The quotient goes to rax, the remainder to rdx."],
  shl: ["Shift left", "Moves the bits of {a} left by {b}: each place multiplies by 2."],
  sar: [
    "Shift right, signed",
    "Moves the bits of {a} right by {b} and keeps the sign: each place divides by 2, rounding down.",
  ],
  shr: ["Shift right, unsigned", "Moves the bits of {a} right by {b} and fills with zeros: each place divides by 2."],
  rol: ["Rotate left", "Moves the bits of {a} left by {b}. What leaves on the left comes back on the right."],
  ror: ["Rotate right", "Moves the bits of {a} right by {b}. What leaves on the right comes back on the left."],
  shld: [
    "Double shift left",
    "Moves {a} left by {c} and fills with the upper bits of {b}.",
    "Moves {a} left by {c} and fills with the upper bits of {b}.",
  ],
  shrd: [
    "Double shift right",
    "Moves {a} right by {c} and fills with the lower bits of {b}.",
    "Moves {a} right by {c} and fills with the lower bits of {b}.",
  ],
  cdqe: ["Widen eax", "Widens eax to rax, keeping its sign."],
  cwde: ["Widen ax", "Widens ax to eax, keeping its sign."],
  cbw: ["Widen al", "Widens al to ax, keeping its sign."],
  cqo: [
    "Widen rax for a division",
    "Fills rdx with the sign of rax, so rdx:rax is the same number in 16 bytes. Division wants it so.",
  ],
  cdq: [
    "Widen eax for a division",
    "Fills edx with the sign of eax, so edx:eax is the same number in 8 bytes. Division wants it so.",
  ],
  cwd: ["Widen ax for a division", "Fills dx with the sign of ax."],
  cmp: ["Compare", "Compares {a} with {b}. The next instructions act on the answer."],
  test: ["Test bits", "Looks at the bits that are 1 in both {a} and {b}. The next instructions act on the answer."],
  jmp: ["Jump", "Continues at {a}."],
  call: ["Call", "Pushes the address of the next instruction on the stack and continues at {a}."],
  ret: ["Return", "Takes the return address from the stack and continues there."],
  nop: [
    "Nothing",
    "Does nothing. It fills space so that what follows begins at an address the processor reads quickly.",
  ],
  endbr64: [
    "Landing pad",
    "Marks a place an indirect jump may arrive at. Does nothing else; it protects against attacks.",
  ],
  ud2: ["Trap", "Stops the program with an illegal instruction. Compilers put it where execution must never arrive."],
  int3: ["Breakpoint", "Stops for a debugger."],
  hlt: ["Halt", "Stops the processor until something happens. A program may not do this and is stopped."],
  syscall: [
    "System call",
    "Asks the kernel for the service whose number is in rax. Arguments are in rdi, rsi, rdx, r10, r8, r9; the answer comes back in rax.",
  ],
  bt: ["Test one bit", "Copies bit {b} of {a} to the carry flag."],
  bts: ["Set one bit", "Copies bit {b} of {a} to the carry flag, then makes it 1."],
  btr: ["Clear one bit", "Copies bit {b} of {a} to the carry flag, then makes it 0."],
  btc: ["Turn one bit over", "Copies bit {b} of {a} to the carry flag, then turns it over."],
  bsf: ["Find the lowest 1", "Puts the place of the lowest 1 bit of {b} in {a}."],
  bsr: ["Find the highest 1", "Puts the place of the highest 1 bit of {b} in {a}."],
  tzcnt: ["Count zeros below", "Counts the 0 bits below the lowest 1 of {b} into {a}."],
  lzcnt: ["Count zeros above", "Counts the 0 bits above the highest 1 of {b} into {a}."],
  popcnt: ["Count ones", "Counts the 1 bits of {b} into {a}."],
  bswap: ["Reverse the bytes", "Reverses the order of the bytes of {a}: little-endian to big-endian and back."],
  andn: [
    "And not",
    "Keeps the bits of {c} that are 0 in {b}, in {a}.",
    "Keeps the bits of {c} that are 0 in {b}, and puts them in {a}.",
  ],
  blsr: ["Clear the lowest 1", "Copies {b} to {a} without its lowest 1 bit."],
  blsi: ["Keep the lowest 1", "Puts only the lowest 1 bit of {b} in {a}."],
  sarx: ["Shift right, signed", "", "Shifts {b} right by {c}, keeping the sign, into {a}."],
  shrx: ["Shift right, unsigned", "", "Shifts {b} right by {c} into {a}."],
  shlx: ["Shift left", "", "Shifts {b} left by {c} into {a}."],
  rorx: ["Rotate right", "", "Rotates {b} right by {c} into {a}."],
  cmpxchg: [
    "Compare and exchange",
    "If {a} equals rax, stores {b} there; if not, loads it into rax. Locks are built from this.",
  ],
  xadd: ["Exchange and add", "Adds {b} to {a}, and puts the old value in {b}."],
  mfence: ["Memory fence", "Waits until every read and write before it can be seen by the other processors."],
  lfence: ["Load fence", "Waits until every read before it is done."],
  sfence: ["Store fence", "Waits until every write before it can be seen by the other processors."],
  pause: ["Pause", "Tells the processor that this loop is waiting for another thread."],
  cpuid: ["Identify the processor", "Puts facts about the processor in eax, ebx, ecx and edx."],
  rdtsc: ["Read the clock", "Puts the processor's cycle counter in edx:eax."],
  movs: ["Copy a piece of memory", "Copies {n} from the address in rsi to the address in rdi, and moves both on."],
  stos: ["Fill a piece of memory", "Stores rax at the address in rdi, {n}, and moves rdi on."],
  scas: ["Search memory", "Compares al with the byte at rdi and moves rdi on."],
  cmps: ["Compare memory", "Compares the bytes at rsi and rdi and moves both on."],
  movd: ["Copy between register kinds", "Copies {b} to {a}, between the ordinary registers and the vector registers."],
  movq: ["Copy 8 bytes", "Copies {b} to {a}."],
  movss: ["Copy one float", "Copies {b} to {a}: one float."],
  movsd: ["Copy one double", "Copies {b} to {a}: one double."],
  movaps: ["Copy a vector", "Copies all of {b} to {a}. The address must be a multiple of the size."],
  movups: ["Copy a vector", "Copies all of {b} to {a}. Any address will do."],
  movhps: ["Copy the upper half", "Copies 8 bytes from {b} to {a}, the upper half of the vector register."],
  movlps: ["Copy the lower half", "Copies 8 bytes from {b} to {a}, the lower half of the vector register."],
  movhlps: ["Upper half to lower half", "Copies the upper half of {b} to the lower half of {a}."],
  movlhps: ["Lower half to upper half", "Copies the lower half of {b} to the upper half of {a}."],
  movmskps: ["Collect the signs", "Puts the sign bit of each float in {b} in {a}."],
  movmskpd: ["Collect the signs", "Puts the sign bit of each double in {b} in {a}."],
  pmovmskb: ["Collect the top bits", "Puts the top bit of each byte of {b} in {a}: one bit for each byte."],
  ucomiss: ["Compare floats", "Compares {a} with {b} for the instructions that follow."],
  ucomisd: ["Compare doubles", "Compares {a} with {b} for the instructions that follow."],
  comiss: ["Compare floats", "Compares {a} with {b} for the instructions that follow."],
  comisd: ["Compare doubles", "Compares {a} with {b} for the instructions that follow."],
  cvtsi2sd: ["Integer to double", "Converts the integer in {b} to a double in {a}."],
  cvtsi2ss: ["Integer to float", "Converts the integer in {b} to a float in {a}."],
  cvttsd2si: [
    "Double to integer",
    "Converts the double in {b} to an integer in {a} and drops the fraction, as a cast in C does.",
  ],
  cvttss2si: [
    "Float to integer",
    "Converts the float in {b} to an integer in {a} and drops the fraction, as a cast in C does.",
  ],
  cvtsd2si: ["Double to integer", "Converts the double in {b} to the nearest integer in {a}."],
  cvtss2si: ["Float to integer", "Converts the float in {b} to the nearest integer in {a}."],
  cvtss2sd: ["Float to double", "Converts the float in {b} to a double in {a}."],
  cvtsd2ss: ["Double to float", "Converts the double in {b} to a float in {a}, rounding it."],
  cvtdq2pd: ["Integers to doubles", "Converts 4-byte integers in {b} to doubles in {a}."],
  cvtdq2ps: ["Integers to floats", "Converts 4-byte integers in {b} to floats in {a}."],
  cvtps2pd: ["Floats to doubles", "Converts floats in {b} to doubles in {a}."],
  cvtpd2ps: ["Doubles to floats", "Converts doubles in {b} to floats in {a}."],
  cvttps2dq: ["Floats to integers", "Converts floats in {b} to 4-byte integers in {a} and drops the fractions."],
  cvttpd2dq: ["Doubles to integers", "Converts doubles in {b} to 4-byte integers in {a} and drops the fractions."],
  pshufd: ["Rearrange four integers", "", "Puts the 4-byte pieces of {b} into {a} in the order that {c} gives."],
  shufps: ["Rearrange floats", "", "Picks floats from {a} and {b} in the order that {c} gives, into {a}."],
  shufpd: ["Rearrange doubles", "", "Picks doubles from {a} and {b} as {c} says, into {a}."],
  pshufb: ["Rearrange bytes", "Puts the bytes of {a} in the order that {b} gives."],
  palignr: ["Cut from two vectors", "", "Joins {a} and {b}, moves them right by {c} bytes, and keeps 16."],
  psrldq: [
    "Shift a vector right",
    "Moves all of {a} right by {b} bytes.",
    "Moves all of {b} right by {c} bytes, into {a}.",
  ],
  pslldq: [
    "Shift a vector left",
    "Moves all of {a} left by {b} bytes.",
    "Moves all of {b} left by {c} bytes, into {a}.",
  ],
  pmaddwd: ["Multiply and add pairs", "Multiplies the 2-byte integers of {a} and {b} and adds neighboring products."],
  vzeroupper: [
    "Clear upper halves",
    "Clears the upper halves of all vector registers, so that older instructions stay fast.",
  ],
  fld: ["Load a long double", "Pushes {a} on the floating-point stack."],
  fstp: ["Store a long double", "Pops the top of the floating-point stack into {a}."],
  cld: ["Clear the direction", "Makes the string instructions go up through memory."],
  std: ["Set the direction", "Makes the string instructions go down through memory."],
  prefetcht0: ["Prefetch", "Asks for the memory at {a@} to be brought into the cache, for later."],
};
const alias: Record<string, string> = {
  sal: "shl",
  movsxd: "movsx",
  movapd: "movaps",
  movdqa: "movaps",
  movupd: "movups",
  movdqu: "movups",
  movhpd: "movhps",
  movlpd: "movlps",
  movslq: "movsx",
  cltq: "cdqe",
  cwtl: "cwde",
  cbtw: "cbw",
  cqto: "cqo",
  cltd: "cdq",
  cwtd: "cwd",
  ud2a: "ud2",
  int: "int3",
  fldt: "fld",
  fstpt: "fstp",
  vmovdqu8: "movups",
  vmovdqa64: "movaps",
  vmovdqu64: "movups",
  vmovdqa32: "movaps",
};
const number: Record<string, [string, string, string]> = {
  add: ["Add", "Adds {b} to {a}", "Adds {b} and {c} into {a}"],
  sub: ["Subtract", "Subtracts {b} from {a}", "Subtracts {c} from {b} into {a}"],
  mul: ["Multiply", "Multiplies {a} by {b}", "Multiplies {b} by {c} into {a}"],
  div: ["Divide", "Divides {a} by {b}", "Divides {b} by {c} into {a}"],
  sqrt: ["Square root", "Puts the square root of {b} in {a}", "Puts the square root of {c} in {a}"],
  min: ["Smaller of two", "Keeps the smaller of {a} and {b} in {a}", "Puts the smaller of {b} and {c} in {a}"],
  max: ["Larger of two", "Keeps the larger of {a} and {b} in {a}", "Puts the larger of {b} and {c} in {a}"],
  and: [
    "Bitwise and",
    "Keeps only the bits of {a} that are also 1 in {b}",
    "Keeps the bits that are 1 in {b} and in {c}, in {a}",
  ],
  andn: [
    "And not",
    "Keeps the bits of {b} that are 0 in {a}, in {a}",
    "Keeps the bits of {c} that are 0 in {b}, in {a}",
  ],
  or: ["Bitwise or", "Sets the bits of {a} that are 1 in {b}", "Joins the 1 bits of {b} and {c} in {a}"],
  xor: [
    "Bitwise exclusive or",
    "Turns over the bits of {a} that are 1 in {b}",
    "Puts the bits in which {b} and {c} differ in {a}",
  ],
  hadd: [
    "Add neighbors",
    "Adds neighboring numbers within {a} and within {b}, into {a}",
    "Adds neighboring numbers within {b} and within {c}, into {a}",
  ],
  unpckl: [
    "Interleave the lower halves",
    "Takes turns between the lower halves of {a} and {b}, into {a}",
    "Takes turns between the lower halves of {b} and {c}, into {a}",
  ],
  unpckh: [
    "Interleave the upper halves",
    "Takes turns between the upper halves of {a} and {b}, into {a}",
    "Takes turns between the upper halves of {b} and {c}, into {a}",
  ],
};
const whole: Record<string, [string, string, string]> = {
  ...number,
  mull: number.mul,
  mulu: [
    "Multiply, unsigned",
    "Multiplies the lower halves of {a} and {b}",
    "Multiplies the lower halves of {b} and {c} into {a}",
  ],
  mulh: [
    "Multiply, upper half",
    "Multiplies {a} by {b} and keeps the upper halves",
    "Multiplies {b} by {c} and keeps the upper halves in {a}",
  ],
  cmpeq: [
    "Compare for equality",
    "Makes each number of {a} all ones where it equals the one in {b}, all zeros elsewhere",
    "Fills {a} with ones where {b} equals {c}, with zeros elsewhere",
  ],
  cmpgt: [
    "Compare for larger",
    "Makes each number of {a} all ones where it is larger than the one in {b}, all zeros elsewhere",
    "Fills {a} with ones where {b} is larger than {c}, with zeros elsewhere",
  ],
  mins: number.min,
  maxs: number.max,
  minu: number.min,
  maxu: number.max,
  sll: [
    "Shift left",
    "Moves the bits of each number in {a} left by {b}",
    "Moves the bits of each number in {b} left by {c}, into {a}",
  ],
  srl: [
    "Shift right, unsigned",
    "Moves the bits of each number in {a} right by {b}",
    "Moves the bits of each number in {b} right by {c}, into {a}",
  ],
  sra: [
    "Shift right, signed",
    "Moves the bits of each number in {a} right by {b}, keeping the signs",
    "Moves the bits of each number in {b} right by {c}, keeping the signs, into {a}",
  ],
};
const parts: Record<string, [string, number]> = {
  b: ["bytes", 1],
  w: ["2-byte integers", 2],
  d: ["4-byte integers", 4],
  q: ["8-byte integers", 8],
  ps: ["floats", 4],
  pd: ["doubles", 8],
};

type Read = {
  name: string;
  ops: Operand[];
  size: number;
  from: number;
  cond?: string;
  kind?: "j" | "set" | "cmov";
  rep?: string;
};
const known = (n: string) => !!(table[n] || alias[n]);
const suffix: Record<string, number> = { b: 1, w: 2, l: 4, q: 8 };
/** The instruction by its Intel name, operands with the one that changes first, and how many bytes it works on. */
function read(l: AsmLine, intel: boolean): Read {
  let [first, name] = l.op!.toLowerCase().split(" ");
  let rep: string | undefined;
  if (name) rep = first;
  else name = first;
  const ops = split(l.text).map((a) => operand(a, intel));
  if (!intel) ops.reverse();
  let size = 0;
  let from = 0;
  const r = (n: string, more: Partial<Read> = {}): Read => {
    const reg = ops.find((o) => o.kind === "reg")?.size || 0;
    const main = size || ops[0]?.size || reg;
    for (const [i, o] of ops.entries()) if (o.kind === "mem" && !o.size) o.size = (i && from) || main || reg;
    return { name: n, ops, size: main, from: from || main, rep, ...more };
  };
  for (const [p, kind] of [
    ["cmov", "cmov"],
    ["set", "set"],
    ["j", "j"],
  ] as const)
    if (name.startsWith(p) && !known(name)) {
      const rest = name.slice(p.length);
      const c = cond(rest) || (kind === "cmov" && suffix[rest.at(-1)!] ? cond(rest.slice(0, -1)) : "");
      if (c) return r(name, { cond: c, kind });
    }
  const wideMove = !intel && /^mov([sz])([bwl])([wlq])$/.exec(name);
  if (wideMove) {
    from = suffix[wideMove[2]];
    size = suffix[wideMove[3]];
    return r(wideMove[1] === "s" ? "movsx" : "movzx");
  }
  if (/^(movs|stos|scas|cmps)[bwldq]$/.test(name) && (rep || !ops.length)) {
    size = { ...suffix, d: 4 }[name.at(-1)!]!;
    return r(name.slice(0, 4));
  }
  if (intel && /^movsx|^movzx/.test(name)) {
    from = ops[1]?.size || 4;
    size = ops[0]?.size;
    return r(name.slice(0, 5));
  }
  const vector = name[0] === "v" && !known(name) ? name.slice(1) : name;
  const plain = known(vector)
    ? vector
    : !intel && suffix[vector.at(-1)!] && known(vector.slice(0, -1))
      ? ((size = suffix[vector.at(-1)!]), vector.slice(0, -1))
      : vector;
  if (plain === "movq" && !ops.some((o) => /mm/.test(o.reg || ""))) {
    size = 8;
    return r("mov");
  }
  if (/^movss|2ss$|comiss|^cvtt?ss2/.test(plain) && plain !== "cvtsi2ss") from = 4;
  else if (/^movsd|comisd|^cvtt?sd2/.test(plain)) from = 8;
  else if (/^cvtsi2/.test(plain)) {
    from = size || 4;
    size = 0;
  }
  return r(alias[plain] ?? plain);
}
const many = (n: number) => (n === 1 ? "the byte" : `the ${n} bytes`);
const say = (o: Operand | undefined, size: number) =>
  !o ? "" : o.kind === "mem" ? `${size ? many(size) : "the memory"} at ${o.at}` : o.text;

/** What the instruction on line `i` does. */
export function explain(lines: AsmLine[], i: number, syntax: "att" | "intel" = "att"): Explained | null {
  const l = lines[i];
  if (l?.t !== "op") return null;
  const intel = syntax === "intel";
  const r = read(l, intel);
  const [a, b, c] = r.ops;
  const constant = l.to !== undefined ? lines[l.to]?.note : undefined;
  const registers = [
    ...new Set((l.text.toLowerCase().match(/[a-z]+\d*[dwb]?/g) || []).filter((n) => wide[n] && wide[n] !== "rip")),
  ]
    .slice(0, 4)
    .map((name) => ({
      name,
      role:
        (name !== wide[name] && bytesOf[name] < 8
          ? `the ${{ 4: "lower half", 2: "lowest 2 bytes", 1: /h$/.test(name) ? "second byte" : "lowest byte" }[bytesOf[name]]} of ${wide[name]}`
          : "") ||
        roles[wide[name]] ||
        "free to use, lost in a call",
    }));
  const done = (title: string, text: string): Explained => ({
    title,
    text: (/^lock/.test(r.rep || "")
      ? text.replace(/\.$/, ", as one step that no other processor can come between.")
      : text
    ).replace(/^./, (x) => x.toUpperCase()),
    registers,
  });
  const fill = (t: string) =>
    t.replace(/\{([abcn])(@?)\}/g, (_, k, at) => {
      if (k === "n") return r.size === 1 ? "one byte" : `${r.size} bytes`;
      const o = { a, b, c }[k as "a"];
      return !o
        ? "it"
        : at
          ? o.name
            ? `the address of ${o.name}`
            : o.at
          : o.name && constant
            ? `${constant} (kept at ${o.name})`
            : say(o, k === "a" ? o.size || r.size : r.from || o.size);
    });

  const listed = /@GOTPCREL/.test(l.text)
    ? l.text
        .replace(/@GOTPCREL.*$/, "")
        .replace(/^\*/, "")
        .replace(/^\w+ PTR \[(?:rip\+)?/, "")
    : "";
  if (listed && r.name === "call")
    return done("Call", `Calls ${listed}, whose address is in a table that is filled in when the program starts.`);
  if (listed && r.name === "mov")
    return done(
      "Get an address",
      `Puts the address of ${listed} in ${a.text}. It comes from a table that is filled in when the program starts.`,
    );
  const goal =
    a && (a.star ? `the address in ${a.kind === "mem" ? `memory at ${a.at}` : a.at}` : l.text.replace(/^notrack /, ""));
  const back = l.to !== undefined && l.to < i;
  if (r.kind === "j")
    return done(
      "Jump if",
      `${back ? "Goes back" : "Jumps"} to ${goal} when ${when(r.cond!, lines, i, intel)}. Otherwise goes on with the next line.${back ? " This makes a loop." : ""}`,
    );
  if (r.kind === "set")
    return done("Set a byte if", `Puts 1 in ${say(a, 1)} when ${when(r.cond!, lines, i, intel)}, and 0 otherwise.`);
  if (r.kind === "cmov")
    return done(
      "Copy if",
      `Copies ${say(b, r.size)} to ${say(a, r.size)} when ${when(r.cond!, lines, i, intel)}. A choice without a jump.`,
    );
  const next = lines.slice(i + 1, i + 5).find((x) => x.t !== "op" || /^call/.test(x.op!));
  switch (r.name) {
    case "jmp":
      return done(
        "Jump",
        `${back ? "Goes back to" : "Continues at"} ${goal}, always.${a?.star ? " This is how a switch picks its case from a table." : ""}`,
      );
    case "call":
      return done(
        "Call",
        a?.star
          ? `Calls the function whose address is in ${a.kind === "mem" ? `memory at ${a.at}` : a.at}: a call through a pointer.`
          : `Calls ${goal}. The address of the next instruction goes on the stack, for the way back.`,
      );
    case "lea":
      if (b?.name) return done("Get an address", `Puts the address of ${b.name} in ${a.text}.`);
      break;
    case "xor":
    case "sub":
    case "pxor":
    case "xorps":
    case "xorpd":
      if (a && a.text === b?.text && (r.ops.length === 2 || b.text === c?.text) && a.kind === "reg")
        return done("Set to zero", `Makes ${a.text} 0. The shortest way to write it.`);
      break;
    case "test":
      if (a?.text === b?.text)
        return done(
          "Compare with zero",
          `Looks whether ${say(a, r.size)} is zero, negative or positive. The next instructions act on the answer.`,
        );
      break;
    case "nop":
    case "endbr64":
      return done(table[r.name][0], table[r.name][1]);
    case "ret":
      return done("Return", "Takes the return address from the stack and continues there. A result is in rax or xmm0.");
    case "mov":
      if (a?.reg && a.reg === b?.reg && a.size === 4)
        return done(
          "Clear the upper half",
          `Copies ${a.reg} onto itself. Writing 4 bytes of a register clears the 4 above them, so ${wide[a.reg]} is now the same number in 8 bytes.`,
        );
      if (a?.reg === "rbp" && b?.reg === "rsp")
        return done("Mark the frame", "Copies rsp to rbp: from here on rbp marks this function's part of the stack.");
      if (a?.reg === "eax" && b?.value === 0n && next?.op && /printf|scanf/.test(next.text))
        return done(
          "Copy",
          `Puts 0 in eax: tells ${next.text} that no floating-point arguments follow. Functions with "…" in their parameters want to know.`,
        );
      if (b?.kind === "imm" || b?.kind === "sym") return done("Copy", `Puts ${b.text} in ${say(a, r.size)}.`);
      break;
  }
  if ((r.name === "sub" || r.name === "add") && wide[a?.reg || ""] === "rsp" && b?.value !== undefined) {
    const n = b.value < 0n ? -b.value : b.value;
    const down = (r.name === "sub") === b.value > 0n;
    return down
      ? done("Make room", `Lowers rsp by ${n}: room for ${n} bytes on the stack.`)
      : done("Give back room", `Raises rsp by ${n}: gives ${n} bytes of the stack back.`);
  }
  if (r.name === "shl" || r.name === "sar" || r.name === "shr") {
    if (r.ops.length === 1)
      return done(
        table[r.name][0],
        `Moves the bits of ${say(a, r.size)} ${r.name === "shl" ? "left" : "right"} by 1: ${r.name === "shl" ? "doubles" : "halves"} it.`,
      );
  }
  if (r.name === "imul" && r.ops.length === 1) return done("Multiply, signed", fill(table.mul[1]));
  const e = table[r.name];
  if (e) {
    const t = fill(r.ops.length > 2 && e[2] ? e[2] : e[1] || e[2]!);
    return done(
      e[0],
      /^rep/.test(r.rep || "") && /^(movs|stos|scas|cmps)$/.test(r.name)
        ? t.replace(
            /\.$/,
            r.rep === "rep"
              ? ". Repeats this rcx times."
              : ". Repeats this at most rcx times, until the answer is known.",
          )
        : t,
    );
  }
  const n = r.name.replace(/^v/, "");
  const f = /^(\w+?)(ss|sd|ps|pd)$/.exec(n);
  const three = r.ops.length > 2 ? 2 : 1;
  const wideReg = r.ops.find((o) => /mm/.test(o.reg || ""))?.size || 16;
  if (f && number[f[1]]) {
    const [t, ...s] = number[f[1]];
    if (f[2][0] === "s") {
      r.from = f[2] === "ss" ? 4 : 8;
      return done(t, `${fill(s[three - 1])}: one ${f[2] === "ss" ? "float" : "double"}.`);
    }
    r.from = wideReg;
    const [what, each] = parts[f[2]];
    return done(t, `${fill(s[three - 1])}: ${wideReg / each} ${what} at once.`);
  }
  if (n[0] === "p") {
    const unit = ["bw", "wd", "qdq", "dq", "b", "w", "d", "q", ""].find(
      (u) => n.endsWith(u) && whole[n.slice(1, n.length - u.length)],
    );
    if (unit !== undefined) {
      const at = whole[n.slice(1, n.length - unit.length)];
      r.from = wideReg;
      const u = parts[unit];
      return done(at[0], `${fill(at[three])}${u ? `: ${wideReg / u[1]} ${u[0]} at once` : ""}.`);
    }
  }
  return { title: l.op!, text: "ocsr has no words for this one.", registers };
}
