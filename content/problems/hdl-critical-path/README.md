---
name: hdl-critical-path
title: When is the answer of a circuit right? (critical path)
tags: [hardware, verilog, graphs]
difficulty: Intermediate
---

## Statement

A program does one thing after the other. The gates of a circuit all work at once and all the time. When an input changes, the change runs through the gates, and for a moment some wires are still wrong. How long that lasts decides how fast the clock of the chip may tick.

A circuit is given as a *net list*, a dictionary with one entry for each gate. The key is the wire that the gate drives. The value says which kind of gate it is and which wires go in. Here is a switch that lets `a` through if `s` is 0, and `b` if it is 1, in Verilog and as a net list:

```verilog
assign out = (a & ~s) | (b & s);
```

```python
{"out": ("or", "left", "right"), "left": ("and", "a", "off"),
 "right": ("and", "b", "s"), "off": ("not", "s")}
```

The entries may stand in any order, as in Verilog. There are four kinds: `"and"`, `"or"` and `"xor"` with two inputs, and `"not"` with one.

Write two functions.

- `settle(gates, inputs)`: `inputs` gives the bit, 0 or 1, of each wire that no gate drives. Return a dictionary with the bits of *all* wires, once nothing changes any more.
- `critical_path(gates, delays)`: `delays` says how long each kind of gate takes. All inputs are there at the time 0. A gate has its answer when its latest input has come and its own delay has passed. Return two things: the time at which the last wire is right, and the list of the wires that lead to it, from an input over the latest input of each gate to this last wire.

`ripple_adder(bits)` is given. It adds two numbers as one does on paper, with a carry from place to place.

### Example

6 + 7 with 4 bits. Then the critical path, if each gate takes one step.

```python
gates = ripple_adder(4)
inputs = {"a0": 0, "a1": 1, "a2": 1, "a3": 0, "c0": 0}
inputs |= {"b0": 1, "b1": 1, "b2": 1, "b3": 0}
wires = settle(gates, inputs)
print([wires[f"s{i}"] for i in (3, 2, 1, 0)])

one = {"and": 1, "or": 1, "xor": 1, "not": 1}
for bits in (1, 4, 64):
    print(bits, critical_path(ripple_adder(bits), one)[0])
print(critical_path(gates, one)[1])
```

```text output
[1, 1, 0, 1]
1 3
4 9
64 129
['a0', 'half0', 'pass0', 'c1', 'pass1', 'c2', 'pass2', 'c3', 'pass3', 'c4']
```

The answer is 1101, which is 13. With 64 bits, the last carry is right after 129 steps. It has to pass every single place.

### Rules

- If several inputs of a gate come equally late, the path goes through the one that the gate names first. If several wires are the last ones, the path ends at the one that comes first in `gates`.
- An input counts as a wire of the path. Its time is 0.
- A circuit in which a gate waits for its own answer, over any number of other gates, raises a `ValueError` in both functions.
- There may be 20,000 gates in a row. Python stops a function that calls itself more than about 1,000 times.
- There is at least one gate. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: in which order?</summary>

A gate can be computed once all wires that go into it are known. Such an order of the gates has a name: topological. The standard library has `graphlib.TopologicalSorter`. It takes a dictionary from each thing to those that must come before it. What does it raise if there is a ring?

</details>

<details>
<summary>Hint 2: both functions are the same walk</summary>

One carries a bit from gate to gate, and the other a time. The time of a wire is the largest time of the inputs of its gate, plus the delay of the gate.

</details>

<details>
<summary>Hint 3: the way back</summary>

Note for each driven wire which input was the latest. Then begin at the last wire and follow the notes until you are at a wire that no gate drives. `max` with a `key` returns the first one of several that are equal.

</details>

## Theory

### The path decides about the clock

In a chip, the inputs of such a circuit come out of registers, and its answer goes into others. All of them [take their new values at the tick of a clock](hdl-clock-edge). Between two ticks, everything must have settled. So the shortest time between two ticks is the time of the critical path, plus a little for the registers.

If a gate takes 20 picoseconds, 129 gates in a row take 2.6 nanoseconds, and the clock cannot be faster than 390 MHz. A single long path slows down the whole chip, however quick all others are.

### Why the carry is slow

In each place of the adder, the carry that comes in goes through an `and` and an `or`, and is then the carry of the next place. The very first one also needs an `xor` before it. That makes $2n + 1$ for $n$ bits.

Real adders do not wait. They compute for blocks of places at once whether a block makes a carry by itself, and whether it would pass one on. Two blocks can be joined to a larger one with a few gates, and so the answer for all places is there after about $\log_2 n$ rounds.

## Explanation

The net list is a graph, and the order in it is made by `TopologicalSorter`. Its error for a ring, `CycleError`, is a kind of `ValueError`, so nothing has to be caught. The inputs appear in the sorted order too, because they stand behind some gate, and are left out.

With a function that calls itself for each input one gets the same, if every wire is remembered. Without remembering, a wire that goes into two gates is computed twice. If that happens 64 times on the way back to the inputs, the work doubles 64 times, and the program does not end.

A ring of gates is not always a mistake. Two `nor` gates that feed each other hold a bit, and that is how memory begins. But a tool that makes chips cannot say when such a thing has settled. So it reports a "combinational loop", and one uses the registers that are there for this purpose.

What you have written is called *static timing analysis*. It never asks which bits go in. The path that it finds may be one that no input ever uses, and then the clock could tick a little faster. Trying all inputs would be right, and with 128 of them it is hopeless.

In an FPGA there are no single gates. The tool packs them into small tables with, for example, six inputs. The way between two tables often takes longer than the table itself, and there is a special fast wire for the carry.

## Afterwards

<details>
<summary>What is the critical path of a circuit, and what does it decide?</summary>

The chain of gates from an input to the wire that is right last of all. Its time is the shortest one between two ticks of the clock.

</details>

<details>
<summary>Why does an adder that works as on paper get slower with more bits?</summary>

The carry of the last place depends on that of the place before, and so on back to the first. It passes through two gates in each place.

</details>

<details>
<summary>Why does the order of the lines not matter in a description of gates?</summary>

All gates work at the same time, all the time. A line says what is connected with what, and not what is done next.

</details>
