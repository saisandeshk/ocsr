<details>
<summary>You try the divisors 2, 3, 5, 7, 9 and so on. Why is each one that divides `n` a prime, although nobody checks it?</summary>

All smaller primes have been divided out of `n` before. A 9 cannot divide what is left, because no 3 is left in it.

</details>

<details>
<summary>The loop ends when `d * d` is larger than `n`, and a number above 1 is left. What is it?</summary>

A prime. If it had two factors, one of them would be at most its root and would have been found. It appears once, and forgetting it is the usual mistake: try 14.

</details>

<details>
<summary>You have to factor all numbers up to a million. What do you prepare?</summary>

With a sieve, the smallest prime factor of each number. Then divide by it again and again: about $\log n$ steps for each number.

</details>
