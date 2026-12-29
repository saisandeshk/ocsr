---
name: hdl-clock-edge
title: All registers change at the same moment (a clock edge)
tags: [hardware, verilog, simulation]
difficulty: Intermediate
---

## Statement

Gates forget. What a circuit remembers is kept in *registers*, and all of them take a new value at the same moment: at the tick of a clock. Between two ticks, the [gates](hdl-critical-path) compute from the old values what the new ones will be. In Verilog, `<=` says exactly that:

```verilog
always @(posedge clk) begin
  a <= b;
  b <= a;      // the two swap
end
```

With two ordinary assignments, one after the other, both would end up with the value of `b`.

First write the clock. `run(rules, start, inputs)` takes

- `rules`, a dictionary from the name of a register to a function `rule(registers, wires)`. It gets all registers as they were *before* the tick and the inputs at this tick, both as dictionaries, and returns the new value of its register,
- `start`, the values of all registers at the beginning,
- `inputs`, a list with one dictionary for each tick.

It returns a list with the values of all registers after each tick, one dictionary for each.

Then use it for a circuit that every board with a button needs. When a button is pressed, its metal bounces, and the pin jumps between 0 and 1 for some milliseconds. `button(ticks)` returns the pair `(rules, start)` of a circuit that makes one clean pulse of it. Its input is `"pin"`. It has five registers, all 0 at the start:

- `s0` takes the pin, and `s1` takes `s0`. Everything else looks only at `s1`.
- `level` is the state of the button that the circuit believes in. It takes the value of `s1` as soon as `s1` has been different from it at `ticks` ticks in a row.
- `count` is the number of ticks in a row, up to now, at which `s1` was different from `level`. It goes back to 0 if they are equal, and also when `level` changes.
- `pulse` becomes 1 at the tick at which `level` goes from 0 to 1, and 0 at every other tick.

### Example

A pin that bounces, is held, and bounces again when the button is let go. The button counts after three equal ticks.

```python
pins = [0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0]
states = run(*button(3), [{"pin": p} for p in pins])
print("pin  ", *pins)
for name in ("s1", "count", "level", "pulse"):
    print(name.ljust(5), *[s[name] for s in states])
```

```text output
pin   0 1 0 1 1 0 1 1 1 1 1 0 1 0 0 0 0 0 0
s1    0 0 1 0 1 1 0 1 1 1 1 1 0 1 0 0 0 0 0
count 0 0 0 1 0 1 2 0 1 2 0 0 0 1 0 1 2 0 0
level 0 0 0 0 0 0 0 0 0 0 1 1 1 1 1 1 1 0 0
pulse 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0
```

The pin rises four times. The pulse comes once.

### Rules

- A register without a rule keeps its value.
- The order of the rules in the dictionary means nothing.
- `start` is not changed. The dictionaries in the result are independent of it.
- `ticks` is at least 1. With 1, `level` follows `s1` one tick later.
- The new values of `level`, `count` and `pulse` are computed from the *old* values of all registers, as for every rule.

### Hints

<details>
<summary>Hint 1: when may the old values go?</summary>

If you write the new value of `a` into the dictionary at once, the rule of `b` sees it. How long do you have to keep the old values, and where do the new ones go meanwhile?

</details>

<details>
<summary>Hint 2: one question for three registers</summary>

`level`, `count` and `pulse` all ask whether this is the tick at which `level` changes. Say it once, in terms of `s1`, `level` and `count` before the tick. `count` counts from 0: what does it show when `ticks - 1` ticks have passed and this is the last one?

</details>

## Theory

### Why everything has to happen at once

Think of a row of people who each hold a card. At a clap, everybody takes the card of the left neighbor. All cards move on by one place. If they did it one after the other, from left to right, the first card would run through the whole row in a single clap.

That is the difference between a chain of registers and a wire. A program that simulates the chain with `s0 = pin; s1 = s0` has built a wire.

### Why the pin goes through two registers

The pin does not know the clock. It may change at the very moment of a tick, and then the register that catches it can hang between 0 and 1 for a while. This is called *metastability*. It nearly always ends within one tick, on one side or the other. So nobody looks at `s0`, and `s1` takes its value one tick later, when it has settled.

If two parts of a circuit looked at the pin directly, one could see a 0 and the other a 1, at the same tick.

## Explanation

In `run`, the new values are collected in a dictionary of their own, and only when all rules have been asked does it take the place of the old one. That one line is what makes the order of the rules meaningless.

The rules are a direct picture of the Verilog:

```verilog
wire last = (s1 != level) && (count == TICKS - 1);
always @(posedge clk) begin
  s0    <= pin;
  s1    <= s0;
  count <= (s1 == level || last) ? 0 : count + 1;
  level <= last ? s1 : level;
  pulse <= last && s1;
end
```

A frequent mistake is to compute `pulse` from the new `level`: "it is 1 now and was 0 before". But no register can see the new value of another one at the same tick. Either the pulse comes one tick later, or one asks for the *reason* why `level` is going to change, as `last` does.

Verilog also has the ordinary assignment `=`, which works line by line. The rule that everybody learns: `<=` in blocks with a clock, `=` in blocks that describe only gates. If one mixes them up, the simulation can depend on the order of two blocks, and differ from the chip.

On a real board with a clock of 50 MHz, `ticks` would be about 500,000. That is a hundredth of a second, and longer than most buttons bounce.

## Afterwards

<details>
<summary>What does "a <= b; b <= a;" do in a block with a clock, and why?</summary>

It swaps the two. All right sides are computed from the values before the tick, and then all registers change at once.

</details>

<details>
<summary>Why does a signal from outside go through two registers before it is used?</summary>

It may change at the moment of a tick, and the first register can then hang between 0 and 1 for a while. One tick later it has settled, and the second one takes a clean value.

</details>

<details>
<summary>A register should be 1 for one tick when another one goes from 0 to 1. What must its rule look at?</summary>

At the reason why the other one is going to change. Its new value is not visible yet at that tick.

</details>
