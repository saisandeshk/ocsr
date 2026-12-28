<details>
<summary>For a prime `n`, $a^{n-1}$ leaves the remainder 1. Why is that alone no test for primes?</summary>

Some composite numbers do the same for every `a` that has no common factor with them. The smallest is 561 = 3 · 11 · 17, so the test has to look at one thing more.

</details>

<details>
<summary>Which additional fact catches these numbers?</summary>

Modulo a prime only 1 and -1 have the square 1. On the way to $a^{n-1}$ you square several times, and if a 1 follows on anything but 1 or -1, `n` is composite. For 561 that is 67.

</details>

<details>
<summary>When is a composite number found, and when is a prime proved?</summary>

One base that fails proves "composite", without giving a factor. "Prime" is in general only very likely. For numbers of limited size it has been checked that a few fixed bases never miss.

</details>
