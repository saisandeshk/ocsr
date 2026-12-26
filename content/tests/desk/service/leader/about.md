The tests take only `Node` and `Message` from your file. They carry the messages themselves, and lose, repeat or hold back some of them. The world below them is for you.

- A node begins as a `"follower"` in term 0. `role` and `term` can be read at any time.
- When the timer of a follower or a candidate runs out, it begins an election in the next term. It votes for itself, is a `"candidate"`, and sends an `"ask"` to every other node.
- When the timer of a leader runs out, it sends a `"heartbeat"` to every other node, and stays what it is.
- Every `"ask"` is answered with a `"vote"`, granted or not, and every `"heartbeat"` with `"seen"`. All of them carry the term of the sender.
- A node gives its vote to one candidate in each term. If the same candidate asks again, it gets the same answer.
- Whoever hears of a higher term takes it over and is a follower. A candidate that gets a heartbeat of its own term follows too.
- A candidate with the votes of more than half of all nodes is the `"leader"`, and sends its first heartbeats at once.
- After a crash the tests make a new `Node` with the same `disk`. It is a follower, in the term it was in, and has not forgotten its vote.
- All logs are empty, so nobody is refused because of a log.
