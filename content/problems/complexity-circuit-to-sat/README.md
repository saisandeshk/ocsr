---
name: complexity-circuit-to-sat
title: Do two circuits always compute the same? (Tseitin's translation to SAT)
tags: [complexity, circuits, satisfiability]
difficulty: Mastery
---

## Statement

Somebody has replaced a part of an adder in a processor with a cheaper one. Does it still give the same sum for all inputs? For two numbers with 64 bits, there are $2^{128}$ inputs, too many to try. The makers of chips ask in another way: "is there an input for which the outputs differ?" They write the question as a list of clauses and give it to a SAT solver. If it finds nothing, that is a proof.

A *wire* has a number. The wires 1 to `inputs` are the inputs. Each gate makes the next wire, so gate 0 makes wire `inputs + 1`, gate 1 makes `inputs + 2` and so on. A gate is a tuple: `("and", a, b)`, `("or", a, b)`, `("xor", a, b)` or `("not", a)`, where `a` and `b` are earlier wires. A circuit is a pair `(gates, outputs)`, and `outputs` is a list of wires.

A *clause* is a tuple of literals, of which at least one has to be true. The literal `w` says "wire `w` is 1", and `-w` says "wire `w` is 0". Write

- `to_clauses(inputs, gates)`: a list of clauses that are all true exactly if every gate has the output that belongs to its inputs.
- `find_difference(inputs, first, second)`: takes two circuits with the same inputs and equally many outputs. It returns a list of `inputs` values `True` or `False` for which at least one output of the first differs from the output at the same place of the second, or `None` if there is no such input.

`solve(clauses)` is given: a small SAT solver. It returns a dictionary from wire to `True` or `False` that fulfills all clauses, or `None` if there is none. So is `adder(bits, join)`, a circuit that adds two numbers. `join` is the kind of gate that joins the two ways in which a carry can arise.

### Example

How many clauses say that the number of ones among 20 wires is odd? Then an adder for two numbers of 4 bits, in which the `or` for the carry is replaced.

```python
chain = [("xor", 1, 2)] + [("xor", 20 + i, 2 + i) for i in range(1, 19)]
print(len(chain), len(to_clauses(20, chain)) + 1, 2**19)
right = adder(4, "or")
print(find_difference(8, right, adder(4, "xor")))
print(find_difference(8, right, adder(4, "and")))
```

```text output
19 77 524288
None
[False, False, False, True, False, False, False, True]
```

77 clauses do the work of 524,288 that use the 20 wires only. An `xor` in place of the `or` makes no difference for any input: the two ways never happen together. With an `and`, the solver finds 8 + 8 as a case that goes wrong.

### Rules

- At most four clauses for each gate, and at most three literals in each clause. `to_clauses` uses no other wires than those of the circuit.
- The two inputs of a gate may be the same wire, and an output may be an input wire.
- Any input for which the circuits differ will do.
- An input that no gate and no output uses may be missing in the answer of `solve`. In the result it is `True` or `False`, too.
- `solve` needs an empty clause, `()`, for "this is impossible", and says `None` then.
- The circuits are not changed.

### Hints

<details>
<summary>Hint 1: forbid what is wrong</summary>

Say that a gate `c = a and b` has the inputs 1 and 0. Then `c` has to be 0. As a clause: "a is not 1, or b is not 0, or c is 0". How many clauses do you get if you do this for every row of the gate's table?

</details>

<details>
<summary>Hint 2: two circuits side by side</summary>

Both have the wires 1 to `inputs` in common. All other wires of the second need new numbers, behind the last wire of the first. By how much do they move? The inputs of its gates have to move as well, but only those that are not inputs of the circuit.

</details>

<details>
<summary>Hint 3: at least one difference</summary>

An `xor` of two outputs is 1 if they differ. Add one such gate for each pair of outputs. Which single clause says that at least one of them is 1?

</details>

## Theory

### Why new variables make the formula small

One could write the last output directly as a condition on the inputs. For the parity of $n$ wires, that needs $2^{n-1}$ clauses: each input with the wrong parity has to be forbidden, and a clause that leaves out one wire would forbid a right input together with a wrong one.

With a variable for each wire in between, every gate is described on its own, by the few wires that it touches. So the length grows in proportion to the number of gates. For 20 wires, that is 77 clauses in place of 524,288.

The clauses for the gates have one solution for each input: the values that really flow through the circuit. Nothing is added and nothing is lost. The one clause at the end picks those with a difference.

### Why every problem in NP fits into this form

A problem is in NP if a proposed answer can be checked by a program in $T$ steps, where $T$ is a power of the length. Unroll the program: the memory after each step depends on the memory before it by a small circuit that is always the same. With $T$ of them in a row, one gets a circuit with about $T^2$ gates. Its inputs are the bits of the proposed answer, and its output says whether the check succeeds. "Is there an answer that passes?" is now a question to a SAT solver.

This is the idea behind the theorem of Cook and Levin. It is why SAT stands at the beginning of all [reductions](complexity-sat-to-graph).

## Explanation

Each row of a gate's table gives one clause. The usual lists are shorter: for `and`, three clauses are enough, as two rows can be put together. The solver does not mind the fourth.

The renumbering is where mistakes hide. If the wires of the second circuit keep their numbers, one variable stands for two wires, and the clauses contradict each other. Then the solver says `None`, which looks like a proof that the circuits are the same. So test such a tool with circuits that do differ.

`solve` sets one variable after the other and draws all conclusions before it guesses again. You can [write one yourself](verify-dpll). Modern solvers also learn a new clause from each dead end, and handle millions of clauses. Two adders are a pleasant case, since they have many wires in common that can be shown to be equal one after the other. Two multipliers of different design are still hard, for the best of them too.

## Afterwards

<details>
<summary>How do you ask a SAT solver whether two circuits compute the same?</summary>

Give both the same inputs, compare each pair of outputs with an xor, and ask for an input for which at least one xor is 1. If there is none, they are the same for all inputs.

</details>

<details>
<summary>Why does Tseitin's translation give each wire a variable of its own?</summary>

Then each gate needs only a few short clauses, and the formula grows in proportion to the circuit. Without them it can grow exponentially.

</details>

<details>
<summary>The solver says that there is no difference. What else could be the reason, apart from equal circuits?</summary>

Clauses that contradict each other by mistake, for example when two wires got the same number. A pair of circuits that is known to differ shows it.

</details>
