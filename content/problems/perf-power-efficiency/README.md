---
name: perf-power-efficiency
title: A slower clock, half the energy, and nearly as fast
tags: [performance, energy]
difficulty: Intermediate
---

## Statement

Large data centers are no longer limited by how many chips they can buy, but by how much electricity they get. So it counts how much energy an answer takes. A chip can be told to run at a lower clock. Then everything takes longer, and it needs far less power. Whether that saves energy, and what it costs in time, depends on what the job waits for.

A job has two parts: arithmetic, which takes a number of cycles, and waiting for the memory, which takes a number of seconds and does not care about the clock. For a clock of $f$ cycles per second:

$$t = \frac{\text{cycles}}{f} + t_\text{memory} \qquad\qquad P = P_\text{idle} + P_\text{work}\left(\frac{f}{f_\text{top}}\right)^3 \qquad\qquad E = P \cdot t$$

$P$ is the power in watts, and $E$ the energy in joules. A chip is a dictionary with `"top"`, the highest clock, and the two powers `"idle"` and `"work"`. Write two functions.

- `run(chip, clock, cycles, memory)` returns the pair of the seconds and the joules.
- `best_clock(chip, cycles, memory, clocks, limit)` returns the clock out of the list `clocks` that needs the least energy and is done within `limit` seconds. If none is, it returns `None`.

### Example

Two jobs that take one second each at the full clock of 2 GHz. The first one is all arithmetic, the second one waits for the memory most of the time, as a model does while it writes. At 1.4 GHz, the second one takes 4% longer and needs less than half of the energy.

```python
for name, cycles, memory in (("compute", 2e9, 0.0), ("memory", 2e8, 0.9)):
    for clock in (2.0e9, 1.4e9, 0.8e9):
        seconds, joules = run(CHIP, clock, cycles, memory)
        print(f"{name:7} {clock / 1e9} GHz {seconds:.2f} s {joules:4.0f} J")
clocks = [f * 1e8 for f in range(6, 21, 2)]
for limit in (9.0, 1.5):
    print(best_clock(CHIP, 2e9, 0.0, clocks, limit) / 1e9, "GHz")
```

```text output
compute 2.0 GHz 1.00 s  700 J
compute 1.4 GHz 1.43 s  437 J
compute 0.8 GHz 2.50 s  346 J
memory  2.0 GHz 1.00 s  700 J
memory  1.4 GHz 1.04 s  319 J
memory  0.8 GHz 1.15 s  159 J
0.8 GHz
1.4 GHz
```

### Rules

- `clocks` can be in any order, and `cycles` and `memory` are not both 0.
- A job that takes exactly `limit` seconds is done in time.
- If two clocks need the same energy, the faster one wins.

### Hints

<details>
<summary>Hint 1: first who may, then who is best</summary>

Take only the clocks that are done in time. Among those, `min` with a `key` finds the least energy.

</details>

<details>
<summary>Hint 2: two wishes in one key</summary>

A tuple compares its first entries, and only if they are equal the second ones. What has to be the second one, so that the *larger* clock comes first?

</details>

## Theory

### Why the third power?

In each cycle, wires are charged and emptied, and that takes an energy of about $C V^2$, with the voltage $V$. With $f$ cycles per second the power is $C V^2 f$. A higher clock needs a higher voltage, or the signals do not arrive in time, and in the usual range $V$ grows about as fast as $f$. Together, this makes $f^3$.

### Why not as slow as possible?

The chip needs power as long as it is switched on, whatever it does. If the job takes twice as long, this part counts twice. So the energy for arithmetic has a lowest point: below it, the idle power costs more than the lower clock saves. For a job of arithmetic alone, it lies where $P_\text{idle} = 2 P_\text{work} (f / f_\text{top})^3$, which is 0.87 GHz here.

## Explanation

`run` is the model, and `best_clock` a search over a short list. Nothing more is needed, because chips offer only certain clocks anyway.

What to take away is the difference between the two jobs. Writing an answer word by word [waits for the memory](inf-prefill-decode-bottleneck), so a lower clock hardly slows it down. Reading the question is arithmetic, and pays for each lost megahertz. Services that run the two on different machines give them different limits for this reason. On NVIDIA's cards, `nvidia-smi -pl` sets a limit in watts, and the card looks for a clock by itself.

The formula leaves out that the memory needs power of its own, and that a chip which waits needs less than one that computes. With both, the second job looks even better.

## Afterwards

<details>
<summary>Why does a chip need less energy for the same job at a lower clock?</summary>

Its power falls much faster than its speed, about with the third power, because the voltage can be lowered together with the clock.

</details>

<details>
<summary>Which jobs hardly lose time at a lower clock?</summary>

Those that wait for the memory. The waiting does not depend on the clock.

</details>
