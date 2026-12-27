---
name: dl-training-module-base-class
title: A module that finds all its parameters
tags: [deep-learning, layers, software]
difficulty: Intermediate
---

## Statement

A network is made of blocks, which are made of layers, which hold the weights. The optimizer wants none of that. It wants one flat list. `torch.nn.Module` provides it: every module knows its own parameters and its children, and asks the children for theirs.

```text
model
├── embed      Module   weight ────┐
├── block      Module              │ the same array
│   └── linear Module   weight, bias
└── head       Module   weight ────┘
```

Write the class `Module` with three methods.

- `register_parameter(name, value)` stores an array under this name.
- `register_module(name, module)` stores another `Module` under this name, as a child.
- `parameters()` returns a list of all the arrays: its own first, then those of each child in the order in which the children were registered, and so on down to any depth.

There is one trap, and real models step into it. Many language models use a single array twice, once as the embedding and once as the output layer. It is one parameter and may stand in the list only once. Otherwise the optimizer moves it twice in every step.

### Example

The model above. Four arrays are registered, and three parameters come out.

```python
shared = np.zeros((5, 2))
model, embed, block, linear, head = (Module() for _ in range(5))
embed.register_parameter("weight", shared)
linear.register_parameter("weight", np.zeros((2, 2)))
linear.register_parameter("bias", np.zeros(2))
head.register_parameter("weight", shared)
block.register_module("linear", linear)
for name, child in [("embed", embed), ("block", block), ("head", head)]:
    model.register_module(name, child)
print([p.shape for p in model.parameters()])
```

```text output
[(5, 2), (2, 2), (2,)]
```

### Rules

- The list contains the arrays themselves, not copies. The optimizer changes them in place.
- Two different arrays with equal numbers are two parameters. Only the same array counts once, at the place where it was found first.
- Own parameters live in the dictionary `self._parameters` and children in `self._modules`. Later problems build on these names, and the starter creates both.
- Registering a name again replaces what was there.

### Hints

<details>
<summary>Hint 1: who knows what</summary>

A module does not need to know how deep its children go. What can it ask each child for?

</details>

<details>
<summary>Hint 2: the same array or an equal one</summary>

`==` compares the numbers inside. Which test in Python asks whether two names stand for the same object? And which function gives an object a number of its own?

</details>

<details>
<summary>Hint 3: once, and in order</summary>

A dictionary keeps each key once and remembers the order in which the keys came. What would you take as the key, and what as the value?

</details>

## Explanation

`parameters()` calls itself on the children, so no depth is special. Looking into `child._parameters` directly would find the layers and miss everything below them.

Each array is kept under its `id`, which is the same exactly when it is the same object. Comparing with `==`, or asking `array in found`, does something else for arrays: it compares the numbers, and then does not know what to make of many answers at once.

In PyTorch you rarely register anything by hand. `self.linear = nn.Linear(2, 2)` in the constructor is enough, because `nn.Module` looks at every assignment and registers parameters and modules itself. This does not reach into a plain Python list: layers in `self.layers = [...]` are missing from `parameters()` and never trained. `nn.ModuleList` exists for this.

The names have a use as well. Put together on the way down, they give the keys of a saved model, such as `block.linear.weight`.

## Afterwards

<details>
<summary>You keep your layers in a plain Python list inside an `nn.Module`. What happens in training?</summary>

They are not registered, so `parameters()` does not return them, and the optimizer never changes them. No error is raised. Use `nn.ModuleList`.

</details>

<details>
<summary>The embedding and the output layer share one weight. Why must `parameters()` return it only once?</summary>

The optimizer makes one step for each entry of the list. With two entries, the weight would move twice.

</details>

<details>
<summary>Why does `parameters()` return the arrays and not copies?</summary>

The optimizer changes them in place, and the layers have to see the change.

</details>
