// What the psql client does around PostgreSQL: split a script into statements, print a result as an aligned table,
// show where in a statement an error is, and answer the backslash commands. After the owner's course site, whose
// lessons show exactly this output. New here: tables that fit the window they are printed in.

const DIM = "\x1b[2m";
const BOLD = "\x1b[1m";
const RED = "\x1b[31m";
const YELLOW = "\x1b[33m";
const OFF = "\x1b[0m";
// int8, int2, int4, oid, float4, float8, money, numeric, xid, cid, xid8: aligned to the right
const numeric = new Set([20, 21, 23, 26, 700, 701, 790, 1700, 28, 29, 5069]);
const wide =
  /[\u1100-\u115f\u2e80-\u303e\u3041-\u33ff\u3400-\u4dbf\u4e00-\u9fff\ua000-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe6f\uff00-\uff60\uffe0-\uffe6]|\p{Extended_Pictographic}/u;
const width = (s: string) => {
  if (/^[\x20-\x7e]*$/.test(s)) return s.length;
  let n = 0;
  for (const c of s) n += /\p{M}|\u200d|\ufe0f/u.test(c) ? 0 : wide.test(c) ? 2 : 1;
  return n;
};
const cut = (s: string, w: number) => {
  if (width(s) <= w) return s;
  let out = "";
  let n = 0;
  for (const c of s) {
    n += width(c);
    if (n > w - 1) break;
    out += c;
  }
  return out + "…";
};
const ROWS = 2000;

export type Field = { name: string; dataTypeID: number };
export type Result = { fields: Field[]; rows: (string | null)[][] };
export type Settings = { nil?: string; expanded: boolean; timing: boolean; cols: number };
const footer = (n: number) => `${DIM}(${n} row${n === 1 ? "" : "s"})${OFF}\n\n`;

export function table({ fields, rows }: Result, s: Settings, o: { title?: string; foot?: boolean } = {}): string {
  const shown = rows.slice(0, ROWS);
  const nil = s.nil ?? "null";
  const cells = shown.map((r) => r.map((v) => (v === null ? [nil] : v.replaceAll("\t", "    ").split("\n"))));
  const natural = fields.map((f, i) => Math.max(width(f.name), ...cells.map((r) => Math.max(...r[i].map(width)))));
  // Too wide for the window: shorten the widest columns, as long as each keeps something worth reading.
  const room = s.cols - fields.length * 3 + 1;
  const w = [...natural];
  for (let over = w.reduce((a, b) => a + b, 0) - room; over > 0 && fields.length > 1;) {
    const most = Math.max(...w);
    const next = Math.max(...w.filter((x) => x < most), 12);
    const at = w.flatMap((x, i) => (x === most ? [i] : []));
    if (most <= 12) return expanded({ fields, rows }, s) + (o.foot === false ? "" : footer(rows.length));
    const by = Math.min(most - next || 1, Math.ceil(over / at.length));
    for (const i of at) {
      w[i] -= by;
      over -= by;
    }
  }
  const bar = `${DIM}|${OFF}`;
  const last = fields.length - 1;
  const out: string[] = [];
  if (o.title) out.push(" ".repeat(Math.max(0, (w.reduce((a, b) => a + b + 3, -1) - width(o.title)) >> 1)) + o.title);
  out.push(
    fields
      .map((f, i) => {
        const t = cut(f.name, w[i]);
        const pad = w[i] - width(t);
        const left = pad >> 1;
        return ` ${" ".repeat(left)}${BOLD}${t}${OFF}${" ".repeat(pad - left)} `;
      })
      .join(bar),
  );
  out.push(DIM + w.map((n) => "-".repeat(n + 2)).join("+") + OFF);
  cells.forEach((r, k) => {
    for (let l = 0; l < Math.max(1, ...r.map((c) => c.length)); l++)
      out.push(
        r
          .map((c, i) => {
            const none = shown[k][i] === null;
            const t = cut(c[l] ?? "", w[i]);
            const pad = " ".repeat(Math.max(0, w[i] - width(t)));
            const more = c[l + 1] !== undefined;
            const text = none ? DIM + t + OFF : t;
            return ` ${numeric.has(fields[i].dataTypeID) ? pad + text : i === last && !more ? text : text + pad}${more ? `${DIM}+${OFF}` : i === last ? "" : " "}`;
          })
          .join(bar),
      );
  });
  if (rows.length > shown.length)
    out.push(`${DIM}⋯ ${(rows.length - shown.length).toLocaleString("en")} more rows are not shown${OFF}`);
  const short = w.some((n, i) => n < natural[i]);
  return (
    out.join("\n") +
    "\n" +
    (o.foot === false
      ? ""
      : footer(rows.length).replace(
          "\n\n",
          short ? `${DIM} Long values are cut to fit. \\x shows them whole.${OFF}\n\n` : "\n\n",
        ))
  );
}
export function expanded({ fields, rows }: Result, s: Settings): string {
  if (!rows.length) return "";
  const w = Math.max(...fields.map((f) => width(f.name)));
  const nil = s.nil ?? "null";
  const bar = Math.min(s.cols - 1, Math.max(w + 24, 40));
  return (
    rows
      .slice(0, ROWS)
      .map((r, n) =>
        [
          `${DIM}-[ RECORD ${n + 1} ]${"-".repeat(Math.max(0, bar - 13 - String(n + 1).length))}${OFF}`,
          ...fields.map(
            (f, i) =>
              `${f.name}${" ".repeat(w - width(f.name))} ${DIM}|${OFF} ${r[i] === null ? DIM + nil + OFF : r[i].replaceAll("\n", `\n${" ".repeat(w)} ${DIM}|${OFF} `)}`,
          ),
        ].join("\n"),
      )
      .join("\n") + "\n\n"
  );
}

export type Statement = { text: string; at: number; meta?: undefined } | { meta: string; at: number; text?: undefined };
/** Statements as psql sends them: a semicolon ends one, unless it is quoted, in a comment or in parentheses. A line that starts with a backslash, between statements, is a command for psql. */
export function split(sql: string): Statement[] {
  const out: Statement[] = [];
  const n = sql.length;
  let i = 0;
  let start = 0;
  let depth = 0;
  let started = false;
  let atomic = 0;
  const push = (end: number) => {
    if (started) {
      const raw = sql.slice(start, end);
      out.push({ text: raw.trim(), at: start + raw.length - raw.trimStart().length });
    }
    start = end;
    started = false;
    depth = 0;
    atomic = 0;
  };
  while (i < n) {
    const c = sql[i];
    const two = sql.slice(i, i + 2);
    if (two === "--") {
      while (i < n && sql[i] !== "\n") i++;
      if (!started) start = i;
      continue;
    }
    if (two === "/*") {
      let nest = 1;
      i += 2;
      while (i < n && nest) {
        const t = sql.slice(i, i + 2);
        if (t === "/*") {
          nest++;
          i += 2;
        } else if (t === "*/") {
          nest--;
          i += 2;
        } else i++;
      }
      if (!started) start = i;
      continue;
    }
    if (c === "\\" && !started) {
      let end = sql.indexOf("\n", i);
      if (end < 0) end = n;
      out.push({
        meta: sql
          .slice(i, end)
          .replace(/\s--.*$/, "")
          .trim(),
        at: i,
      });
      i = start = end;
      continue;
    }
    if (c === "'") {
      const escapes = /(^|[^\w])[eE]$/.test(sql.slice(Math.max(0, i - 2), i));
      started = true;
      i++;
      while (i < n) {
        if (escapes && sql[i] === "\\") {
          i += 2;
          continue;
        }
        if (sql[i] === "'") {
          if (sql[i + 1] === "'") {
            i += 2;
            continue;
          }
          break;
        }
        i++;
      }
      i++;
      continue;
    }
    if (c === '"') {
      started = true;
      i++;
      while (i < n && sql[i] !== '"') i++;
      i++;
      continue;
    }
    if (c === "$" && !/\w/.test(sql[i - 1] || "")) {
      const m = /^\$(?:[A-Za-z_]\w*)?\$/.exec(sql.slice(i, i + 70));
      if (m) {
        started = true;
        const end = sql.indexOf(m[0], i + m[0].length);
        i = end < 0 ? n : end + m[0].length;
        continue;
      }
    }
    // A function whose body is written between BEGIN ATOMIC and END has semicolons of its own.
    if (/[a-z]/i.test(c) && !/\w/.test(sql[i - 1] || "")) {
      const w = /^\w+/.exec(sql.slice(i, i + 40))![0];
      started = true;
      if (/^begin$/i.test(w) && /^\s+atomic\b/i.test(sql.slice(i + 5, i + 30))) atomic++;
      else if (atomic && /^case$/i.test(w)) atomic++;
      else if (atomic && /^end$/i.test(w)) atomic--;
      i += w.length;
      continue;
    }
    if (c === "(") depth++;
    else if (c === ")") depth = Math.max(0, depth - 1);
    if (!/\s/.test(c) && c !== ";") started = true;
    i++;
    if (c === ";" && !depth && !atomic) push(i);
  }
  push(n);
  return out;
}

/** The line and ^ of an error, cut to the window around the place, the way psql does it. */
export function pointer(sql: string, position: number, cols = 80): string {
  const chars = [...sql];
  const loc = Math.min(position - 1, chars.length);
  let begin = loc;
  let end = loc;
  let line = 1;
  for (let k = 0; k < loc; k++) if (chars[k] === "\n") line++;
  while (begin > 0 && chars[begin - 1] !== "\n") begin--;
  while (end < chars.length && chars[end] !== "\n") end++;
  const col = (a: number, b: number) => width(chars.slice(a, b).join("").replaceAll("\t", " "));
  const most = Math.max(20, Math.min(60, cols - 16));
  let left = false;
  let right = false;
  if (col(begin, end) > most) {
    if (col(begin, loc) + 10 <= most) {
      while (col(begin, end) > most) end--;
      right = true;
    } else {
      while (col(loc, end) > 10) {
        end--;
        right = true;
      }
      while (col(begin, end) > most) {
        begin++;
        left = true;
      }
    }
  }
  const head = `LINE ${line}: ${left ? "..." : ""}`;
  return `${DIM}${head}${OFF}${chars.slice(begin, end).join("").replaceAll("\t", " ")}${right ? "..." : ""}\n${" ".repeat(head.length + col(begin, loc))}${RED}^${OFF}\n`;
}
export type Message = {
  name?: string;
  severity?: string;
  message?: string;
  code?: string;
  position?: string;
  detail?: string;
  hint?: string;
  where?: string;
  internalQuery?: string;
};
export function message(m: Message, sql: string, cols?: number): string {
  const bad = !m.severity || /ERROR|FATAL|PANIC/.test(m.severity);
  let out = `${bad ? RED : m.severity === "WARNING" ? YELLOW : DIM}${m.severity || "ERROR"}:${OFF}  ${m.message}\n`;
  if (m.position && sql) out += pointer(sql, Number(m.position), cols);
  if (m.internalQuery) out += `QUERY:  ${m.internalQuery}\n`;
  if (m.detail) out += `DETAIL:  ${m.detail}\n`;
  if (m.hint) out += `HINT:  ${m.hint}\n`;
  if (m.where && m.name === "error") out += `CONTEXT:  ${m.where}\n`;
  return out;
}

/* ── Backslash commands ──────────────────────────────────────────────────── */
export type Ask = (sql: string) => Promise<Result>;
const quote = (s: string) => `'${s.replaceAll("'", "''")}'`;
const ours = "n.nspname !~ '^pg_' AND n.nspname <> 'information_schema'";
const like = (name: string, column: string) =>
  name
    ? ` AND ${column} ~ ${quote("^(" + name.replace(/[.]/g, "\\.").replaceAll("*", ".*").replaceAll("?", ".") + ")$")}`
    : "";
const relations = (kinds: string, name = "", extra = "", from = "") =>
  `SELECT n.nspname AS "Schema", c.relname AS "Name", CASE c.relkind WHEN 'r' THEN 'table' WHEN 'v' THEN 'view' WHEN 'm' THEN 'materialized view' WHEN 'i' THEN 'index' WHEN 'S' THEN 'sequence' WHEN 'p' THEN 'partitioned table' WHEN 'I' THEN 'partitioned index' WHEN 'f' THEN 'foreign table' END AS "Type", pg_catalog.pg_get_userbyid(c.relowner) AS "Owner"${extra} FROM pg_catalog.pg_class c LEFT JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace ${from} WHERE c.relkind IN (${kinds}) AND ${ours}${like(name, "c.relname") || " AND pg_catalog.pg_table_is_visible(c.oid)"} ORDER BY 1, 2`;
const sizes = `, pg_catalog.pg_size_pretty(pg_catalog.pg_total_relation_size(c.oid)) AS "Size"`;
const help: [string, string][] = [
  ["\\d", "tables, views and sequences"],
  ["\\d NAME", "one table: its columns, indexes and constraints"],
  ["\\dt \\dv \\di \\ds", "tables, views, indexes, sequences"],
  ["\\df", "functions"],
  ["\\dn", "schemas"],
  ["\\dT", "types"],
  ["\\du", "roles"],
  ["\\dx", "extensions"],
  ["\\l", "databases"],
  ["\\x", "each row as a list, on or off"],
  ["\\timing", "how long each statement takes, on or off"],
  ["\\pset null TEXT", "what stands for NULL"],
  ["\\i FILE", "run the statements of a file"],
  ["\\echo TEXT", "print TEXT"],
];

export async function command(text: string, ask: Ask, s: Settings): Promise<string> {
  const [name, ...args] = text.split(/\s+/);
  const arg = args.join(" ").replace(/;$/, "");
  const show = async (sql: string, title: string) => {
    const r = await ask(sql);
    return r.rows.length
      ? table(r, s, { title })
      : `Did not find any ${title.replace(/^List of /, "")}${arg ? ` named "${arg}"` : ""}.\n\n`;
  };
  switch (name.replace(/\+$/, "")) {
    case "\\q":
    case "\\set":
    case "\\c":
    case "\\connect":
    case "\\conninfo":
    case "\\encoding":
      return "";
    case "\\x":
      s.expanded = arg ? /^(on|1|true)$/.test(arg) : !s.expanded;
      return `Expanded display is ${s.expanded ? "on" : "off"}.\n`;
    case "\\timing":
      s.timing = arg ? arg === "on" : !s.timing;
      return `Timing is ${s.timing ? "on" : "off"}.\n`;
    case "\\echo":
      return `${arg.replace(/^(['"])(.*)\1$/, "$2")}\n`;
    case "\\pset":
      if (args[0] === "null") {
        s.nil = args
          .slice(1)
          .join(" ")
          .replace(/^'(.*)'$/, "$1");
        return `Null display is "${s.nil}".\n`;
      }
      return "";
    case "\\?":
    case "\\h":
      return help.map(([a, b]) => `  ${BOLD}${a.padEnd(18)}${OFF} ${b}\n`).join("") + "\n";
    case "\\dt":
      return show(relations("'r','p'", arg, name.endsWith("+") ? sizes : ""), "List of relations");
    case "\\dv":
      return show(relations("'v','m'", arg), "List of relations");
    case "\\ds":
      return show(relations("'S'", arg), "List of relations");
    case "\\di":
      return show(
        relations(
          "'i','I'",
          arg,
          ', c2.relname AS "Table"' + (name.endsWith("+") ? sizes : ""),
          "LEFT JOIN pg_catalog.pg_index i ON i.indexrelid = c.oid LEFT JOIN pg_catalog.pg_class c2 ON c2.oid = i.indrelid",
        ),
        "List of relations",
      );
    case "\\dn":
      return show(
        `SELECT nspname AS "Name", pg_catalog.pg_get_userbyid(nspowner) AS "Owner" FROM pg_catalog.pg_namespace n WHERE ${ours} ORDER BY 1`,
        "List of schemas",
      );
    case "\\du":
    case "\\dg":
      return show(
        `SELECT rolname AS "Role name", concat_ws(', ', CASE WHEN rolsuper THEN 'Superuser' END, CASE WHEN rolcreaterole THEN 'Create role' END, CASE WHEN rolcreatedb THEN 'Create DB' END, CASE WHEN NOT rolcanlogin THEN 'Cannot login' END) AS "Attributes" FROM pg_catalog.pg_roles WHERE rolname !~ '^pg_' ORDER BY 1`,
        "List of roles",
      );
    case "\\l":
      return show(
        `SELECT datname AS "Name", pg_catalog.pg_get_userbyid(datdba) AS "Owner", pg_catalog.pg_encoding_to_char(encoding) AS "Encoding" FROM pg_catalog.pg_database ORDER BY 1`,
        "List of databases",
      );
    case "\\df":
      return show(
        `SELECT n.nspname AS "Schema", p.proname AS "Name", pg_catalog.pg_get_function_result(p.oid) AS "Result data type", pg_catalog.pg_get_function_arguments(p.oid) AS "Argument data types", CASE p.prokind WHEN 'a' THEN 'agg' WHEN 'w' THEN 'window' WHEN 'p' THEN 'proc' ELSE 'func' END AS "Type" FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid = p.pronamespace WHERE ${ours}${like(arg, "p.proname")} ORDER BY 1, 2, 4`,
        "List of functions",
      );
    case "\\dT":
      return show(
        `SELECT n.nspname AS "Schema", pg_catalog.format_type(t.oid, NULL) AS "Name", (SELECT string_agg(e.enumlabel, ', ' ORDER BY e.enumsortorder) FROM pg_catalog.pg_enum e WHERE e.enumtypid = t.oid) AS "Elements" FROM pg_catalog.pg_type t JOIN pg_catalog.pg_namespace n ON n.oid = t.typnamespace WHERE ${ours} AND (t.typrelid = 0 OR (SELECT c.relkind = 'c' FROM pg_catalog.pg_class c WHERE c.oid = t.typrelid)) AND NOT EXISTS (SELECT 1 FROM pg_catalog.pg_type el WHERE el.oid = t.typelem AND el.typarray = t.oid) ORDER BY 1, 2`,
        "List of data types",
      );
    case "\\dx":
      return show(
        `SELECT e.extname AS "Name", e.extversion AS "Version", n.nspname AS "Schema", c.description AS "Description" FROM pg_catalog.pg_extension e LEFT JOIN pg_catalog.pg_namespace n ON n.oid = e.extnamespace LEFT JOIN pg_catalog.pg_description c ON c.objoid = e.oid AND c.classoid = 'pg_catalog.pg_extension'::pg_catalog.regclass ORDER BY 1`,
        "List of installed extensions",
      );
    case "\\d":
      return arg ? describe(arg, ask, s) : show(relations("'r','p','v','m','S','f'"), "List of relations");
    default:
      return `${RED}invalid command ${name}${OFF}\n${DIM}\\? lists the ones that work here.${OFF}\n\n`;
  }
}
async function describe(name: string, ask: Ask, s: Settings): Promise<string> {
  const found = (
    await ask(
      `SELECT c.oid, n.nspname, c.relname, c.relkind FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace WHERE c.oid = to_regclass(${quote(name)})`,
    )
  ).rows[0];
  if (!found) return `Did not find any relation named "${name}".\n\n`;
  const [oid, schema, rel, kind] = found as string[];
  const what =
    (
      { r: "Table", p: "Partitioned table", v: "View", m: "Materialized view", i: "Index", S: "Sequence" } as Record<
        string,
        string
      >
    )[kind] || "Relation";
  const cols = await ask(
    `SELECT a.attname AS "Column", pg_catalog.format_type(a.atttypid, a.atttypmod) AS "Type", (SELECT co.collname FROM pg_catalog.pg_collation co, pg_catalog.pg_type t WHERE co.oid = a.attcollation AND t.oid = a.atttypid AND a.attcollation <> t.typcollation) AS "Collation", CASE WHEN a.attnotnull THEN 'not null' ELSE '' END AS "Nullable", (SELECT pg_catalog.pg_get_expr(d.adbin, d.adrelid) FROM pg_catalog.pg_attrdef d WHERE d.adrelid = a.attrelid AND d.adnum = a.attnum AND a.atthasdef) AS "Default" FROM pg_catalog.pg_attribute a WHERE a.attrelid = ${oid} AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum`,
  );
  let out = table(cols, { ...s, nil: "" }, { title: `${what} "${schema}.${rel}"`, foot: false });
  const part = async (title: string, sql: string) => {
    const r = await ask(sql);
    if (r.rows.length) out += `${title}:\n${r.rows.map((x) => `    ${x[0]}\n`).join("")}`;
  };
  if (kind === "v" || kind === "m") await part("View definition", `SELECT pg_catalog.pg_get_viewdef(${oid}, true)`);
  if (kind === "r" || kind === "p" || kind === "m") {
    await part(
      "Indexes",
      `SELECT '"' || c2.relname || '" ' || CASE WHEN i.indisprimary THEN 'PRIMARY KEY, ' WHEN co.contype = 'u' THEN 'UNIQUE CONSTRAINT, ' WHEN i.indisunique THEN 'UNIQUE, ' ELSE '' END || substring(pg_catalog.pg_get_indexdef(i.indexrelid) from 'USING (.*)$') FROM pg_catalog.pg_index i JOIN pg_catalog.pg_class c2 ON c2.oid = i.indexrelid LEFT JOIN pg_catalog.pg_constraint co ON co.conindid = i.indexrelid AND co.contype IN ('p','u','x') WHERE i.indrelid = ${oid} ORDER BY i.indisprimary DESC, c2.relname`,
    );
    await part(
      "Check constraints",
      `SELECT '"' || conname || '" ' || pg_catalog.pg_get_constraintdef(oid) FROM pg_catalog.pg_constraint WHERE conrelid = ${oid} AND contype = 'c' ORDER BY conname`,
    );
    await part(
      "Foreign-key constraints",
      `SELECT '"' || conname || '" ' || pg_catalog.pg_get_constraintdef(oid) FROM pg_catalog.pg_constraint WHERE conrelid = ${oid} AND contype = 'f' ORDER BY conname`,
    );
    await part(
      "Referenced by",
      `SELECT 'TABLE "' || conrelid::pg_catalog.regclass || '" CONSTRAINT "' || conname || '" ' || pg_catalog.pg_get_constraintdef(oid) FROM pg_catalog.pg_constraint WHERE confrelid = ${oid} AND contype = 'f' ORDER BY conname`,
    );
    await part(
      "Triggers",
      `SELECT tgname || ' ' || substring(pg_catalog.pg_get_triggerdef(oid) from '(?:BEFORE|AFTER|INSTEAD).*$') FROM pg_catalog.pg_trigger WHERE tgrelid = ${oid} AND NOT tgisinternal ORDER BY tgname`,
    );
  }
  return out + "\n";
}
