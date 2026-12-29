---
name: pattern-injector
title: Nobody builds what they need themselves (dependency injection)
tags: [design-patterns, software-engineering, architecture]
difficulty: Intermediate
---

## Statement

A class for bills needs a clock, a store and a mail service. If it creates them itself, every test sends real mails, and nobody can replace the store. So it only says what it needs, as parameters of its `__init__`, and gets it from outside. This is called *dependency injection*.

Then somebody has to build all these things in the right order. In a program with 80 classes, this is a long list that nobody wants to keep up to date. But the types of the parameters are already in the code. A small program can read them and do the rest.

Write the class `Injector`. A *maker* is a class, or a function that returns an object. Its parameters have types, and these say what is needed.

- `bind(wanted, maker=None)` says that an object of the type `wanted` is made by `maker`. Without a maker, the class `wanted` makes itself.
- `get(wanted)` returns the object of this type and makes everything that is needed for it. Each object is made only once, and everybody who needs it gets the same one.
- `check()` looks at all bound types and finds out if they can be made, *without making anything*.

If something is missing or needs itself in a circle, `get` and `check` raise the given exception `Unsolvable(reason, path)`. `reason` is `"missing"` or `"circle"`. `path` is the list of types from the first one to the one with which it fails.

### Example

```python
class Store: ...

class DiskStore(Store):
    def __init__(self, clock: "Clock"):
        self.clock = clock

class Clock: ...

class Mail:
    def __init__(self, sender: str = "office"):
        self.sender = sender

class Bills:
    def __init__(self, store: Store, mail: Mail, clock: Clock):
        self.store, self.mail, self.clock = store, mail, clock

app = Injector()
app.bind(Bills)
app.bind(Store, DiskStore)
app.bind(Mail)
try:
    app.check()
except Unsolvable as error:
    print(error)
app.bind(Clock)
bills = app.get(Bills)
print(type(bills.store).__name__, bills.mail.sender)
print(bills.store.clock is bills.clock)
```

```text output
missing: Bills -> Store -> Clock
DiskStore office
True
```

The path says who needs the clock: not the bills alone, but at first the store that was chosen for them.

### Rules

- Only what was bound is made. A type is not made on its own because it happens to be a class.
- The type of a parameter may also be written as a text, such as `"Clock"`. `typing.get_type_hints` turns it into the real type.
- A parameter with a default value gets an object if its type is bound. Otherwise it keeps the default. Each parameter has a type or a default value. There are no `*args` and `**kwargs`.
- The parameters are looked at in their order, and `check` looks at the types in the order in which they were bound. So the first problem that is found is always the same one.
- For a circle, the path contains the repeated type at both ends of the circle, such as `[A, B, C, B]`.
- When `get` raises `Unsolvable`, nothing was made: it looks before it builds.
- `bind` is only called before the first `get`. If a type is bound twice, the second maker counts.

### Hints

<details>
<summary>Hint 1: what does a maker need?</summary>

`inspect.signature(maker).parameters` works for functions and classes and leaves out `self`. For the types of a class, ask `get_type_hints` for its `__init__`.

</details>

<details>
<summary>Hint 2: how to notice a circle</summary>

Hand on the path when you go down. If a type is already in it, the circle is found. The same path is needed for the error message.

</details>

## Explanation

The point of it all is the direction of the dependencies. The bills know `Store`, a description of what they need. They do not know `DiskStore`. In the source code, the disk now depends on the description and not the other way around, and so an [arrow that pointed uphill](arch-coupling) has been turned. This is the *principle* of dependency inversion. Handing in the object is the technique for it. The program that does the building is only a convenience, and with ten classes, ten lines of ordinary code at the start of the program do the same, and everybody can read them.

`check` is the most important method. Without it, one learns about a missing part when somebody opens the page with the bills for the first time. With it, the program does not even start, and a single test is enough for all 80 classes.

A circle means more than a technical problem. If A needs B in order to exist, and B needs A, then both are in truth one thing, or there is a third thing in them that wants to come out. Some libraries hide circles by handing in an object that is filled later. This works until somebody uses it in the `__init__`.

One object for everybody is right for a clock, a store, a connection pool. For something that belongs to a single request, such as the user who is logged in, it would be a serious error: the next one would see the data of the one before. Therefore such programs know several lifetimes. The typical trap is an object that lives forever and got one handed in that should only live for one request.

An injector should appear at a single place, at the start. If classes get the injector itself and fetch what they need from it, one can no longer see from outside what a class needs. Then it is a global variable with a nicer name.

## Afterwards

<details>
<summary>What does a class gain if it gets what it needs from outside?</summary>

One can see what it needs, and one can replace it, for example with a clock that stands still in a test.

</details>

<details>
<summary>What does the principle of dependency inversion say?</summary>

The rules of the business and the technical details both depend on a description that belongs to the rules. So the rules do not know which database is used.

</details>

<details>
<summary>What does a circle between the things to be built tell you?</summary>

That they cannot be built one after the other, and mostly that a common third part should be taken out of them.

</details>
