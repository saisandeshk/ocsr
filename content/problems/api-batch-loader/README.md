---
name: api-batch-loader
title: Twenty small questions become one trip (the N+1 problem)
tags: [apis, asyncio, databases]
difficulty: Advanced
---

## Statement

A page shows twenty posts, each with the name of its author. The code reads well: load the posts, and for each post load the author. It makes one question to the database for the list and twenty for the names, and each has to travel there and back. This is called the *N+1 problem*, and it hides in every program in which one part does not know what the others do. In GraphQL, each field of each post is computed by a function of its own.

One can repair this without changing these functions. They go on asking for *one* author. But the one whom they ask waits a moment, collects all questions that come in, and asks the database once for all of them.

Write a class `Loader(fetch)` for `asyncio`. `fetch(keys)` is an `async` function. It gets a list of keys and returns a dictionary with the values of those keys that exist.

- `await loader.load(key)` returns the value of the key, or `None` if it does not exist. All calls of `load` that are made before the event loop gets around to other work are answered by a single `fetch`.
- Each key is fetched at most once in the life of a loader. A further `load` of the same key gets the same value, whether the first one is still on its way or not.

### Example

Five posts by three authors, and each author lives in a city. Here, a post is only the number of its author.

```python
trips = []

async def fetch_authors(keys):
    trips.append(("authors", keys))
    return {k: {"name": f"author {k}", "city": k % 2} for k in keys}

async def fetch_cities(keys):
    trips.append(("cities", keys))
    return {k: ["Lima", "Oslo"][k] for k in keys}

async def line(post, authors, cities):
    author = await authors.load(post)
    return author["name"] + " from " + await cities.load(author["city"])

async def page(posts):
    loaders = Loader(fetch_authors), Loader(fetch_cities)
    return await asyncio.gather(*(line(post, *loaders) for post in posts))

print(*asyncio.run(page([7, 4, 7, 9, 4])), sep="\n")
print(trips)
```

```text output
author 7 from Oslo
author 4 from Lima
author 7 from Oslo
author 9 from Oslo
author 4 from Lima
[('authors', [7, 4, 9]), ('cities', [1, 0])]
```

`line` knows nothing of the other lines. Ten questions become two trips.

### Rules

- `fetch` gets each key once, in the order in which the keys were first asked for. It is never called with an empty list, and not before somebody asks.
- If `fetch` raises an exception, all who wait for a key of this call get it. The keys are forgotten, so that a later `load` tries again.
- While a `fetch` is on its way, new keys are collected for the next one, which does not wait for the first.
- If one of those who wait is canceled, the others still get their value.
- `load` may be called from many tasks, all in one event loop. Keys can be put into a dictionary.
- Do not use a waiting time such as `asyncio.sleep(0.01)`.

### Hints

<details>
<summary>Hint 1: a promise for each key</summary>

`asyncio.get_running_loop().create_future()` makes an object that one can `await` and that somebody else fills with `set_result` or `set_exception`. Keep one for each key in a dictionary. Then the second question for a key has nothing to do but wait for the same object.

</details>

<details>
<summary>Hint 2: when is it time to go?</summary>

The first key of a new group makes sure that somebody will come to fetch the group. A task that is made with `create_task` does not start at once. It gets in line behind everything that can run at this moment. That is exactly the moment you want.

</details>

<details>
<summary>Hint 3: a task that nobody holds</summary>

The event loop keeps only a weak reference to its tasks. One that nobody else holds may be cleared away before it is done. Keep it somewhere until then.

</details>

## Explanation

The trick is that nothing is lost by waiting *until everybody else has had their turn*. All functions that can run ask their question and then stop, because they need the answer. When nobody can go on, all questions are known. A time limit would be the worse solution: it makes each trip longer and still does not know whether all have asked.

It works level by level. All authors come in one trip, and then all cities in another. The number of trips is the depth of the page and no longer its length.

The memory in the loader has a use of its own: two parts of a page that need the same author get the same one. But it also means that a loader sees changes no more. It must therefore live as long as *one request* and be thrown away afterward. If it is shared by all users, it is a cache that never forgets, and it can show the data of one person to another.

An error must not stick. If the promise with the exception stayed in the dictionary, one short failure of the database would fail this key for the rest of the request.

The well-known form of this idea is DataLoader by Facebook, from 2015. A database can do the same with a join, if one part of the program knows in advance everything that is needed. [The join has its own trap](data-science-pandas-merge-join), and so both ways are in use.

## Afterwards

<details>
<summary>What is the N+1 problem?</summary>

One question for a list and then one more for each of its N entries. Each is quick, and together the trips take long.

</details>

<details>
<summary>How does a batch loader know when it has collected all questions?</summary>

It gets in line behind everything that can run now. When its turn comes, all others have asked and are waiting for their answers.

</details>

<details>
<summary>Why should there be a new loader for each request?</summary>

It remembers all values. If it lived longer, it would give out old values, and perhaps those that another user is not allowed to see.

</details>
