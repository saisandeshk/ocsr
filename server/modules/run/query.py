# Runs the query of a problem on the problem's own tables, and prints what comes out as its page shows it. It starts in the
# folder of the problem. The tables are there (schema.sql), and so are the rules that the tests go by (sql_runtime.py): SQLite,
# the same tables every time, and five seconds for a statement.
#
#   python query.py solution.sql [FROM,TO]     only what stands between two places of the editor
import re
import sqlite3
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, "")
import sql_runtime as rules  # noqa: E402

RED, BOLD, DIM, OFF = "\x1b[31m", "\x1b[1m", "\x1b[2m", "\x1b[0m"
CLEARER = {
    "incomplete input": "the query ends here, and something is still missing",
    "interrupted": "it ran for more than 5 seconds and was stopped. "
    "Is there a recursive query that never ends, or a join without ON?",
}


def code(file, only):
    """The text to run, with every line still where it stands in the file."""
    text = open(file, encoding="utf-8").read()
    if not only:
        return text
    # The editor counts in units of two bytes.
    a, b = (len(text.encode("utf-16-le")[: 2 * int(n)].decode("utf-16-le", "ignore")) for n in only.split(","))
    return re.sub(r"[^\n]", " ", text[:a]) + text[a:b]


def start(statement):
    """Where a statement begins, behind the comments above it."""
    return re.match(r"(?:\s+|--[^\n]*|/\*.*?\*/)*", statement, re.S).end()


def place(db, statement, message):
    """Where in the statement it went wrong. SQLite says only what it had before it."""
    if message == "incomplete input":
        return len(statement)
    if near := re.match(r'near "(.+)": syntax error$', message, re.S):
        for at in re.finditer(re.escape(near[1]), statement):
            # The first of these words up to which the text gives the same error.
            try:
                db.execute(statement[: at.end()])
            except sqlite3.Error as e:
                if str(e) == message:
                    return at.start()
    # "no such column: b.title" and "table loans already exists"
    for name in re.findall(r"[\w.]+", message)[::-1]:
        for word in (name, name.split(".")[-1]):
            if at := re.search(rf"(?<![\w.]){re.escape(word)}(?!\w)", statement[start(statement) :], re.I):
                return start(statement) + at.start()
    return start(statement)


def plan(rows):
    """The steps of EXPLAIN QUERY PLAN as the shell of SQLite draws them, each below the one it is a part of."""
    below = {}
    for number, parent, _, what in rows:
        below.setdefault(parent, []).append((number, what))

    def lines(parent, indent):
        for number, what in below.get(parent, []):
            last = number == below[parent][-1][0]
            yield f"{indent}{'`--' if last else '|--'}{what}"
            yield from lines(number, indent + ("   " if last else "|  "))

    return "\n".join(["QUERY PLAN", *lines(0, "")])


def main(file, only=""):
    text = code(file, only)
    db = rules.connect()
    rules.load_schema(db, open("schema.sql", encoding="utf-8").read())
    todo, end = rules.split_statements(text), 0
    if not todo:
        print(f"{DIM}There is no query here yet.{OFF}")
    for n, statement in enumerate(todo):
        at = text.index(statement, end)
        end = at + len(statement)
        [r] = rules.run_script(db, statement) or [None]
        if n:
            print()
        if r.error:
            stop = time.time() + 2
            db.set_progress_handler(lambda: time.time() > stop, 10_000)
            said = r.error.split("\n")[0].split(": ", 1)[-1]
            at += place(db, statement, said)
            line, column = text.count("\n", 0, at) + 1, at - (text.rfind("\n", 0, at) + 1) + 1
            print(f"{BOLD}{file}:{line}:{column}: {RED}error:{OFF} {CLEARER.get(said, said)}")
            return 1
        first = re.sub(r"\s+", " ", statement[start(statement) :])
        if r.columns is None:
            what = re.match(r"(?:CREATE|DROP|ALTER)(?: UNIQUE| TEMP| TEMPORARY)*(?: \w+)?|\w+", first, re.I)[0].upper()
            changed = "" if re.match(r"CREATE|DROP|ALTER|BEGIN|COMMIT|PRAGMA|ANALYZE", what) else f", rows: {r.rowcount}"
            print(f"{DIM}{what}{changed}{OFF}")
        elif re.match(r"EXPLAIN QUERY PLAN\b", first, re.I):
            print(plan(r.rows))
        else:
            table, _, count = rules.render_table(r.columns, r.rows, r.elapsed).rpartition("\n")
            print(f"{table}\n{DIM}{re.sub(r' .[0-9.]+ sec.$', '', count)}{OFF}")
    return 0


sys.exit(main(*sys.argv[1:]))
