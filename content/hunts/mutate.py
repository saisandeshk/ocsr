"""Mistakes that people make, put into a program that is right.

A line of JSON in, {"ref", "text"}; a line out, {"ref", "made": [{"kind", "at", "old", "new", "says", "worth"}]}. Each is one change at
one place, found on the syntax tree. `at` counts as JavaScript does. `says` tells what is wrong with it, by the names in the program:
first in a few words, and after a colon exactly. `worth` is how much one learns from finding such a mistake, from 1 to 5.
"""
import ast
import json
import re
import sys

# Names that are easily taken for each other. Others are when they differ in one part: `ra` and `rb`, `student_loss` and `teacher_loss`.
PAIRS = [
    "i j", "lo hi", "low high", "left right", "row col", "r c", "rows cols", "a b", "x y", "prev cur", "prev curr", "prev current",
    "start end", "slow fast", "first last", "first second", "small large", "src dst", "m n", "p q", "u v", "Q K", "K V", "query key",
    "key value", "k v", "old new", "tp fp", "fp fn", "tp fn", "mean std", "mu sigma", "X Y", "real fake", "pos neg", "positive negative",
    "width height", "w h", "rewards values", "source target", "top bottom", "num den", "before after", "head tail", "good bad",
    "best current", "chosen rejected", "row column", "begin end", "min_val max_val", "alpha beta", "inputs outputs", "gain cost",
]  # fmt: skip
ALIKE = {frozenset(p.split()) for p in PAIRS}
# Whatever order their arguments have, the result is the same; or a change of the order is no mistake that anybody makes.
EITHER = {"max", "min", "gcd", "maximum", "minimum", "allclose", "isclose", "lcm", "print", "logical_and", "logical_or", "array_equal", "outer", "zip", "isinstance", "hypot"}  # fmt: skip
NOUN = {"sum": "sum", "mean": "average", "max": "largest value", "min": "smallest value", "std": "spread", "var": "variance", "cumsum": "running sum", "prod": "product", "median": "median"}  # fmt: skip


def alike(a, b):
    if a == b:
        return False
    if frozenset((a, b)) in ALIKE:
        return True
    p, q = a.split("_"), b.split("_")
    if len(p) == len(q) and len(p) > 1 and sum(x != y for x, y in zip(p, q)) == 1:
        return True
    # `ra` and `rb`, `n01` and `n10`, `beta1` and `beta2`: the same but for the end.
    return len(a) == len(b) > 1 and len(a) <= 6 and a[0] == b[0] and a[:-2] == b[:-2] and not a.isupper()


def twins(tree):
    """How often something stands beside itself: `n * n`, `f(a, a)`, `x == x`."""
    count = 0
    for n in ast.walk(tree):
        parts = [n.left, n.right] if isinstance(n, ast.BinOp) else [n.left, *n.comparators] if isinstance(n, ast.Compare) else n.elts if isinstance(n, ast.Tuple) else n.args if isinstance(n, ast.Call) else []
        said = [ast.dump(p) for p in parts if not isinstance(p, ast.Constant)]
        count += len(said) - len(set(said))
    return count


def tells(text, tree):
    """Signs that point at a change before anybody has thought: brackets around nothing, `(t) % n`, and `x = x`."""
    hollow = re.findall(r"(?<![\w\])])\(\s*[\w.]+(?:\([^()]*\)|\[[^\[\]]*\])?\s*\)", text)
    return len(hollow) + sum(isinstance(n, ast.Assign) and len(n.targets) == 1 and ast.unparse(n.targets[0]) == ast.unparse(n.value) for n in ast.walk(tree))


class Changes(ast.NodeVisitor):
    def __init__(self, text):
        self.text, self.made, self.above = text, [], []
        self.starts = [0]
        for line in text.split("\n"):
            self.starts.append(self.starts[-1] + len(line) + 1)
        self.names = []

    # ── places ──────────────────────────────────────────────────────────

    def spot(self, line, column):
        whole = self.text[self.starts[line - 1] : self.starts[line] - 1]
        return self.starts[line - 1] + len(whole.encode()[:column].decode())

    def span(self, n):
        return self.spot(n.lineno, n.col_offset), self.spot(n.end_lineno, n.end_col_offset)

    def src(self, n):
        a, b = self.span(n)
        return self.text[a:b]

    def bare(self, n):
        """The span of an expression with the brackets that stand around it."""
        a, b = self.span(n)
        while True:
            x, y = a - 1, b
            while x >= 0 and self.text[x] in " \n":
                x -= 1
            while y < len(self.text) and self.text[y] in " \n":
                y += 1
            if x < 0 or y >= len(self.text) or self.text[x] != "(" or self.text[y] != ")" or re.search(r"[\w\])]\Z", self.text[:x]):
                return a, b
            a, b = x, y + 1

    def up(self, *kinds):
        return next((n for n in reversed(self.above) if isinstance(n, kinds)), None)

    # ── words ───────────────────────────────────────────────────────────

    def short(self, s, most=46):
        s = re.sub(r"\s+", " ", s).strip()
        return s if len(s) <= most else ""

    def turned(self, a, b, new):
        """The smallest expression around a place that says something, before and after the change: ("n01 * n01", "n01 * n10")."""
        for n in reversed(self.above):
            if isinstance(n, (ast.stmt, ast.comprehension)) and not isinstance(n, (ast.Assign, ast.AugAssign, ast.Return, ast.Expr)):
                break
            if not hasattr(n, "lineno"):
                continue
            x, y = self.span(n)
            if x > a or y < b or (x, y) == (a, b):
                continue
            was, now = self.short(self.text[x:y]), self.short(self.text[x:a] + new + self.text[b:y])
            if not was or not now:
                break
            if re.search(r"\W", was) and len(was) > (b - a) + 2:
                return now, was
        return None

    def instead(self, a, b, new):
        t = self.turned(a, b, new)
        return f": `{t[0]}` has to be `{t[1]}`." if t else f": `{self.short(new)}` has to be `{self.short(self.text[a:b])}`." if self.short(new) and self.short(self.text[a:b]) else "."

    def put(self, kind, a, b, new, says, worth):
        old = self.text[a:b]
        if old == new or not self.names or len(says) > 230:
            return
        after = self.text[:a] + new + self.text[b:]
        try:
            tree = ast.parse(after)
            if ast.dump(tree) == ast.dump(self.tree):
                return
            # `n01 * n01` is seen at once, and the editor marks it besides.
            if twins(tree) > twins(self.tree):
                return
            if tells(after, tree) > tells(self.text, self.tree):
                return
        except SyntaxError:
            return
        units = lambda s: len(s.encode("utf-16-le")) // 2
        self.made.append({"kind": kind, "at": units(self.text[:a]), "old": old, "new": new, "says": says, "worth": worth})

    # ── the walk ────────────────────────────────────────────────────────

    def visit(self, n):
        fun = isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        if fun:
            names = {a.arg: 0 for a in [*n.args.args, *n.args.kwonlyargs, *n.args.posonlyargs]}
            for x in ast.walk(n):
                if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store):
                    names.setdefault(x.id, x.lineno)
            self.names.append(names)
            self.block(n.body, n)
            self.above.append(n)
            for x in n.body:
                self.visit(x)
            self.above.pop()
            self.names.pop()
            return
        if self.names:
            getattr(self, "do_" + type(n).__name__, lambda _: None)(n)
            for part in ("body", "orelse"):
                if isinstance(getattr(n, part, None), list) and isinstance(n, ast.stmt):
                    self.block(getattr(n, part), n)
        self.above.append(n)
        for x in ast.iter_child_nodes(n):
            if not isinstance(x, (ast.arguments,)) and not (isinstance(n, (ast.AnnAssign,)) and x is n.annotation):
                self.visit(x)
        self.above.pop()

    # ── statements ──────────────────────────────────────────────────────

    def lines(self, n):
        """The whole lines of a statement."""
        return self.starts[n.lineno - 1], self.starts[n.end_lineno]

    def alone(self, n):
        a, b = self.span(n)
        return not self.text[self.starts[n.lineno - 1] : a].strip() and not re.sub("#.*", "", self.text[b : self.starts[n.end_lineno] - 1]).strip()

    def drop(self, kind, n, says, worth):
        if self.alone(n):
            self.put(kind, *self.lines(n), "", says, worth)

    def block(self, body, around):
        loop = isinstance(around, (ast.For, ast.While)) and body is around.body
        inside = loop or (self.up(ast.For, ast.While) is not None and self.inside())
        for i, s in enumerate(body):
            after = body[i + 1] if i + 1 < len(body) else None
            if isinstance(s, (ast.For, ast.While)) and isinstance(after, ast.Return) and after.value and not s.orelse and self.alone(after):
                at = self.span(after)[0]
                last = s.body[-1]
                if after.lineno == after.end_lineno and not isinstance(last, (ast.Return, ast.Continue, ast.Break)) and self.src(after) != "return False":
                    self.put("return-inside", at, at, " " * (last.col_offset - after.col_offset), f"It returns after the first round: `{self.short(self.src(after)) or 'return'}` stands inside the loop.", 3)
            if len(body) < 2 or not self.alone(s):
                continue
            code = self.short(self.src(s), 60)
            if not code:
                continue
            if loop and s is body[-1] and len(body) > 1 and isinstance(s, (ast.Assign, ast.AugAssign, ast.Expr)) and s.lineno == s.end_lineno and isinstance(around, ast.For) and not around.orelse:
                a = self.starts[s.lineno - 1]
                deep = s.col_offset - around.col_offset
                self.put("outside", a, a + deep, "", f"It is done once and not in every round: `{code}` stands after the loop.", 4)
            if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Attribute):
                f = s.value.func.attr
                on = self.short(self.src(s.value.func.value), 24)
                if f == "add" and re.match(r"(seen|visited|used|done)", on):
                    self.drop("forgets-to-note", s, f"It does not note where it has been: `{code}` is missing.", 4)
                elif f == "sort":
                    self.drop("unsorted", s, f"It is never sorted: `{code}` is missing.", 3)
                elif f in ("pop", "remove", "popleft", "discard") and inside:
                    self.drop("leaves-behind", s, f"It never takes anything out again: `{code}` is missing.", 4)
            if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], (ast.Name, ast.Attribute)):
                name = self.src(s.targets[0])
                fixed = isinstance(s.value, ast.Constant) or (isinstance(s.value, (ast.List, ast.Dict)) and self.src(s.value) in ("[]", "{}"))
                before = isinstance(s.targets[0], ast.Attribute) or self.names[-1].get(name, 1 << 30) < s.lineno
                if fixed and before and not isinstance(around, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # Set back is what gets again the value it began with.
                    back = len(re.findall(rf"^\s*{re.escape(code)}\s*$", self.text, re.M)) > 1
                    self.drop("never-set-back", s, f"`{name}` is never set back: `{code}` is missing." if back else f"`{name}` stays as it was: `{code}` is missing.", 4)
                elif isinstance(s.value, ast.Call) and self.src(s.value.func) == "sorted" and before and s.value.args and self.src(s.value.args[0]) == name:
                    self.drop("unsorted", s, f"It is never sorted: `{code}` is missing.", 3)
                elif before and self.uses(s.value, name) and not isinstance(around, (ast.For, ast.While)):
                    self.drop("step-missing", s, f"A step is missing: `{code}`.", 2)
            if isinstance(s, ast.AugAssign) and not isinstance(around, ast.While):
                if isinstance(s.op, ast.Mod):
                    self.drop("step-missing", s, f"It never comes round again: `{code}` is missing.", 4)
                else:
                    self.drop("step-missing", s, f"A step is missing: `{code}`.", 2)

    def inside(self):
        for n in reversed(self.above):
            if isinstance(n, (ast.For, ast.While)):
                return True
            if isinstance(n, (ast.FunctionDef, ast.Lambda)):
                return False
        return False

    def uses(self, n, name):
        return any(isinstance(x, ast.Name) and x.id == name for x in ast.walk(n))

    def do_If(self, n):
        a, b = self.span(n)
        if self.text.startswith("elif", a):
            chain = self.up(ast.If)
            # Where the branch before it leaves anyway, both say the same.
            if chain and not isinstance(chain.body[-1], (ast.Return, ast.Raise, ast.Continue, ast.Break)):
                self.put("asks-again", a, a + 4, "if", f"The next question is asked although the one before was answered with yes: `if {self.short(self.src(n.test)) or '…'}` has to be an `elif`.", 4)
            return
        if not n.orelse and len(n.body) == 1 and self.alone(n):
            out, test = n.body[0], self.short(self.src(n.test), 50)
            does = self.short(self.src(out), 50)
            if not test or not does:
                return
            if isinstance(out, ast.Return):
                m = re.fullmatch(r"not (\w+)|len\((\w+)\) == 0|(\w+)\.size == 0", test)
                what = m and (m[1] or m[2] or m[3])
                arg = what and self.names[-1].get(what) == 0
                z = re.fullmatch(r"(\w+) (==|<=|<) (0|1)", test)
                if arg:
                    self.drop("forgets-the-empty", n, f"It does not think of an empty `{what}`: `if {test}: {does}` is missing.", 3)
                elif z:
                    self.drop("forgets-a-case", n, f"It does not think of `{test}`: there it has to `{does}`.", 3)
                else:
                    self.drop("forgets-a-case", n, f"One case is forgotten: `if {test}: {does}` is missing.", 3)
            elif isinstance(out, (ast.Continue, ast.Break)):
                self.drop("forgets-a-case", n, f"One case is forgotten: `if {test}: {does}` is missing.", 4)
            elif isinstance(out, ast.Raise):
                self.drop("lets-through", n, f"It takes what it has to refuse: nothing asks whether `{test}`.", 1)

    def do_Break(self, n):
        self.put("break", *self.span(n), "continue", "It goes on where it has to stop: `continue` has to be `break`.", 3)

    def do_Continue(self, n):
        self.put("continue", *self.span(n), "break", "It leaves the loop altogether where only this round should be passed over: `break` has to be `continue`.", 4)

    def do_AugAssign(self, n):
        t, v = self.src(n.target), self.src(n.value)
        op = {ast.Add: ("-=", "+="), ast.Sub: ("+=", "-=")}.get(type(n.op))
        a, b = self.span(n.target)[1], self.span(n.value)[0]
        between = self.text[a:b]
        if op and op[1] in between and not isinstance(n.value, (ast.JoinedStr, ast.List)) and '"' not in v:
            words = "It takes away where it has to add" if op[1] == "+=" else "It adds where it has to take away"
            self.put("sign", a, b, between.replace(op[1], op[0]), f"{words}{self.instead_of(f'{t} {op[0]} {v}', f'{t} {op[1]} {v}')}", 2)
        if isinstance(n.op, (ast.Add, ast.Mult, ast.Sub)) and "=" in between and self.up(ast.For, ast.While) is not None and self.inside():
            sign = between.strip()
            self.put("overwrites", a, b, between.replace(sign, "="), f"It keeps only the last one: `{self.short(f'{t} = {v}') or t + ' = …'}` puts the new in place of what was gathered, and it has to be `{sign}`.", 4)

    def instead_of(self, now, was):
        now, was = self.short(now), self.short(was)
        return f": `{now}` has to be `{was}`." if now and was else "."

    def do_Assign(self, n):
        if len(n.targets) != 1:
            return
        t, v = n.targets[0], n.value
        name = self.short(self.src(t), 30)
        self.copied(v, f"`{name}` and `{self.short(self.bared(v), 24)}` are one and the same, and a change of one changes the other" if name else "")
        if not isinstance(t, (ast.Name, ast.Subscript, ast.Attribute)) or not name:
            return
        self.begins(name, v, n)

    def do_AnnAssign(self, n):
        if n.value and self.short(self.src(n.target), 30):
            self.begins(self.src(n.target), n.value, n)

    def begins(self, name, v, at):
        """What a variable begins with, before a loop goes on with it."""
        s = self.src(v)
        a, b = self.span(v)
        scope = self.up(ast.FunctionDef)
        later = [x for x in ast.walk(scope) if getattr(x, "lineno", 0) > at.end_lineno] if scope else []
        grows = {type(x.op) for x in later if isinstance(x, ast.AugAssign) and self.src(x.target) == name}
        again = grows or any(isinstance(x, ast.Assign) and len(x.targets) == 1 and self.src(x.targets[0]) == name for x in later)
        if isinstance(v, ast.Dict) and len(v.keys) == 1 and self.src(v.keys[0]) == "0":
            return self.put("begins-empty", a, b, "{}", f"It forgets what stands before the first element: `{name}` has to begin with `{s}`, and not empty.", 5)
        if not (again or isinstance(at.targets[0] if isinstance(at, ast.Assign) else at.target, ast.Subscript)):
            return
        if re.fullmatch(r"-(float\(.inf.\)|(math|np)\.inf)|float\(.-inf.\)", s):
            self.put("begins-wrong", a, b, "0", f"`{name}` begins at 0 instead of minus infinity: when everything is below 0, nothing can beat it.", 5)
        elif re.fullmatch(r"float\(.inf.\)|(math|np)\.inf", s) and "[" in name:
            self.put("begins-wrong", a, b, "0", f"`{name}` is 0 where infinity is meant: the smallest is looked for, and this one must never be it.", 4)
        elif re.fullmatch(r"float\(.inf.\)|(math|np)\.inf", s):
            self.put("begins-wrong", a, b, "0", f"`{name}` begins at 0 instead of infinity: nothing above 0 is ever smaller.", 4)
        elif s in ("0", "0.0") and ast.Add in grows:
            self.put("begins-wrong", a, b, "1" + s[1:], f"`{name}` begins at 1 instead of 0: from then on it is one too large.", 2)
        elif s in ("1", "1.0") and ast.Mult in grows:
            self.put("begins-wrong", a, b, "0" + s[1:], f"`{name}` begins at 0 instead of 1: whatever it is multiplied with, it stays 0.", 2)
        elif s == "1":
            self.put("begins-wrong", a, b, "0", f"`{name}` begins at 0 instead of 1: the first one is not counted.", 3)
        elif s == "-1" and not isinstance(self.up(ast.For, ast.While), ast.While):
            self.put("begins-wrong", a, b, "0", f"`{name}` begins at 0 instead of -1.", 3)

    # ── loops ───────────────────────────────────────────────────────────

    def less(self, e):
        """One less than an expression: `n + 1` → `n`, `n` → `n - 1`."""
        s = self.src(e)
        if isinstance(e, ast.BinOp) and isinstance(e.op, ast.Add) and self.src(e.right) == "1":
            return self.src(e.left)
        if isinstance(e, ast.Constant) and isinstance(e.value, int):
            return str(e.value - 1) if e.value > 1 else None
        if isinstance(e, ast.BinOp) and isinstance(e.op, (ast.Add, ast.Sub)) and isinstance(e.right, ast.Constant):
            return None
        return s + " - 1" if isinstance(e, (ast.Name, ast.Call, ast.Attribute, ast.Subscript, ast.BinOp)) else None

    def ranges(self, n):
        args = n.args
        a, b = self.span(n)
        now = lambda x: self.short(x, 60)
        if len(args) == 3 and self.src(args[2]) == "-1" and self.src(args[1]) == "-1":
            new = f"range({self.src(args[0])}, 0, -1)"
            if now(new):
                self.put("stops-early", *self.span(args[1]), "0", f"The loop never comes to 0: `{now(new)}` stops before its end, which has to be `-1`.", 5)
            return
        if len(args) > 2:
            return
        stop, less = args[-1], self.less(args[-1])
        if less:
            new = f"range({', '.join([*(self.src(x) for x in args[:-1]), less])})"
            missed = self.short(self.last(stop))
            if now(new) and missed:
                self.put("stops-early", *self.span(stop), less, f"The loop ends one too early: `{now(new)}` never comes to `{missed}`.", 5)
        elif isinstance(stop, ast.BinOp) and isinstance(stop.op, ast.Sub) and self.src(stop.right) == "1":
            new = f"range({', '.join([*(self.src(x) for x in args[:-1]), self.src(stop.left)])})"
            if now(new):
                self.put("goes-too-far", *self.span(stop), self.src(stop.left), f"The loop goes one too far: `{now(new)}` also comes to `{self.short(self.src(stop))}`.", 4)
        if len(args) == 2 and self.src(args[0]) == "1":
            new = f"range({self.src(stop)})"
            if now(new):
                self.put("starts-early", a, b, new, f"The loop begins one too early: `{now(new)}` starts at 0, and it has to start at 1.", 4)
        elif len(args) == 1:
            new = f"range(1, {self.src(stop)})"
            if now(new):
                self.put("starts-late", a, b, new, f"The loop begins one too late: `{now(new)}` leaves out 0, the first one.", 4)
        elif isinstance(args[0], ast.BinOp) and isinstance(args[0].op, ast.Add) and self.src(args[0].right) == "1":
            first = self.src(args[0].left)
            new = f"range({first}, {self.src(stop)})"
            if now(new):
                self.put("starts-early", *self.span(args[0]), first, f"The loop begins one too early: `{now(new)}` starts with `{first}` itself, and it has to start after it.", 5)

    def last(self, e):
        """What the last round of range(e) has."""
        if isinstance(e, ast.BinOp) and isinstance(e.op, ast.Add) and self.src(e.right) == "1":
            return self.src(e.left)
        return str(e.value - 1) if isinstance(e, ast.Constant) else self.src(e) + " - 1"

    # ── expressions ─────────────────────────────────────────────────────

    def do_Compare(self, n):
        if len(n.ops) != 1:
            return
        op, x, y = n.ops[0], n.left, n.comparators[0]
        a, b = self.bare(x)[1], self.bare(y)[0]
        between, sx, sy = self.text[a:b], self.short(self.src(x), 28), self.short(self.src(y), 28)
        flip = {ast.Lt: ("<", "<="), ast.LtE: ("<=", "<"), ast.Gt: (">", ">="), ast.GtE: (">=", ">")}.get(type(op))
        s = self.up(ast.stmt)
        top = self.above[-1] if self.above else None
        plain = top is s or isinstance(top, ast.BoolOp)
        if flip and between.strip() == flip[0]:
            new = between.replace(*flip)
            more = "=" in flip[1]
            same = f"`{sx}` and `{sy}` are equal" if sx and sy else "both sides are equal"
            if plain and isinstance(s, ast.While):
                says = f"The loop goes round once more when {same}" if more else f"The loop stops too early, when {same}"
            elif isinstance(top, ast.comprehension):
                says = f"It also takes those where {same}" if more else f"It leaves out those where {same}"
            elif plain and isinstance(s, ast.If):
                says = f"It says yes when {same}, and has to say no" if more else f"It says no when {same}, and has to say yes"
            else:
                says = f"It decides wrongly when {same}"
            t = self.short(f"{self.src(x)} {flip[1]} {self.src(y)}"), self.short(f"{self.src(x)} {flip[0]} {self.src(y)}")
            self.put("edge", a, b, new, says + (f": `{t[0]}` has to be `{t[1]}`." if all(t) else f": `{flip[1]}` has to be `{flip[0]}`."), 4)
            back = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}[flip[0]]
            self.put("comparison", a, b, between.replace(flip[0], back), f"The comparison is the wrong way round{self.instead_of(f'{self.src(x)} {back} {self.src(y)}', f'{self.src(x)} {flip[0]} {self.src(y)}')}", 2)
        if isinstance(op, (ast.Is, ast.IsNot)) and self.src(y) == "None" and isinstance(x, (ast.Name, ast.Attribute, ast.Subscript)):
            w, no = self.src(x), isinstance(op, ast.Is)
            new = f"not {w}" if no else w
            if no or self.asked(n):
                self.put("zero-is-nothing", *self.span(n), new, f"It asks whether `{w}` is true, and not whether it is there: 0 or an empty list is there, and not true. `{new}` has to be `{self.src(n)}`.", 5)

    def asked(self, n):
        """Whether it only matters here if something is true, and not what it is."""
        for top in reversed(self.above):
            if not isinstance(top, ast.BoolOp):
                return isinstance(top, (ast.If, ast.While, ast.comprehension)) or (isinstance(top, ast.IfExp) and top.test is n) or (isinstance(top, ast.UnaryOp) and isinstance(top.op, ast.Not))
            n = top
        return False

    def do_BoolOp(self, n):
        x, y = n.values[-2:]
        a, b = self.bare(x)[1], self.bare(y)[0]
        between = self.text[a:b]
        was, new = ("and", "or") if isinstance(n.op, ast.And) else ("or", "and")
        if between.strip() != was or len(n.values) > 3:
            return
        many = "both are" if len(n.values) == 2 else "all of them are"
        says = f"It is content with one where {many} needed" if was == "and" else f"It asks for {'both' if len(n.values) == 2 else 'all of them'} at once where one is enough"
        self.put("and-or", a, b, between.replace(was, new), f"{says}{self.instead_of(self.text[self.span(n)[0]:a] + ' ' + new + ' ' + self.text[b:self.span(n)[1]], self.src(n))}", 4)
        # `i < len(a) and a[i] == x`, without the first half
        if was == "and" and len(n.values) == 2 and isinstance(n.values[0], (ast.Name, ast.Compare)) and self.short(self.src(n.values[0])):
            self.put("asks-too-little", self.span(n.values[0])[0], self.bare(y)[0], "", f"It does not ask whether `{self.short(self.src(n.values[0]))}`: that has to hold too.", 3)

    def do_UnaryOp(self, n):
        a, b = self.span(n)
        if isinstance(n.op, ast.USub) and not isinstance(n.operand, ast.Constant):
            new = self.text[a + 1 : b]
            top = self.above[-1] if self.above else None
            heap = isinstance(top, ast.Call) and "heappush" in self.src(top.func)
            self.put("minus", a, b, new, "Without the minus it gives the smallest first, where the largest is wanted" + self.instead(a, b, new) if heap else "The minus is missing" + self.instead(a, b, new), 3)
        if isinstance(n.op, ast.Not) and not isinstance(self.above[-1] if self.above else None, ast.If):
            self.put("not", a, b, self.src(n.operand), "It asks for the opposite" + self.instead(a, b, self.src(n.operand)), 2)

    def do_BinOp(self, n):
        a, b = self.span(n)
        x, y = self.bare(n.left), self.bare(n.right)
        between = self.text[x[1] : y[0]]
        op = between.strip()
        l, r = self.text[a : x[1]], self.text[y[0] : b]
        whole = self.short(self.src(n))
        swap = lambda new: between.replace(op, new)
        one = isinstance(n.right, ast.Constant) and n.right.value == 1 and isinstance(n.right.value, int)
        top = self.above[-1] if self.above else None
        index = isinstance(top, (ast.Subscript, ast.Slice, ast.Tuple)) and self.up(ast.Subscript) is not None and self.up(ast.Subscript, ast.Call) is self.up(ast.Subscript)
        ranged = isinstance(top, ast.Call) and self.src(top.func) == "range"
        # Where one side stays alone, the brackets around both go with the other.
        only = lambda side: self.bare(n) if isinstance(side, (ast.Name, ast.Attribute, ast.Subscript, ast.Call, ast.Constant)) else (a, b)
        if one and op in ("+", "-") and not ranged:
            left = self.src(n.left)
            a, b = only(n.left)
            if index:
                if isinstance(top, ast.Slice):
                    if n is top.upper and op == "+":
                        self.put("slice", a, b, left, f"The slice ends one too early and leaves out what stands at `{self.short(left)}`" + self.instead(a, b, left), 5)
                    elif n is top.lower and op == "+":
                        self.put("slice", a, b, left, f"The slice begins one too early and takes in what stands at `{self.short(left)}`" + self.instead(a, b, left), 5)
                else:
                    side = "the one before it" if op == "-" else "the one after it"
                    self.put("neighbour", a, b, left, f"It looks at `{self.short(left)}` itself where {side} is meant" + self.instead(a, b, left), 5)
            else:
                self.put("one-off", a, b, left, ("The 1 that has to be added is left out" if op == "+" else "The 1 that has to be taken away is left out") + self.instead(a, b, left), 4)
            return
        if isinstance(n.left, ast.Constant) and n.left.value == 1 and op == "-":
            right = self.src(n.right)
            a, b = only(n.right)
            self.put("the-rest", a, b, right, f"It takes `{self.short(right)}` where the rest is meant, `{whole}`." if whole and self.short(right) else "It takes the part where the rest is meant" + self.instead(a, b, right), 4)
            return
        if op in ("+", "-") and not isinstance(n.left, (ast.Constant, ast.List, ast.JoinedStr)) and '"' not in self.src(n):
            other = "-" if op == "+" else "+"
            words = "It takes away where it has to add" if op == "+" else "It adds where it has to take away"
            self.put("sign", x[1], y[0], swap(other), words + self.instead_of(l + " " + other + " " + r, self.src(n)), 2)
        # `a * b / c` turned round is `c / a * b`, and that says something else.
        loose = isinstance(n.left, ast.BinOp) and x == self.span(n.left) and not isinstance(n.left.op, ast.Pow) and not (op == "-" and not isinstance(n.left.op, (ast.Add, ast.Sub)))
        if op == "-" and len(l) <= 26 and len(r) <= 26 and not loose:
            new = f"{r}{between}{l}"
            self.put("turned-round", a, b, new, f"The subtraction is the wrong way round{self.instead_of(new, self.src(n))}", 3)
        if op == "/" and len(l) <= 30 and len(r) <= 30:
            if not loose and not isinstance(n.left, ast.Constant) and not isinstance(n.right, ast.Constant):
                new = f"{r}{between}{l}"
                self.put("upside-down", a, b, new, f"The division is upside down{self.instead_of(new, self.src(n))}", 3)
            self.put("throws-away", x[1], y[0], swap("//"), f"It throws away the fraction{self.instead_of(l + ' // ' + r, self.src(n))}", 3)
        if op == "//":
            self.put("keeps-the-fraction", x[1], y[0], swap("/"), f"It gives a fraction where a whole number is wanted{self.instead_of(l + ' / ' + r, self.src(n))}", 3)
        if op == "**" and self.src(n.right) == "2":
            self.put("doubles", x[1], y[0], swap("*") if between != "**" else " * ", f"It doubles where it has to square{self.instead_of(l + ' * 2', self.src(n))}", 4)
        if op == "@":
            self.put("place-by-place", x[1], y[0], swap("*"), f"It multiplies place by place where the matrix product is meant{self.instead_of(l + ' * ' + r, self.src(n))}", 4)
        if op == "%" and not isinstance(n.left, ast.Constant):
            self.put("never-round", *only(n.left), l, f"The remainder is not taken: `% {self.short(r)}` is missing in `{whole}`." if whole else "The remainder is not taken: `%` is missing.", 4)
        if op == "*" and self.src(n.left) in ("0.5", "2", "2.0"):
            self.put("factor", *only(n.right), r, f"The factor {self.src(n.left)} is missing" + self.instead(*only(n.right), r), 2)
        if op == "+" and self.src(n.right) in ("eps", "epsilon", "self.eps", "1e-8", "1e-12", "1e-9"):
            around = self.above[-1] if self.above else None
            under = (isinstance(around, ast.BinOp) and isinstance(around.op, ast.Div) and around.right is n) or (isinstance(around, ast.Call) and self.src(around.func).endswith("sqrt"))
            self.put("no-epsilon", *only(n.left), l, ("Nothing keeps it from dividing by 0" if under else f"`{self.src(n.right)}` is left out") + self.instead(*only(n.left), l), 3)
        # Brackets that somebody has forgotten
        for part, (p, q) in ((n.left, x), (n.right, y)):
            if (p, q) == self.span(part) or not isinstance(part, ast.BinOp) or not isinstance(n.op, (ast.Mult, ast.Div, ast.FloorDiv, ast.Pow, ast.Sub, ast.Mod, ast.MatMult)):
                continue
            new = self.text[a:p] + self.src(part) + self.text[q:b]
            if whole and self.short(new):
                first = {"/": "divides", "//": "divides", "*": "multiplies", "**": "takes the power", "@": "multiplies", "%": "takes the remainder", "-": "takes away"}.get(op, "does the other")
                why = f"`{self.short(new)}` {first} first" if op == "**" or (isinstance(part.op, (ast.Add, ast.Sub)) and op != "-") else f"`{self.short(new)}` goes from left to right"
                self.put("brackets", a, b, new, f"The brackets are missing: {why}. It has to be `{whole}`.", 5)

    def do_Subscript(self, n):
        i = n.slice
        a, b = self.span(i)
        if isinstance(i, ast.Slice):
            s, on = self.src(i), self.short(self.src(n.value), 30)
            if s == ":":
                return
            if s == "::-1":
                self.put("not-turned", *self.span(n), self.src(n.value), f"It is never turned around: `[::-1]` is missing after `{on}`." if on else "It is never turned around: `[::-1]` is missing.", 3)
            elif i.upper and not i.lower and not i.step and isinstance(i.upper, ast.Name):
                u = i.upper.id
                self.put("slice", *self.span(i.upper), u + " + 1", f"It takes one too many{self.instead(*self.span(i.upper), u + ' + 1')}", 3)
            elif i.lower and not i.upper and not i.step and re.fullmatch(r"-\w+", s[:-1]):
                self.put("wrong-end", a, b, ":" + s[1:-1], f"It takes the first ones where the last ones are meant{self.instead(a, b, ':' + s[1:-1])}", 4)
            elif i.lower and not i.step and isinstance(i.lower, ast.Name):
                u = i.lower.id
                self.put("slice", *self.span(i.lower), u + " + 1", f"The slice begins one too late and leaves out what stands at `{u}`{self.instead(*self.span(i.lower), u + ' + 1')}", 4)
            return
        if isinstance(n.value, ast.Attribute) and n.value.attr == "shape" and self.src(i) in ("0", "1", "-1"):
            new = {"0": "1", "1": "0", "-1": "0"}[self.src(i)]
            self.put("wrong-axis", a, b, new, f"It takes the length of the wrong axis{self.instead(a, b, new)}", 4)
        elif self.src(i) == "-1" and not isinstance(n.ctx, ast.Store):
            self.put("wrong-end", a, b, "0", f"It takes the first one where the last one is meant{self.instead(a, b, '0')}", 3)
        elif self.src(i) == "0" and not isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name):
            self.put("wrong-end", a, b, "-1", f"It takes the last one where the first one is meant{self.instead(a, b, '-1')}", 3)
        # grid[r][c]
        v = n.value
        if isinstance(v, ast.Subscript) and isinstance(i, ast.Name) and isinstance(v.slice, ast.Name) and i.id != v.slice.id:
            root = self.src(v.value)
            self.put("turned-round", *self.span(n), f"{root}[{i.id}][{v.slice.id}]", f"The two places are swapped: `{root}[{i.id}][{v.slice.id}]` has to be `{self.src(n)}`.", 4)

    def do_Name(self, n):
        if isinstance(n.ctx, ast.Load):
            top = self.above[-1] if self.above else None
            if (isinstance(top, ast.Call) and top.func is n) or (isinstance(top, ast.Assign) and self.src(top.targets[0]).endswith("." + n.id)):
                return
            names = self.names[-1]
            # Of several that look alike the one that was written nearest before.
            near = sorted((x for x in names if alike(n.id, x) and names[x] <= n.lineno), key=lambda x: (frozenset((x, n.id)) not in ALIKE, -names[x]))
            for other in near[:1]:
                a, b = self.span(n)
                if not self.short(self.text[a:b]) or (isinstance(top, ast.BinOp) and self.src(top.left) == self.src(top.right)):
                    continue
                t = self.turned(a, b, other)
                self.put("wrong-name", a, b, other, f"It uses `{other}` where `{n.id}` is meant" + (f": `{t[0]}` has to be `{t[1]}`." if t else "."), 4)

    def do_Attribute(self, n):
        a, b = self.span(n)
        on = self.src(n.value)
        if n.attr == "T" and isinstance(n.ctx, ast.Load):
            self.put("not-turned", a, b, on, f"The matrix is not turned{self.instead(a, b, on)}", 4)
        if n.attr in ("left", "right") and isinstance(n.ctx, ast.Load) and re.fullmatch(r"\w+", on):
            other = "right" if n.attr == "left" else "left"
            self.put("wrong-name", a, b, f"{on}.{other}", f"It goes {other} where it has to go {n.attr}{self.instead(a, b, f'{on}.{other}')}", 4)
        if on == "self" and isinstance(n.ctx, ast.Load):
            cls = self.up(ast.ClassDef)
            fields = {x.attr for x in ast.walk(cls) if isinstance(x, ast.Attribute) and isinstance(x.ctx, ast.Store) and self.src(x.value) == "self"} if cls else ()
            for other in sorted(x for x in fields if alike(n.attr, x))[:1]:
                self.put("wrong-name", a, b, "self." + other, f"It uses `self.{other}` where `self.{n.attr}` is meant.", 4)

    def copied(self, v, why):
        """The value without the copy that is made of it."""
        a, b = self.span(v)
        new = None
        if isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == "copy" and not v.args and not v.keywords:
            new = self.src(v.func.value)
        elif isinstance(v, ast.Call) and self.src(v.func) in ("list", "dict", "set") and len(v.args) == 1 and isinstance(v.args[0], (ast.Name, ast.Subscript, ast.Attribute)):
            new = self.src(v.args[0])
        elif isinstance(v, ast.Call) and self.src(v.func) == "np.array" and v.args and isinstance(v.args[0], ast.Name):
            new = "np.asarray" + self.src(v)[len("np.array") :].replace(", copy=True", "")
        elif isinstance(v, ast.Subscript) and isinstance(v.slice, ast.Slice) and self.src(v.slice) == ":":
            new = self.src(v.value)
        elif isinstance(v, ast.Call) and self.src(v.func) in ("copy.deepcopy", "deepcopy"):
            new = self.src(v.args[0])
        if new and why:
            self.put("no-copy", a, b, new, f"The copy is missing: {why}.", 5)

    def do_Call(self, n):
        a, b = self.span(n)
        f = self.src(n.func)
        name = f.split(".")[-1]
        fa, fb = self.span(n.func)
        if f == "range":
            return self.ranges(n)
        method = isinstance(n.func, ast.Attribute)
        if name in ("append", "add") and method and len(n.args) == 1:
            self.copied(n.args[0], f"`{self.short(f)}({self.short(self.bared(n.args[0]), 20)})` keeps the thing itself, which goes on changing")
        # which of two functions
        swaps = {
            "max": ("min", "It takes the smallest where the largest is meant", 3), "min": ("max", "It takes the largest where the smallest is meant", 3),
            "maximum": ("minimum", "It takes the smaller one where the larger one is meant", 3), "minimum": ("maximum", "It takes the larger one where the smaller one is meant", 3),
            "argmax": ("argmin", "It looks for the smallest where the largest is meant", 3), "argmin": ("argmax", "It looks for the largest where the smallest is meant", 3),
            "mean": ("sum", "It adds up where the average is meant", 4), "any": ("all", "It asks for all where one is enough", 4), "all": ("any", "It is content with one where all are needed", 4),
            "bisect_left": ("bisect_right", "It comes to stand behind equal values, and has to stand before them", 5), "bisect_right": ("bisect_left", "It comes to stand before equal values, and has to stand behind them", 5),
            "round": ("int", "It cuts off where it has to round", 4), "floor": ("ceil", "It rounds up where it has to round down", 4), "ceil": ("floor", "It rounds down where it has to round up", 4),
            "log2": ("log", "It takes the natural logarithm where the one to the base 2 is meant", 4), "log10": ("log", "It takes the natural logarithm where the one to the base 10 is meant", 4),
            "popleft": ("pop", "It takes from the wrong end: `pop()` gives what came last, and what has waited longest is next", 5), "appendleft": ("append", "It puts it at the wrong end", 4),
            "std": ("var", "It takes the variance where the standard deviation is meant", 4), "var": ("std", "It takes the standard deviation where the variance is meant", 4),
            "cumsum": ("sum", "It gives the whole sum where the running sum is meant", 2), "heappop": (None, "", 0), "extend": ("append", "It puts the whole list in as one element", 4), "lstrip": ("strip", "It cuts at both ends where only the beginning is meant", 3),
        }.get(name)
        if swaps and swaps[0] and not (name in ("std", "var") and any(k.arg == "ddof" for k in n.keywords)):
            new = f[: -len(name)] + swaps[0]
            tail = "." if ":" in swaps[1] else self.instead(fa, fb, new) if len(self.short(self.src(n))) else f": `{swaps[0]}` has to be `{name}`."
            self.put("wrong-function", fa, fb, new, swaps[1] + tail, swaps[2])
        if name == "pop" and method and len(n.args) == 1 and self.src(n.args[0]) == "0":
            self.put("wrong-end", *self.span(n.args[0]), "", "It takes from the wrong end: `pop()` gives what came last, and what has waited longest is next.", 5)
        # what is wrapped around something
        gone = {"sqrt": "The root is missing", "abs": "The sign is not taken away", "log": "The logarithm is missing", "exp": "The exponential is missing", "set": "Values that occur twice are counted twice", "sorted": "It is never sorted", "log1p": None}.get(name)
        if gone and len(n.args) == 1 and not n.keywords and (not method or f.split(".")[0] in ("np", "math")):
            inner = self.src(n.args[0])
            top = self.above[-1] if self.above else None
            held = isinstance(n.args[0], (ast.BinOp, ast.UnaryOp, ast.Compare, ast.BoolOp)) and isinstance(top, (ast.BinOp, ast.UnaryOp, ast.Compare, ast.BoolOp, ast.Attribute, ast.Subscript))
            safe = f"({inner})" if held or isinstance(n.args[0], (ast.GeneratorExp, ast.IfExp, ast.Lambda, ast.Tuple)) else inner
            self.put("unwrapped", a, b, safe, f"{gone}: `{self.short(f)}` has to stand around `{self.short(inner)}`." if self.short(inner) else f"{gone}: `{self.short(f)}(…)` has to stand around it.", 4)
        if name in ("lower", "strip", "upper", "copy") and method and not n.args and name != "copy":
            on = self.src(n.func.value)
            words = {"lower": "Capitals count as other letters", "upper": "Small letters count as others", "strip": "Blanks at the ends are left in place"}[name]
            self.put("unwrapped", a, b, on, f"{words}: `.{name}()` is missing" + (f" after `{self.short(on)}`." if self.short(on) else "."), 4)
        # what is said by name
        for i, k in enumerate(n.keywords):
            ka, kb = self.spot(k.lineno, k.col_offset), self.spot(k.end_lineno, k.end_col_offset)
            v = self.src(k.value)
            cut = self.text.rfind(",", 0, ka) if (n.args or i) else ka
            end = kb if (n.args or i) else kb + (re.match(r"\s*,\s*", self.text[kb:]) or [""])[0].__len__()
            if k.arg == "axis" and v in ("0", "1", "-1", "2"):
                new = {"0": "1", "1": "0", "-1": "0", "2": "1"}[v]
                what = NOUN.get(name)
                gone = ", and the axis that is named is the one that goes away" if what and name != "cumsum" and not any(x.arg == "keepdims" for x in n.keywords) else ""
                says = f"The {what} is taken along the wrong axis" if what else "The pieces are put together along the wrong axis" if name in ("concatenate", "stack") else "It works along the wrong axis"
                self.put("wrong-axis", ka, kb, f"axis={new}", f"{says}: `axis={new}` has to be `axis={v}`{gone}.", 4)
            if k.arg == "keepdims" and v == "True":
                self.put("loses-an-axis", cut, end, "", f"The result loses an axis and is lined up with the wrong one: `keepdims=True` is missing in `{self.short(f)}`.", 5)
            if k.arg == "ddof" and v == "1":
                self.put("ddof", cut, end, "", "It divides by `n` where `n - 1` is meant: `ddof=1` is missing.", 4)
            if k.arg == "reverse" and v == "True":
                self.put("wrong-order", cut, end, "", "It is sorted the wrong way round: `reverse=True` is missing.", 4)
            if k.arg == "side" and v.strip("'\"") in ("left", "right"):
                q = v[0]
                left = v.strip("'\"") == "left"
                self.put("wrong-side", *self.span(k.value), f"{q}{'right' if left else 'left'}{q}", f"It comes to stand {'after' if left else 'before'} equal values, and has to stand {'before' if left else 'after'} them: the `side` has to be {v}.", 5)
            if k.arg == "last" and v == "False":
                self.put("wrong-end", cut, end, "", "It throws out the newest where the oldest has to go: `last=False` is missing.", 5)
        if f == "enumerate" and len(n.args) == 2 and self.src(n.args[1]) == "1":
            self.put("counts-from-0", self.span(n.args[0])[1], self.span(n.args[1])[1], "", "It counts from 0 where it has to count from 1: `enumerate` needs the 1 after the list.", 4)
        # two arguments, the wrong way round
        if name not in EITHER and len(n.args) >= 2 and not any(isinstance(x, ast.Starred) for x in n.args):
            for x, y in zip(n.args, n.args[1:]):
                if name == "where" and x is n.args[0]:
                    continue
                sx, sy = self.src(x), self.src(y)
                if sx == sy or max(len(sx), len(sy)) > 24 or not (alike(sx, sy) or (type(x) is type(y) and isinstance(x, ast.Name)) or name == "where"):
                    continue
                p, q = self.span(x)[0], self.span(y)[1]
                new = sy + self.text[self.span(x)[1] : self.span(y)[0]] + sx
                now = self.short(self.text[a:p] + new + self.text[q:b])
                self.put("swapped", p, q, new, f"Two arguments are swapped: `{now}` has to be `{self.short(self.src(n))}`." if now else f"Two arguments of `{f}` are swapped: `{sx}` comes before `{sy}`.", 4)
                break

    def bared(self, v):
        """What stands inside a copy."""
        if isinstance(v, ast.Subscript):
            return self.src(v.value)
        if isinstance(v, ast.Call) and v.args:
            return self.src(v.args[0])
        return self.src(v.func.value) if isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) else self.src(v)


def changes(text):
    walk = Changes(text)
    walk.tree = ast.parse(text)
    walk.visit(walk.tree)
    once = {}
    for m in walk.made:
        once.setdefault(text[: m["at"]] + m["new"] + text[m["at"] + len(m["old"]) :], m)
    return list(once.values())


if __name__ == "__main__":
    for line in sys.stdin:
        q = json.loads(line)
        try:
            made = changes(q["text"])
        except SyntaxError:
            made = []
        print(json.dumps({"ref": q["ref"], "made": made}), flush=True)
