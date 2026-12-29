---
name: runtime-generations
title: Most objects die young (a generational garbage collector)
tags: [garbage collection, memory, runtimes]
difficulty: Mastery
---

## Statement

A program with a million live objects makes some thousand new ones for each request, and forgets almost all of them at once. A collector that goes through the million each time would be busy with nothing else. So the collectors of Java, C# and JavaScript use an observation: most objects die young. New objects go into a small space. When it is full, the few that are still in use are copied out, and the rest of the space is free in one stroke. The old objects are not even looked at, except for the ones that point to a young one. To know which these are is the clever part.

The memory consists of two lists of words, `"young"` and `"old"`. An object with $n$ fields takes $n + 1$ words: first the number $n$, then the fields. A field is a number, or a `Ref(space, at)` to another object, where `at` is the place of its first word.

Write a function and a class.

- `evacuate(source, target, refs, spaces)` copies every object of the space `source` that can be reached from the list `refs` to the end of the list `spaces[target]`, and returns the list of the refs to use from now on. It goes only through objects in `source`.
- `Heap(size)` is a heap whose young space has room for `size` words. `heap.roots` is a list of values, some of them refs, and stands for the variables of the program. Whatever is not reached from there is garbage.
    - `new(fields)` makes a young object and returns its ref. If it does not fit, `minor()` comes first.
    - `get(ref, i)` and `set(ref, i, value)` read and write field `i`.
    - `minor()` moves all young objects that are still in use to the old space.
    - `major()` removes all garbage, also from the old space.
    - `copied` counts all words that were copied so far.

### Example

An old list with 10,000 nodes stays in use. Beside it, 100,000 small objects are made, and only the newest one is needed.

```python
heap = Heap(1000)
heap.roots = [0, 0]
for i in range(10_000):
    heap.roots[0] = heap.new([i, heap.roots[0]])
heap.minor()
print(len(heap.spaces["old"]), heap.copied)

for i in range(100_000):
    heap.roots[1] = heap.new([i, i])
print(heap.copied, heap.get(heap.roots[1], 0), heap.get(heap.roots[0], 0))
heap.roots[0] = 0
heap.major()
print(len(heap.spaces["old"]))
```

```text output
30000 30000
30900 99999 9999
3
```

300,000 words were made in the second part, and 900 were copied. A collector that copies everything in use at each of its rounds would have moved 30,000 words about 300 times.

### Rules

- `evacuate` copies each object once: two refs to the same object stay two refs to one object, and objects may point to each other in circles. Fields that point to objects in `source` get the new refs, in the copies. Values in `refs` that are numbers, or refs to other spaces, are returned unchanged.
- The copies lie in the order in which they are found: first the objects in `refs` from left to right, then the objects in the fields of the first copy, then of the second one, and so on. The function has no recursion, since a list can have 100,000 nodes.
- The list `spaces[source]` may be destroyed by `evacuate`. `target` can be another space or a new one.
- After `minor()` the young space is empty. After `major()` too, and the old space has only objects that can be reached.
- `minor()` looks at the roots, at the objects that it copies, and at old fields into which a ref to a young object was written since the last collection. It must not go through the rest of the old space.
- `new` keeps the refs in `fields` right if a collection happens first. All refs that are neither in `roots` nor in an object that is in use are invalid after a collection. `heap.roots` can be replaced by another list at any time, and `minor` and `major` keep its length and order.
- No object is larger than `size` words. `major()` is only called from outside.

### Hints

<details>
<summary>Hint 1: remember where an object went</summary>

When an object has been copied, its old place is of no use any more. Write the new ref into its first word. A number there means "not copied yet", and a ref means "it is here now".

</details>

<details>
<summary>Hint 2: the copies are the list of work</summary>

You need no stack. Go through the target space from the first copy on, word by word, and replace each ref to the source by a new one. New copies are added at the end meanwhile. When are you done?

</details>

<details>
<summary>Hint 3: old objects that point to young ones</summary>

An old object cannot point to a young one when it is made, because everything it points to existed before and was moved with it. So such a ref can only come from `set`. Write down there which field it was. In `minor`, these fields are roots.

</details>

## Theory

### What a collection costs

Copying costs as much as the objects that *survive*. Garbage costs nothing: nobody looks at it. If the young space has $S$ words, and a share $s$ of them survives, then one gets $(1 - s)S$ free words for $sS$ words of work. With $s = 2\%$ that is a price of 0.02 copied words for each new one. If the whole heap were copied, the price would be $L / (H - L)$, where $L$ words are in use and the heap has $H$: with half of the heap in use, a word is copied for each new one.

### Why the note at each write is enough

Say that after each collection no old object points to a young one, which holds since there is no young one. From then on, a ref to a young object gets into an old one only by a write. If all these fields are noted, then every way from the roots to a young object either stays among the young ones, or its last step out of the old space goes over a noted field.

## Explanation

The method of copying is by Cheney and dates from 1970. Its beauty is that the target space is the queue of a breadth-first search at the same time. No memory is needed for the work, which matters, since the collector runs exactly when memory is short.

The note at each write is called a *write barrier*. Every assignment of a ref to a field pays for it, a few instructions each. This is why a program in such a language can get slower when it changes many fields of old objects, even though it makes no garbage. Real runtimes do not note the field. They mark a small area of the memory around it, often 512 bytes, as "dirty", with one single store.

A field that was noted may have been overwritten since, or its object may be garbage itself. Then `minor` keeps a young object alive for nothing. It is moved to the old space and goes at the next `major`. That is a small leak for a while and no error.

Moving an object at its first collection is too eager. An object that was made right before the collection looks like a survivor, although it is needed for a moment only. Real collectors let objects survive a round or two in the young space before they move.

Forgetting the fields of `new` is the mistake that is hardest to find: a new list node points to the node before, the collection moves this one, and the new node points into the void.

## Afterwards

<details>
<summary>Why is a collection of the young space cheap?</summary>

It costs as much as the objects that survive, and few do. Dead objects are not touched, and old ones are not either.

</details>

<details>
<summary>What is a write barrier for?</summary>

It notes each place in the old space into which a pointer to a young object is written. Without this note, a collection of the young space would free objects that only old ones point to.

</details>

<details>
<summary>How does a copying collector know that an object was copied already?</summary>

The first word of the old place holds the new address. The next pointer to it finds this and copies nothing.

</details>
