<details>
<summary>Arrivals and departures are sorted separately, so nobody knows which train leaves. Why is that allowed?</summary>

Only the number of trains in the station counts. Any departure frees a platform, whichever train it is.

</details>

<details>
<summary>A train arrives at the minute another one leaves, and both need a platform. Which comparison says so?</summary>

`arr[i] <= dep[j]`: at the same time the arrival comes first. With `<` the platform would be free already. Read in the task what touching means, and test one such pair.

</details>

<details>
<summary>The loop runs only while there are arrivals. Why can `j` not run past the last departure?</summary>

The last departure is not before any arrival. As long as a train is still to come, there is a departure left to compare with.

</details>
