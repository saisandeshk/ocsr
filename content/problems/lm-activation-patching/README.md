---
name: lm-activation-patching
title: "Activation patching: which part repairs the answer?"
tags: [interpretability, causal-intervention, residual-stream, llm]
difficulty: Intermediate
---

## Statement

A [probe](lm-linear-probe) shows that information is somewhere in a model, not that the model uses it. Patching finds out by an experiment. Run the model on two prompts that differ in one point: "The capital of France is" and "The capital of Italy is". The first run is called clean, the second corrupt. Now repeat the corrupt run, but replace the activation at one position by the one from the clean run. If the clean answer comes back, this activation carries what the answer depends on.

The result is measured with one number $m$, for example the logit of "Paris" minus the logit of "Rome". It is put on a scale from the corrupt run, 0, to the clean run, 1:

$$\text{recovery} = \frac{m_{\text{patched}} - m_{\text{corrupt}}}{m_{\text{clean}} - m_{\text{corrupt}}}$$

- `patch_rows(clean, corrupt, rows)` takes the activations of both runs, `(T, d)` each, and returns the corrupt ones with the listed rows from the clean ones.
- `recovery(clean_metric, corrupt_metric, patched_metric)` returns the fraction above, a `float`.
- `patching_scan(model, clean, corrupt)` patches every position by itself. `model(acts)` is the rest of the network: it turns activations `(T, d)` into $m$. The result is `(T,)`.

### Example

Three small models, whose clean activations are 1 and whose corrupt ones are 0. The first adds up all positions. For the second, position 0 or 1 is enough, and each one alone repairs everything. The third needs both of them, and no single patch does anything.

```python
clean, corrupt = np.ones((3, 1)), np.zeros((3, 1))
models = {"sum": lambda acts: acts.sum(),
          "either": lambda acts: acts[:2].max(),
          "both": lambda acts: acts[:2].min()}
for name, model in models.items():
    print(name, patching_scan(model, clean, corrupt).round(2))
print(models["both"](patch_rows(clean, corrupt, [0, 1])))
```

```text output
sum [0.33 0.33 0.33]
either [1. 1. 0.]
both [0. 0. 0.]
1.0
```

### Rules

- A run of the model is expensive. A scan over `T` positions runs it `T + 2` times.
- If both runs give the same number, there is nothing to recover, and `recovery` raises a `ValueError`.
- Values below 0 and above 1 can happen and are returned as they are.
- `clean` and `corrupt` stay as they were.

### Hints

<details>
<summary>Hint 1: which run is the base</summary>

You start from the corrupt activations and bring in clean ones. What would a scan show the other way round?

</details>

<details>
<summary>Hint 2: what stays the same</summary>

Three numbers go into each recovery. Which of them depend on the position?

</details>

<details>
<summary>Hint 3: the parts fit together</summary>

A scan is one line per position, made of `patch_rows`, `model` and `recovery`. What do you patch at position `t`, so that `rows` is still a list?

</details>

## Explanation

`patch_rows` copies first and then writes. If it wrote into `corrupt`, every step of the scan would keep the patches of the steps before, and the last position would always seem to repair everything.

For a model that adds up its positions, the recoveries add up to 1, and you can read them as shares. Real models are not like that, and the example shows both ways in which one patch at a time misleads. If the information is there twice, each copy seems to be everything. If two positions are only useful together, both seem useless. The usual answer to the second case is to patch groups, or to turn the experiment around: put corrupt activations into the clean run and see what breaks.

The two prompts must have the same number of tokens, or the positions do not match. And they should differ in one point only, since patching finds all that differs.

In practice, the activation can be anything: the stream at one layer, the output of one head, one neuron. A scan over all layers and positions gives a picture in which one can follow the information through the network. In PyTorch, forward hooks replace the values, and TransformerLens and nnsight have functions for whole scans.

## Afterwards

<details>
<summary>What do a recovery of 0 and of 1 mean?</summary>

0: the patch changed nothing. 1: this one activation brought the clean answer back completely.

</details>

<details>
<summary>Two positions each have a recovery of 1. How is that possible?</summary>

The information is there twice, and either copy is enough. Recoveries are not shares of a whole.

</details>

<details>
<summary>Two positions have a recovery of 0. Can you say that they do not matter?</summary>

No. The model may need both at once. Patch them together to find out.

</details>
