# Let people talk to each other

**Platform** — Python 3

## Description

Write `chat.py`, a room in which people talk to each other. They come in with a program that is on every Linux machine: `nc` sends what is typed, and shows what comes. The first line that somebody sends is their name. After that, each of their lines goes to everybody else in the room.

What you begin with is a server for one. It lets a person in, listens until they have left, and only then opens the door for the next. Its own window is the only place that shows what they say.

There are two ways to hold such a room up. Somebody can come in and say nothing. And somebody can stop reading, because their laptop is closed or their train is in a tunnel. The room should not notice either of them.

## Example

Start it, and come in from two terminals:

```console
$ nc localhost 9000
ana
* ben is here
hello ben
ben: hello ana
* ben has left
```

```console
$ nc localhost 9000
ben
ana: hello ben
hello ana
^C
```

**Try first** — Start what is there, and come in from two terminals. What happens to the second person, and when do they appear? Then make a thread for each person and stop there. Press Ctrl+Z in one terminal, so that `nc` sleeps and does not read. Who notices?

**Go on** — Let a person ask who is in the room, with a line such as `/who`. Then write the room a second time with `asyncio`, where one thread looks after everybody, and find the place where that version has to think about people who do not read.

## Concepts to learn

1. **A thread for each visitor** <!-- use one-thread-per-connection -->

   `accept`, `readline` and `sendall` wait until there is something for them. A program with one thread does nothing else in the meantime. With a thread for each visitor only that thread waits, and all others go on.\
   **Also** — [Python · threading](https://docs.python.org/3/library/threading.html)

   <details><summary>Review questions</summary>
   <details><summary>Why must the thread begin before the program asks for the name?</summary>Reading the name waits too. Somebody who says nothing would keep the door closed for everybody behind them.</details>
   <details><summary>What does a thread cost that waits?</summary>Some memory, and no time of the processor.</details>
   </details>

2. **TCP carries bytes, and no lines** <!-- use stream-has-no-messages -->

   One call of `recv` may bring half a line, or three at once. The line break is the only thing that says where a line ends, and somebody has to collect the bytes until it comes. `makefile` does that for you.\
   **Also** — [Python · Socket programming HOWTO](https://docs.python.org/3/howto/sockets.html)

   <details><summary>Review questions</summary>
   <details><summary>Your program worked with <code>recv(4096)</code> in every trial at home. Why does it fail elsewhere?</summary>On one machine short lines tend to arrive whole. A real network cuts them, and puts several together.</details>
   </details>

3. **A slow reader pushes back** <!-- use backpressure-and-bounded-queues -->

   What you send waits in the memory of the system until the other side takes it. When that is full, `sendall` waits. If the thread of the speaker sends to all others one by one, it stops at the one who does not read, and the room is silent. A queue for each person, with a thread that empties it, moves the waiting to where it belongs. The queue needs a limit, or a closed laptop fills your memory.\
   **Also** — [Python · queue](https://docs.python.org/3/library/queue.html)

   <details><summary>Review questions</summary>
   <details><summary>What can a program do when the queue of one person is full?</summary>Wait for them, throw lines away, or end their connection. The first holds everybody up, and the second leaves holes that nobody sees. In a room like this one the third is honest: whoever comes back knows that they were away.</details>
   <details><summary>Why is a queue without a limit no solution?</summary>It hides the problem until the memory is full, and then everybody falls.</details>
   <p><strong>Common misconception</strong> “A thread for each visitor is enough.” It is enough for those who say nothing. It does not help against those who do not read, if one thread writes to all.</p>
   </details>

4. **Whoever changes the room needs the key** <!-- use lock-around-shared-state -->

   Several threads look at the same collection of people. If somebody leaves while another thread goes through it, Python stops with `changed size during iteration`. A lock lets one thread in at a time. Never wait for a person while you hold it, or you are back at the beginning.

   <details><summary>Review questions</summary>
   <details><summary>Why is it safe to put a line into a queue while you hold the lock?</summary><code>put_nowait</code> never waits. It either puts the line in or says that the queue is full.</details>
   </details>
