"""What can be imported, and from where. Run by the Python that runs the reader's programs (names.ts):

    names.py OUT        a file in OUT for each package that has changed since: {"module": {"c": classes, "f": functions, "v": values, "m": modules}}
                        and in it, under "", how much its documentation uses each name: {"module": {name: 1 to 1000}}, "" for all that is no module
    names.py - FILE…    the same for files of the reader's own, one line of JSON for each

Everything is read, nothing is run. Only the standard library's modules are asked for their names where reading does not tell them: they have
no source, or make the list when they run, or take it from a part without source.
"""

import ast
import hashlib
import json
import math
import os
import re
import sys
import sysconfig
import threading
import time
import warnings
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from multiprocessing import parent_process

FORM = 3  # of the files: with another one all is read again
DEPTH = 4  # torch.utils.data.distributed
MOST = 4000  # files of one package
ASIDE = {
    "tests", "test", "testing", "conftest", "setup", "examples", "example", "benchmarks", "benchmark", "docs", "doc", "vendor", "vendored",
    "extern", "externals", "third_party", "thirdparty", "idlelib", "turtledemo", "lib2to3", "ensurepip", "antigravity", "this",
}  # fmt: skip


def shown(name):
    return not name.startswith("_") and name not in ASIDE


def body(statements):
    """The statements of a file, also those that depend on something."""
    for s in statements:
        yield s
        for part in ("body", "orelse", "finalbody"):
            if isinstance(s, (ast.If, ast.With)) or type(s).__name__ in ("Try", "TryStar"):
                yield from body(getattr(s, part, []))
        if type(s).__name__ in ("Try", "TryStar"):
            for h in s.handlers:
                yield from body(h.body)


def listed(value):
    """The names in a list that is written out."""
    if isinstance(value, (ast.List, ast.Tuple, ast.Set)):
        return [e.value for e in value.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    if isinstance(value, ast.BinOp):
        return listed(value.left) + listed(value.right)
    return []


class File:
    """The names in one file: its own, and those it takes from others."""

    def __init__(self, path, module, package):
        self.own, self.taken, self.stars, self.all, self.made = {}, {}, [], None, False
        with open(path, "rb") as f:
            source = f.read(4 << 20)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(source)
        parent = module if package else module.rpartition(".")[0]
        for s in body(tree.body):
            if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.own[s.name] = "f"
            elif isinstance(s, ast.ClassDef):
                self.own[s.name] = "c"
            elif isinstance(s, ast.ImportFrom):
                base = parent.split(".")
                base = base[: len(base) - s.level + 1] if s.level else []
                source_module = ".".join(base + ([s.module] if s.module else []))
                for a in s.names:
                    if a.name == "*":
                        self.stars.append(source_module)
                    else:
                        self.taken[a.asname or a.name] = (source_module, a.name)
            elif isinstance(s, ast.Import):
                for a in s.names:
                    if a.asname:
                        self.taken[a.asname] = (a.name, "")
            elif isinstance(s, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                targets = s.targets if isinstance(s, ast.Assign) else [s.target]
                for t in targets:
                    for n in t.elts if isinstance(t, ast.Tuple) else [t]:
                        if isinstance(n, ast.Name):
                            if n.id == "__all__":
                                self.all = (self.all or []) + listed(s.value) if s.value else self.all
                                self.made = self.made or not isinstance(s.value, (ast.List, ast.Tuple))
                            else:
                                self.own.setdefault(n.id, "v")
            elif isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Attribute):
                f = s.value.func
                if isinstance(f.value, ast.Name) and f.value.id == "__all__" and f.attr in ("extend", "append") and s.value.args:
                    self.all = (self.all or []) + (listed(s.value.args[0]) or listed(ast.List(elts=s.value.args)))


class Package:
    def __init__(self, name, path):
        self.name, self.files, self.known = name, {}, {}
        self.places = {}
        self.standard = os.path.dirname(os.path.realpath(path)) == os.path.realpath(sysconfig.get_path("stdlib"))
        self.find(name, path, 1)

    def find(self, module, path, depth):
        if len(self.places) > MOST:
            return
        if os.path.isdir(path):
            inits = [p for p in (os.path.join(path, "__init__.pyi"), os.path.join(path, "__init__.py")) if os.path.exists(p)]
            self.places[module] = (inits, True)
            if depth >= DEPTH:
                return
            try:
                entries = sorted(os.listdir(path))
            except OSError:
                return
            for e in entries:
                stem, dot, _ = e.partition(".")
                full = os.path.join(path, e)
                if not stem.isidentifier() or stem == "__init__":
                    continue
                private = not shown(stem)
                if os.path.isdir(full):
                    if not dot and (not private or stem.startswith("_") and stem != "__pycache__"):
                        if os.path.exists(os.path.join(full, "__init__.py")) or os.path.exists(os.path.join(full, "__init__.pyi")) or not inits:
                            self.find(module + "." + stem, full, depth + 1)
                elif e.endswith((".py", ".pyi")):
                    old = self.places.setdefault(module + "." + stem, ([], False))
                    if not old[1]:
                        old[0].append(full)
        else:
            self.places[module] = ([path], False)

    def file(self, module):
        """A module's names as they are written: in its description first, when it has one."""
        if module not in self.files:
            self.files[module] = None
            paths, package = self.places.get(module, ([], False))
            for p in paths:
                try:
                    f = File(p, module, package)
                except (SyntaxError, ValueError, OSError, RecursionError, MemoryError):
                    continue
                old = self.files[module]
                if old:
                    for n, k in f.own.items():
                        old.own.setdefault(n, k)
                    for n, k in f.taken.items():
                        old.taken.setdefault(n, k)
                    old.stars += f.stars
                    old.all = old.all or f.all
                else:
                    self.files[module] = f
        return self.files[module]

    def kind(self, module, name, seen=()):
        """What a name is, followed to where it is made."""
        if (module, name) in seen or len(seen) > 12:
            return ""
        if not name or module + "." + name in self.places and not (self.file(module) and name in self.file(module).own):
            return "m"
        f = self.file(module)
        if not f:
            return ""
        if name in f.own:
            return f.own[name]
        if name in f.taken:
            return self.kind(*f.taken[name], (*seen, (module, name)))
        for s in f.stars:
            k = self.kind(s, name, (*seen, (module, name)))
            if k:
                return k
        return ""

    def public(self, module, seen=()):
        """The names that a module offers."""
        if module in self.known:
            return self.known[module]
        f = self.file(module)
        if not f or module in seen:
            return {}
        package = self.places[module][1]
        out = {}
        if self.standard and (f.made or any(s.split(".")[0] != self.name for s in f.stars)):
            out = {n: k for k, names in asked(module).items() for n in names}
        if f.all:
            for n in f.all:
                if n.isidentifier() and not n.startswith("_"):
                    out[n] = self.kind(module, n) or out.get(n, "v")
        for s in f.stars:
            if s.split(".")[0] == self.name:
                for n, k in self.public(s, (*seen, module)).items():
                    out.setdefault(n, k)
        if not f.all:
            for n, k in f.own.items():
                if shown(n) and (k != "v" or n[0].isupper()):
                    out.setdefault(n, k)
            if package:
                for n, (source, name) in f.taken.items():
                    if shown(n) and source.split(".")[0] == self.name:
                        out.setdefault(n, self.kind(source, name) or "v")
        self.known[module] = out
        return out

    def offers(self):
        out = {}
        for module in self.places:
            if not all(shown(p) for p in module.split(".")):
                continue
            kinds = {}
            for n, k in self.public(module).items():
                kinds.setdefault(k, []).append(n)
            inside = module + "."
            for m in self.places:
                if m.startswith(inside) and "." not in m[len(inside) :] and shown(m[len(inside) :]):
                    kinds.setdefault("m", []).append(m[len(inside) :])
            out[module] = {k: sorted(set(v)) for k, v in kinds.items()}
        return out


DOCS = re.compile(r'"""(.*?)"""|\'\'\'(.*?)\'\'\'', re.S)
TYPED = re.compile(r"^[ \t]*(?:>>>|\.\.\.) (.*)$", re.M)
AFTER = re.compile(r"(?:\b((?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*)|[)\]\"'])\.([A-Za-z]\w{1,40})\b(?!\.\w)")
USED = re.compile(r"(?<![\w.])(?!self\.|cls\.)[A-Za-z_]\w*\.([A-Za-z]\w{1,40})\b")
TAKEN = re.compile(r"\bfrom ([\w.]+) import \(?([\w, ]+)")
CALLED = re.compile(r"\bimport ([\w.]+) as (\w+)")


def often(package, readme):
    """What people do with a package is what its documentation does with it: how many times each name stands there after a point, by what
    is before it, `nx.path_graph` or `G.add_edge`. What its own code uses decides between those that are never mentioned."""
    after, taken, alias, code = Counter(), Counter(), {}, Counter()

    def read(text, times):
        for x in AFTER.findall(text):
            after[x] += times
        for module, names in TAKEN.findall(text):
            for n in names.split(","):
                if n.split():
                    taken[module, n.split()[0]] += 12
        for module, name in CALLED.findall(text):
            alias.setdefault(name, Counter())[module] += 1

    for paths, _ in package.places.values():
        for p in paths:
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    source = f.read(4 << 20)
            except OSError:
                continue
            for a, b in DOCS.findall(source):
                read(a or b, 4)
                read("\n".join(TYPED.findall(a or b)), 12)
            code.update(set(USED.findall(source)))
    if os.path.exists(readme):
        with open(readme, encoding="utf-8", errors="replace") as f:
            read(f.read(1 << 20), 16)
    names = {n: c.most_common(1)[0][0] for n, c in alias.items()}
    of = {"": Counter({n: min(3, k) for n, k in code.items()})}
    for (module, n), k in taken.items():
        names.setdefault(n, module + "." + n)
        of.setdefault(module, Counter())[n] += k
    for (before, n), k in after.items():
        first, dot, rest = before.partition(".")
        module = names.get(first, first) + dot + rest
        ours = module.split(".")[0] == package.name
        of.setdefault(module if ours else "", Counter())[n] += k
    out = {}
    for module, count in of.items():
        if module and module not in package.places or not count:
            continue
        most = math.log1p(count.most_common(1)[0][1])
        out[module] = {n: round(1000 * math.log1p(k) / most) for n, k in count.most_common(1500 if not module else 600)}
    return out


def readmes():
    """The page that a package has in the shop, which mostly shows how it is used."""
    try:
        from importlib import metadata

        return {n: str(metadata.distribution(d[0])._path / "METADATA") for n, d in metadata.packages_distributions().items() if d}
    except Exception:  # before 3.10, or another way to install
        return {}


def asked(name):
    """What a module of the standard library itself says that it has."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m = import_module(name)
    except BaseException:
        return {}
    kinds = {}
    for n in getattr(m, "__all__", None) or dir(m):
        x = getattr(m, n, None)
        if shown(n) and not isinstance(x, type(os)):
            kinds.setdefault("c" if isinstance(x, type) else "f" if callable(x) else "v", []).append(n)
    return kinds


def top():
    """Everything that can be imported by its first name: where it is, and a sign that changes when it does."""
    found = {}
    standard = os.path.realpath(sysconfig.get_path("stdlib"))
    places = [p for p in sys.path[1:] if os.path.isdir(p)]
    for place in places:
        own = os.path.realpath(place)
        for e in sorted(os.listdir(place)):
            stem, dot, rest = e.partition(".")
            path = os.path.join(place, e)
            if not stem.isidentifier() or not shown(stem) or stem in found:
                continue
            if os.path.isdir(path):
                if dot or stem in ("site_packages", "bin", "include", "share", "man"):
                    continue
                init = [os.path.join(path, i) for i in ("__init__.py", "__init__.pyi")]
                init = [i for i in init if os.path.exists(i)]
                if not init and not any(x.endswith(".py") or os.path.isdir(os.path.join(path, x)) for x in os.listdir(path)):
                    continue
                # What is in the folder, and not when it was changed: a package that runs for the first time gets a folder of Python's there.
                signs = [*init, *(e for e in sorted(os.listdir(path)) if e != "__pycache__")]
            elif rest == "py":
                signs = [path]
            elif rest.endswith("so") and own.startswith(standard):
                found[stem] = ("", "")
                continue
            else:
                continue
            sign = "/".join(f"{s}{os.stat(s).st_mtime_ns}" if os.path.isabs(s) else s for s in signs)
            found[stem] = (path, hashlib.sha1(sign.encode()).hexdigest()[:16])
    for name in sys.builtin_module_names:
        if shown(name):
            found.setdefault(name, ("", ""))
    return found


def together():
    """One that reads ends with the one that gives it work. That one may be killed and say nothing, and all would wait for more for ever."""

    def watch():
        parent_process().join()
        os._exit(1)

    threading.Thread(target=watch, daemon=True).start()


def one(job):
    name, path, to, readme = job
    try:
        package = Package(name, path) if path else None
        offers = package.offers() if package else {name: asked(name)}
        if package:
            offers[""] = often(package, readme)
    except Exception as e:  # one strange package does not cost all the others
        print(f"{name}: {type(e).__name__}: {e}", file=sys.stderr)
        offers = {}
    part = f"{to}.{os.getpid()}"  # another one may be at it
    with open(part, "w", encoding="utf-8") as f:
        json.dump(offers, f, separators=(",", ":"))
    os.replace(part, to)


def main():
    sys.setrecursionlimit(4000)
    if sys.argv[1] == "-":
        for path in sys.argv[2:]:
            stem = os.path.basename(path)[:-3]
            try:
                print(json.dumps([path, Package(stem, path).offers().get(stem, {})]), flush=True)
            except Exception:
                pass
        return
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    version = "%d.%d" % sys.version_info[:2]
    now, jobs = {}, []
    for name, (path, sign) in top().items():
        now[name] = f"{name}-{sign or version}.{FORM}.json"
        to = os.path.join(out, now[name])
        if not os.path.exists(to):
            jobs.append((name, path, to))
    pages = readmes() if jobs else {}
    jobs = [(*j, pages.get(j[0], "")) for j in jobs]
    # The large ones first, so that none is waited for at the end.
    jobs.sort(key=lambda j: -(os.path.isdir(j[1]) and sum(len(f) for _, _, f in os.walk(j[1])) or 0))
    # What was known of an older one is better than nothing until then.
    before = {f.rpartition("-")[0]: f for f in os.listdir(out) if f.endswith(f".{FORM}.json")}
    old = {j[0]: before[j[0]] for j in jobs if j[0] in before}
    print(json.dumps({"all": now, "new": [j[0] for j in jobs], "old": old, "site": [p for p in sys.path[1:] if os.path.isdir(p)]}), flush=True)
    if jobs:
        with ProcessPoolExecutor(min(8, os.cpu_count() or 1, len(jobs)), initializer=together) as pool:
            for (name, *_), _ in zip(jobs, pool.map(one, jobs)):
                print(json.dumps({"done": name}), flush=True)
        # What is left of packages that were there before, and of files that somebody began and did not finish.
        for f in set(os.listdir(out)) - set(now.values()):
            path = os.path.join(out, f)
            try:
                if f.endswith(".json") or os.stat(path).st_mtime < time.time() - 3600:
                    os.unlink(path)
            except OSError:  # another one that reads was first
                pass


if __name__ == "__main__":
    main()
