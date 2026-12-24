type Job = { id: number; name: string; done?: boolean };

class Queue {
  jobs: Job[] = [];
  add(name: string): Job {
    const job: Job = { id: this.jobs.length + 1, name };
    this.jobs.push(job);
    return job;
  }
}

async function work(queue: Queue): Promise<number> {
  let finished = 0;
  for (const job of queue.jobs) {
    await new Promise((done) => setTimeout(done, 5));
    job.done = true;
    finished++;
  }
  return finished;
}

const queue = new Queue();
queue.add("read");
queue.add("write");
const names = new Map(queue.jobs.map((j) => [j.name, j.id]));
const finished = await work(queue);
console.log(finished, names.get("write"));
