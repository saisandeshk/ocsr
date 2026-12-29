---
name: tail-hedged-requests
title: One in a hundred is slow, and so is nearly every page (tail latency)
tags: [system-design, performance, probability, numpy]
difficulty: Intermediate
---

## Statement

Of all answers of a server, 99 percent are there within ten milliseconds. This sounds good. But a page asks a hundred such servers and is finished when the *last* answer is there. So most pages wait for one of the slow ones. What is rare for a server is normal for a page.

One can do something about it without making a single server faster. If an answer takes unusually long, one asks a second server for the same thing and takes whichever answer comes first. This is called a *hedged request*. The question is how long to wait before the second one, since each of them is additional work.

`times` is an array of measured times of single requests. It is taken for the whole truth: a new request takes each of these times with the same probability, independently of all others. `quantile(values, q)` is given and returns the smallest value such that at least the share `q` of all values is not larger.

Write two functions.

- `page_quantile(times, n, q)` returns the time within which at least the share `q` of all pages is finished, if a page needs `n` answers and all are asked for at the same moment.
- `hedge(times, delay)` is about a single request. If it has no answer after `delay`, a second one is sent, and the first answer of the two counts. Return a pair: an array of the times that are possible, each as often as it is likely, and the mean number of requests that are sent.

### Example

One of a hundred answers takes a second in place of about ten milliseconds.

```python
rng = np.random.default_rng(0)
times = rng.normal(10, 1, 1000)
times[:10] = 1000

def show(times, n):
    found = [page_quantile(times, n, q) for q in (0.5, 0.9, 0.99)]
    print(n, [round(float(t), 1) for t in found])

for n in (1, 10, 100):
    show(times, n)
better, sent = hedge(times, delay=13)
print(round(sent, 3))
show(better, 100)
```

```text output
1 [9.9, 11.3, 13.1]
10 [11.4, 13.1, 1000.0]
100 [1000.0, 1000.0, 1000.0]
1.011
100 [22.5, 24.3, 26.1]
```

With a hundred answers, more than half of the pages take a second. With 1.1 percent more requests, 99 of 100 pages are finished after 26 milliseconds.

### Rules

- If there are $m$ measured times, the array of `hedge` has $m^2$ entries, in any order: one for each pair of times for the first and the second request. $m$ is at most 2000.
- An answer that comes exactly after `delay` is in time, and no second request is sent.
- The second request begins at the time `delay`.
- The measured times are not changed.

### Hints

<details>
<summary>Hint 1: when is a page finished?</summary>

A page is finished at the time $t$ if all $n$ answers are there. If one answer is there with the probability $p$, what is it for all of them? Now turn it around: how large must $p$ be so that this is at least $q$?

</details>

<details>
<summary>Hint 2: all pairs at once</summary>

`first[:, None]` and `second[None, :]` give a table with all pairs. In each row, the first time decides whether the second one matters at all.

</details>

## Theory

### From one request to a page

Let $F(t)$ be the share of requests that have an answer after the time $t$. A page with $n$ of them is finished with the probability $F(t)^n$. For this to be at least $q$, one needs

$$
F(t) \ge q^{1/n}
$$

So the time in which half of all pages with 100 answers are finished is the time that $0.5^{1/100} = 99.3$ percent of all *requests* need. The median of the page is decided far out in the tail of the server.

### What the second request changes

After the time $t > d$, there is no answer if the first one takes longer than $t$ and the second one longer than $t - d$. With $S = 1 - F$, this is

$$
S(t) \cdot S(t - d)
$$

If one of a hundred is slow, both are slow in one of ten thousand cases. The price is $S(d)$ additional requests. If $d$ is the time that 99 percent stay below, it is one percent.

## Explanation

The mean says nothing about all of this. In the example it is about 20 milliseconds, a time that nearly no request ever takes. And if one makes the *normal* case faster, from 10 milliseconds to 5, the page still waits for the slow one.

The slow cases have many causes: a program that cleans up its memory, a disk that is busy with something else, a neighbor on the same machine. They come and go, and they hit one server and not all at once. That is why a second one helps. If the time depends on the *question* because it is a hard one, the second server takes as long, and one has doubled the work for nothing. The rule here, that both times are independent, is what one has to check first.

The delay protects against a second danger. If all servers are slow because there is too much to do, second requests make it worse. So one limits their share, to a few percent of all requests, and stops when more are needed.

Google has described the method in an article with the title "The Tail at Scale". In one of their systems, a second request after 10 milliseconds brought the time for 99.9 percent of the requests down from 1,800 to 74 milliseconds, with two percent more requests.

## Afterwards

<details>
<summary>If one server is slow in 1 percent of all cases, how many pages with 100 servers are slow?</summary>

$1 - 0.99^{100}$, about 63 percent. A page is as slow as the slowest of its answers.

</details>

<details>
<summary>What is a hedged request, and what does it cost?</summary>

If an answer takes longer than usual, one asks another server for the same thing and takes the first answer. If one waits until the time that 95 percent stay below, it costs 5 percent more requests.

</details>

<details>
<summary>When does a hedged request not help?</summary>

If the request itself is the reason for the long time, or if all servers are slow because they have too much to do. Then it only adds work.

</details>
