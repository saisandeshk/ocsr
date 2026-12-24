// Which lesson explains an error. The first entry that fits wins, so the particular stands before the general.
// A pattern is tried on "source code message", for example "gcc -Wreturn-type control reaches end of non-void function"
// or "postgres 42803 column … must appear in the GROUP BY clause", and on "crash c Stack overflow. `f` called itself …".
import type { Problem, RunState } from "../../../../shared/types";

/** `title` is what the lesson explains, `many` when it is a plural, `ref` is course/anchor, `lesson` its number and title. */
export type Hint = {
  when: RegExp | ((p: Problem) => boolean);
  title: string;
  ref: string;
  lesson: string;
  many?: boolean;
};
const from =
  (course: string) =>
  (when: Hint["when"], title: string, anchor: string, lesson: string, many?: boolean): Hint => ({
    when,
    title,
    ref: `${course}/${anchor}`,
    lesson,
    ...(many ? { many } : {}),
  });
const c = from("computer-systems");
const py = from("building-ml-software");
const dsa = from("data-structures-and-algorithms");
const rs = from("rust");
const sql = from("databases");

export const hints: Hint[] = [
  /* What a sanitizer, or the crash itself, says about a C program */
  c(
    /^(?:crash c(?:pp)?|asan|run) .*Heap buffer (?:over|under)flow/,
    "Heap buffer overflow",
    "addresssanitizer",
    "6.6 AddressSanitizer",
  ),
  c(
    /^(?:crash c(?:pp)?|asan) .*Use after free/,
    "Use after free",
    "common-memory-bugs-in-c",
    "6.5 Common Memory Bugs in C",
  ),
  c(
    /^(?:crash c(?:pp)?|asan) .*(?:Double free|Free of memory|Invalid free|Mismatched allocation)/,
    "What may be freed, and when,",
    "dynamic-memory-malloc-and-free",
    "4.7 Dynamic Memory: malloc and free",
  ),
  c(
    /^(?:crash c(?:pp)?|asan) .*Memory leak/,
    "Memory leaks",
    "common-memory-bugs-in-c",
    "6.5 Common Memory Bugs in C",
    true,
  ),
  c(
    /after its function returned|outside its block|-Wreturn-local-addr|-Wdangling-pointer/,
    "Pointers that dangle",
    "returning-pointers-and-pointers-that-dangle",
    "3.4 Returning Pointers, and Pointers That Dangle",
    true,
  ),
  c(
    /^(?:crash c(?:pp)?|run) .*Stack buffer overflow|^(?:crash c(?:pp)?|run) .*Buffer overflow\./,
    "Stack protection",
    "defending-against-buffer-overflows",
    "9.10 Defending Against Buffer Overflows",
  ),
  c(
    /^asan .*(?:Stack|Global) buffer (?:over|under)flow|^crash c(?:pp)? (?:Stack|Global) buffer/,
    "An array overflow",
    "addresssanitizer",
    "6.6 AddressSanitizer",
  ),
  c(
    /^(?:crash c(?:pp)?|run|asan) .*Stack overflow.*called itself/,
    "Recursion that never ends",
    "recursion-in-c",
    "2.8 Recursion in C",
  ),
  c(
    /^(?:crash c(?:pp)?|run) .*Stack overflow/,
    "The stack and its limit",
    "the-run-time-stack",
    "9.1 The Run-Time Stack",
  ),
  c(
    /^(?:crash c(?:pp)?|tsan) .*(?:Data race)/,
    "Data races",
    "shared-variables-and-races",
    "18.5 Shared Variables and Races",
    true,
  ),
  c(/^(?:crash c(?:pp)?|tsan) .*(?:Lock-order|deadlock)/i, "Deadlock", "deadlock", "18.13 Deadlock"),
  c(
    /^ubsan .*signed integer overflow|^gcc -W(?:integer-overflow|overflow) /i,
    "Integer overflow",
    "integer-addition-negation-and-overflow",
    "7.8 Integer Addition, Negation and Overflow",
  ),
  c(
    /^ubsan .*shift|^gcc -Wshift/i,
    "How far a value may be shifted",
    "logical-operators-and-shifts",
    "7.4 Logical Operators and Shifts",
  ),
  c(/^ubsan .*misaligned/i, "Alignment", "structures-unions-and-alignment", "9.7 Structures, Unions and Alignment"),
  c(
    /^(?:ubsan|crash c(?:pp)?|run) .*(?:divi(?:ded|sion) by (?:zero|`)|divided an integer by zero)|^gcc -Wdiv-by-zero/i,
    "Integer division",
    "expressions-and-operators",
    "1.5 Expressions and Operators",
  ),
  c(
    /^ubsan .*null pointer|^(?:crash c(?:pp)?|run|asan) .*(?:is null|null pointer)|^gcc -Wnonnull/i,
    "The null pointer",
    "pointer-variables-address-of-and-indirection",
    "3.2 Pointer Variables, Address-of and Indirection",
  ),
  c(
    /^(?:crash c(?:pp)?|run) .*can only be read/,
    "Memory that can only be read",
    "one-address-space-per-process-with-protection",
    "14.3 One Address Space per Process, with Protection",
  ),
  c(
    /^(?:crash c(?:pp)?|run) .*is \S+, outside|^(?:crash c(?:pp)?|run) .*The index \S+ is outside|^ubsan .*out of bounds|^gcc -Warray-bounds/,
    "Indexes and the end of an array",
    "arrays",
    "2.5 Arrays",
    true,
  ),
  c(
    /^(?:crash c(?:pp)?|run) .*Bus error/,
    "Bus errors in mapped files",
    "memory-mapping-and-mmap",
    "14.8 Memory Mapping and mmap",
    true,
  ),
  c(
    /^(?:crash c(?:pp)?|run) .*Failed assertion/,
    "assert",
    "errors-errno-assert-and-exit-status",
    "5.9 Errors: errno, assert and Exit Status",
  ),
  c(
    /^(?:crash c(?:pp)?|run) .*Damaged heap/,
    "How a heap gets damaged",
    "common-memory-bugs-in-c",
    "6.5 Common Memory Bugs in C",
  ),
  c(
    /^(?:crash c(?:pp)?|run) .*SIGPIPE/,
    "Writing to a pipe nobody reads",
    "pipes-and-redirection",
    "13.7 Pipes and Redirection",
  ),
  c(
    /^(?:crash (?:c|cpp|asm)|run) .*Forbidden instruction/,
    "User mode and kernel mode",
    "exceptions-when-control-jumps-elsewhere",
    "13.1 Exceptions: When Control Jumps Elsewhere",
  ),
  c(
    /^(?:crash c(?:pp)?|run|asan) .*Segmentation fault/,
    "What makes a segmentation fault",
    "one-address-space-per-process-with-protection",
    "14.3 One Address Space per Process, with Protection",
  ),
  c(/^ubsan /, "Undefined behavior", "undefined-behavior", "6.2 Undefined Behavior"),

  /* What gcc and the linker say */
  c(
    /^linker undefined-reference/,
    "How the linker looks for a name",
    "symbols-and-symbol-tables",
    "12.3 Symbols and Symbol Tables",
  ),
  c(
    /^linker multiple-definition/,
    "A name defined twice",
    "resolving-duplicate-symbols",
    "12.4 Resolving Duplicate Symbols",
  ),
  c(
    /^gcc .*implicit declaration of function/,
    "Declaring a function before its use",
    "defining-and-calling-functions",
    "2.6 Defining and Calling Functions",
  ),
  c(
    /^gcc .*(?:undeclared|was not declared in this scope)/,
    "Where a name is known",
    "scope-lifetime-and-program-organization",
    "2.9 Scope, Lifetime and Program Organization",
  ),
  c(
    /^gcc -Wformat/,
    "printf and scanf",
    "printing-and-reading-printf-and-scanf",
    "1.4 Printing and Reading: printf and scanf",
  ),
  c(
    /^gcc -W(?:maybe-)?uninitialized/,
    "What a variable holds before you set it",
    "variables-types-and-assignment",
    "1.3 Variables, Types and Assignment",
  ),
  c(
    /^gcc -Wsign-compare/,
    "Comparing signed with unsigned",
    "signed-and-unsigned-conversions",
    "7.6 Signed and Unsigned Conversions",
  ),
  c(
    /^gcc -W(?:implicit-fallthrough|switch)/,
    "switch and break",
    "making-decisions-if-and-switch",
    "1.6 Making Decisions: if and switch",
  ),
  c(
    /^gcc .*suggest parentheses around assignment/,
    "= and == in a condition",
    "making-decisions-if-and-switch",
    "1.6 Making Decisions: if and switch",
  ),
  c(
    /^gcc -Wsizeof-(?:array-argument|pointer)/,
    "What sizeof sees of an array argument",
    "passing-arrays-to-functions",
    "2.7 Passing Arrays to Functions",
  ),
  c(
    /^gcc .*(?:discards ‘const’|discarded-qualifiers|read-only (?:variable|location|parameter))/,
    "const",
    "pointers-to-pointers-and-const",
    "3.8 Pointers to Pointers and const",
  ),
  c(
    /^gcc .*(?:incompatible.pointer|makes (?:pointer|integer) from)/,
    "What a pointer's type means",
    "pointer-variables-address-of-and-indirection",
    "3.2 Pointer Variables, Address-of and Indirection",
  ),
  c(
    /^gcc .*(?:incomplete type|invalid use of undefined type|storage size of)/,
    "Incomplete types",
    "modules-information-hiding-and-abstract-data-types",
    "5.6 Modules, Information Hiding and Abstract Data Types",
    true,
  ),
  c(
    /^gcc -W(?:conversion|float-conversion|sign-conversion)/,
    "What a conversion can lose",
    "type-conversions-casts-and-typedef",
    "2.4 Type Conversions, Casts and typedef",
  ),
  c(
    /^gcc .*(?:too (?:few|many) arguments to function|conflicting types for)/,
    "Functions and their arguments",
    "defining-and-calling-functions",
    "2.6 Defining and Calling Functions",
    true,
  ),
  c(
    /^gcc -W(?:use-after-free|free-nonheap-object|mismatched-dealloc)/,
    "What may be freed, and when,",
    "dynamic-memory-malloc-and-free",
    "4.7 Dynamic Memory: malloc and free",
  ),
  c(
    /^gcc -W(?:stringop|restrict)/,
    "Copying strings without writing past the end",
    "reading-and-writing-strings-safely",
    "4.2 Reading and Writing Strings Safely",
  ),
  c(
    /^gcc -W(?:return-type|unused)/,
    "What the compiler warns about",
    "compiler-warnings-are-free-bug-reports",
    "6.1 Compiler Warnings Are Free Bug Reports",
  ),
  c(/^make /, "Writing a Makefile", "building-with-make", "5.4 Building with make"),

  /* Python */
  py(
    /^(?:python|crash python) UnboundLocalError/,
    "Why assigning makes a name local",
    "names-scopes-and-binding",
    "1.2 Names, Scopes and Binding",
  ),
  py(
    /^(?:python|crash python) NameError/,
    "Where Python looks for a name",
    "names-scopes-and-binding",
    "1.2 Names, Scopes and Binding",
  ),
  dsa(
    /^(?:python|crash python) RecursionError/,
    "Recursion and its base case",
    "recursion-from-first-principles",
    "1.9 Recursion From First Principles",
  ),
  py(
    /^(?:python|crash python) TypeError.*unhashable/,
    "What makes an object hashable",
    "the-data-model-making-objects-behave-like-built-ins",
    "2.2 The Data Model: Making Objects Behave Like Built-ins",
  ),
  py(
    /^(?:python|crash python) TypeError.*(?:positional argument|keyword argument|multiple values for)/,
    "How arguments reach parameters",
    "functions-as-values-arguments-defaults-and-closures",
    "1.3 Functions as Values: Arguments, Defaults and Closures",
  ),
  py(
    /^(?:python|crash python) TypeError.*(?:not iterable|not an iterator)/,
    "What a for loop asks of an object",
    "iteration-the-protocol-behind-for-loops",
    "1.5 Iteration: The Protocol Behind for Loops",
  ),
  py(
    /^(?:python|crash python) (?:TypeError|AttributeError).*NoneType/,
    "None, and what a name refers to,",
    "everything-is-an-object-identity-type-and-value",
    "1.1 Everything Is an Object: Identity, Type and Value",
  ),
  py(
    /^(?:python|crash python) TypeError.*(?:unsupported operand|not supported between|not subscriptable|not callable|has no len)/,
    "How operators find their methods",
    "the-data-model-making-objects-behave-like-built-ins",
    "2.2 The Data Model: Making Objects Behave Like Built-ins",
  ),
  py(
    /^(?:python|crash python) AttributeError/,
    "Where an attribute comes from",
    "classes-and-instances-what-self-really-is",
    "2.1 Classes and Instances: What self Really Is",
  ),
  py(/^(?:python|crash python) ValueError.*(?:broadcast|shapes)/, "Broadcasting", "broadcasting", "6.4 Broadcasting"),
  py(
    /^(?:python|crash python) (?:ValueError|RuntimeError).*(?:matmul|mat1 and mat2)/,
    "Shapes in a matrix product",
    "matrix-multiplication-batched",
    "6.7 Matrix Multiplication, Batched",
    true,
  ),
  py(
    /^(?:python|crash python) (?:ImportError|ModuleNotFoundError)/,
    "How import finds a module",
    "modules-packages-and-the-import-system",
    "2.8 Modules, Packages and the Import System",
  ),
  py(
    /^(?:python|crash python) (?:StopIteration|StopAsyncIteration)/,
    "The end of an iterator",
    "iteration-the-protocol-behind-for-loops",
    "1.5 Iteration: The Protocol Behind for Loops",
  ),
  dsa(
    /^(?:python|crash python) IndexError/,
    "Indexes and the end of a list",
    "static-arrays-contiguous-memory-and-index-arithmetic",
    "4.1 Static Arrays: Contiguous Memory and Index Arithmetic",
    true,
  ),
  dsa(
    /^(?:python|crash python) KeyError/,
    "How a dict finds a key",
    "how-real-hash-tables-are-built-python-dict-java-hashmap-robin-hood-swiss-tables",
    "6.7 How Real Hash Tables Are Built (Python dict, Java HashMap, Robin Hood, Swiss Tables)",
  ),
  dsa(
    /^(?:python|crash python) Unicode\w+Error/,
    "How text becomes bytes",
    "strings-characters-encodings-unicode-and-immutability",
    "4.4 Strings: Characters, Encodings, Unicode, and Immutability",
  ),
  py(
    /^(?:python|crash python) AssertionError/,
    "Assertions and tests",
    "unit-tests-a-test-runner-of-your-own-then-pytest",
    "3.2 Unit Tests: A Test Runner of Your Own, Then pytest",
    true,
  ),
  py(
    /^(?:python|crash python) FrozenInstanceError/,
    "Frozen dataclasses",
    "dataclasses-enums-and-immutable-configuration",
    "2.6 Dataclasses, Enums and Immutable Configuration",
    true,
  ),
  py(
    /^(?:python|crash python) (?:ValueError|ZeroDivisionError|FileNotFoundError|RuntimeError)/,
    "Raising and catching exceptions",
    "errors-and-exceptions-as-part-of-an-interface",
    "2.7 Errors and Exceptions as Part of an Interface",
  ),

  /* Rust */
  rs(/^rustc E0382/, "What a move is", "move-semantics", "1.4 Move Semantics"),
  rs(/^rustc E0507/, "Moving out of a borrow", "move-semantics", "1.4 Move Semantics"),
  rs(
    /^rustc E0(?:499|502)/,
    "Shared or mutable, never both,",
    "borrowing-and-the-aliasing-rule",
    "2.2 Borrowing and the Aliasing Rule",
  ),
  rs(/^rustc E0596/, "Borrowing as mutable", "borrowing-and-the-aliasing-rule", "2.2 Borrowing and the Aliasing Rule"),
  rs(
    /^rustc E0(?:505|506|716)/,
    "How long a borrow lasts",
    "how-the-borrow-checker-actually-works",
    "2.6 How the Borrow Checker Actually Works",
  ),
  rs(
    /^rustc E0597/,
    "What a lifetime is",
    "lifetimes-part-1-what-they-actually-are",
    "2.3 Lifetimes, Part 1: What They Actually Are",
  ),
  rs(
    /^rustc E0515/,
    "Returning a borrow of a local",
    "when-the-borrow-checker-says-no",
    "2.8 When the Borrow Checker Says No",
  ),
  rs(
    /^rustc E0(?:106|621)|^rustc .*lifetime may not live long enough/,
    "When a lifetime must be written",
    "lifetimes-part-2-elision",
    "2.4 Lifetimes, Part 2: Elision",
  ),
  rs(/^rustc E0004/, "Matching every case", "pattern-matching", "3.3 Pattern Matching"),
  rs(/^rustc E0373/, "What a closure captures", "closures", "5.1 Closures"),
  rs(
    /^rustc E0277.*(?:sent|shared) between threads/,
    "Send and Sync",
    "fearless-concurrency-send-and-sync",
    "8.1 Fearless Concurrency: Send and Sync",
  ),
  rs(
    /^rustc E0277.*`\?`/,
    "The ? operator",
    "the--operator-and-error-conversion",
    "6.2 The ? Operator and Error Conversion",
  ),
  rs(/^rustc E0(?:277|599|369)/, "What a trait promises", "traits", "4.1 Traits"),
  rs(
    /^rustc E0038/,
    "Which traits can be a dyn",
    "trait-objects-and-dynamic-dispatch",
    "4.3 Trait Objects and Dynamic Dispatch",
  ),
  rs(
    /^rustc E0117/,
    "The orphan rule",
    "coherence-the-orphan-rule-and-the-newtype-pattern",
    "4.5 Coherence, the Orphan Rule, and the Newtype Pattern",
  ),
  rs(
    /^rustc E0(?:603|616|433|432)/,
    "What a module shows",
    "modules-crates-and-visibility",
    "13.1 Modules, Crates, and Visibility",
  ),
  rs(/^rustc E0133/, "What unsafe allows", "the-unsafe-contract", "10.1 The Unsafe Contract"),
  rs(
    /^(?:rust|crash rust) .*already (?:mutably )?borrowed/,
    "RefCell and its checks",
    "interior-mutability",
    "2.7 Interior Mutability",
  ),
  rs(
    /^(?:rust|crash rust) .*(?:on a `None` value|on an `Err` value)/,
    "Errors as values",
    "errors-as-values",
    "6.1 Errors as Values",
    true,
  ),
  rs(
    /^(?:rust|crash rust) .*char boundary/,
    "How a String holds its characters",
    "vec-string-and-growth",
    "7.2 Vec, String, and Growth",
  ),
  rs(
    (p) => p.source === "rustc" && p.severity === "error",
    "How to read this message",
    "how-to-read-rust-error-messages",
    "1.2 How to Read Rust Error Messages",
  ),

  /* PostgreSQL, by SQLSTATE where it says enough */
  sql(
    /^postgres 42803 .*aggregate functions are not allowed/,
    "Why WHERE cannot see an aggregate",
    "the-logical-order-of-a-select",
    "3.2 The Logical Order of a SELECT",
  ),
  sql(
    /^postgres 42803/,
    "What may stand beside GROUP BY",
    "grouping-and-aggregation-in-depth",
    "3.5 Grouping and Aggregation in Depth",
  ),
  sql(
    /^postgres 42P20/,
    "Window functions",
    "window-functions-1-partitions-ordering-and-ranking",
    "3.6 Window Functions 1: Partitions, Ordering and Ranking",
    true,
  ),
  sql(
    /^postgres 42P19/,
    "Recursive queries",
    "common-table-expressions-and-recursive-queries",
    "3.8 Common Table Expressions and Recursive Queries",
    true,
  ),
  sql(
    /^postgres 42703/,
    "Which names each clause can see",
    "the-logical-order-of-a-select",
    "3.2 The Logical Order of a SELECT",
  ),
  sql(
    /^postgres (?:42702|42P01 .*(?:missing FROM|invalid reference))/,
    "Naming the tables of a join",
    "joins-in-sql-step-by-step",
    "3.3 Joins in SQL Step by Step",
  ),
  sql(/^postgres 23503/, "Foreign keys", "integrity-constraints", "2.3 Integrity constraints", true),
  sql(/^postgres (?:23505|42830)/, "What makes a key", "keys", "2.2 Keys"),
  sql(/^postgres 23514/, "CHECK constraints", "integrity-constraints", "2.3 Integrity constraints", true),
  sql(
    /^postgres 23502/,
    "NULL, and columns that refuse it,",
    "null-and-three-valued-logic",
    "2.8 NULL and three-valued logic",
  ),
  sql(
    /^postgres 23P01/,
    "Exclusion constraints",
    "modeling-patterns-1-parties-history-and-state",
    "4.12 Modeling Patterns 1: Parties, History and State",
    true,
  ),
  sql(/^postgres 21000/, "Subqueries that return one row", "subqueries", "3.4 Subqueries", true),
  sql(
    /^postgres (?:22003|22001)/,
    "How much a type can hold",
    "data-types-that-bite-1-numbers-text-and-collations",
    "3.11 Data Types That Bite 1: Numbers, Text and Collations",
  ),
  sql(
    /^postgres (?:22007|22008|22P02 .*(?:date|time|json|uuid|enum|array|range))/,
    "Dates, JSON, UUIDs and enums",
    "data-types-that-bite-2-time-json-uuids-arrays-and-enums",
    "3.12 Data Types That Bite 2: Time, JSON, UUIDs, Arrays and Enums",
    true,
  ),
  sql(
    /^postgres (?:42883|42804|22P02)/,
    "What converts to what",
    "data-types-that-bite-1-numbers-text-and-collations",
    "3.11 Data Types That Bite 1: Numbers, Text and Collations",
  ),
  sql(
    /^postgres (?:25P02|25P01|40001)/,
    "What a transaction is",
    "what-a-transaction-is",
    "10.1 What a Transaction Is",
  ),
  sql(/^postgres 42601/, "How PostgreSQL reads a statement", "the-life-of-a-query", "8.1 The life of a query"),
];

/** The lesson for how a run ended. The crash is asked first, then errors, then warnings. */
export function hintFor(s: Pick<RunState, "lang" | "crash" | "problems">): Hint | null {
  const list = s.problems || [];
  const line = (p: Problem) => `${p.source} ${p.code || ""} ${p.message}`.replace(/\s+/g, " ").slice(0, 600);
  if (s.crash) {
    const t = `crash ${s.lang} ${s.crash.what}. ${s.crash.why || ""}`.replace(/\s+/g, " ");
    const h = hints.find((x) => x.when instanceof RegExp && x.when.test(t));
    if (h) return h;
  }
  for (const severity of ["error", "warning"])
    for (const p of list)
      if (p.severity === severity) {
        const t = line(p);
        const h = hints.find((x) => (x.when instanceof RegExp ? x.when.test(t) : x.when(p)));
        if (h) return h;
      }
  return null;
}
