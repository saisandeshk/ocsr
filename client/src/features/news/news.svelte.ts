// What has come to the desk, for whoever knew it before: said once on the front page, and there to be read again. Newest first.
import type { WorkspaceCard } from "../../../../shared/types";
import { api } from "../../core/api";
import { run } from "../../core/commands.svelte";
import { make, openLink } from "../../core/desk.svelte";
import { prefs, setPref } from "../../core/prefs.svelte";
import { go } from "../../core/router.svelte";
import { openDoc } from "../search/open";
import { around } from "../walk/walk.svelte";
import { network } from "./network";

export type Thing = {
  title: string;
  /** What it does for whoever learns, in a sentence or three. */ text: string;
  keys?: string;
  /** Something real to try it with. */ try?: { label: string; run: () => unknown };
};
/** A workspace with a program that is ready to run, or the one that was made before. */
async function example() {
  const name = "A small network";
  const had = (await api.get<WorkspaceCard[]>("/workspaces")).find((w) => w.name === name);
  if (had) return go("/w/" + had.id);
  const { id, again } = await make({ name });
  if (again) return go("/w/" + id);
  await api.put(`/workspaces/${id}/file/train.py`, { text: network });
  await api.patch("/workspaces/" + id, { view: "code" });
  void (await import("../../ide/ide.svelte")).ide.openIn(id, ["train.py"]);
  go("/w/" + id);
}
/** `day` is its name, too: a second one on the same day has its time as well. `line`: some of it, for the front page, where there is
 *  room for forty letters. */
export const editions: { day: string; line: string; note?: string; things: Thing[] }[] = [
  {
    day: "2027-01-02",
    line: "labs that open right, whole figures",
    things: [
      {
        title: "A lab opens on the file you write",
        text: "From wherever you start a lab, its own files open, with the one to write in front. When you come back, it is the one you worked in last. Check means the lab on the left, also when your notes are in front, and says which lab it was.",
        try: { label: "See all labs", run: () => go("/practice?kind=lab") },
      },
      {
        title: "What a lab still wants",
        text: "Everything that counts stands on its page from the beginning, tests of your own included. When it is not passed yet, a sentence says what is missing and what to do next.",
      },
      {
        title: "No import that you did not mean",
        keys: "Tab",
        text: "Your own names come first in the list. An import is only taken when the letters clearly mean it, as in DataLoader or defaultdict. If nothing is chosen in the list, the down arrow goes into it. When an import lands out of sight, the line says so for a moment, and one Ctrl+Z takes it back.",
      },
      {
        title: "Figures with all of their words",
        text: "The ends of some labels were cut off, which could make another number of them. Every figure brings its own letters now and looks the same on every machine.",
      },
      {
        title: "Tabs that stand still",
        text: "Every key is saved, and there is no sign for it in the tab any more. If something cannot be saved, the status bar says so.",
      },
    ],
  },
  {
    day: "2027-01-01",
    line: "comments that are easy to read",
    things: [
      {
        title: "Comments in blue, and upright",
        text: "Comments and docstrings no longer slant, and have a color of their own in lessons and in the editor. A finished Python call stays as you wrote it, without the names of its arguments in the line. What it takes still stands in a box while you type.",
      },
      {
        title: "Saved with every key",
        text: "A file is on the disk a moment after each letter. Its history still gets one version for each pause, so it stays easy to read.",
      },
    ],
  },
  {
    day: "2026-12-31",
    line: "more that runs, stricter tests",
    things: [
      {
        title: "Stuck on a hidden test",
        text: "When hidden tests of a lab still fail after a second try with changed code, Show what failed gives their names. What they do stays hidden, and the lab notes that you have looked.",
      },
      {
        title: "Programs that need what came before",
        text: "A lesson's program may read a file that an earlier one wrote, or use a library that was built further up. All of that is done first now, whichever program you run. One that needs a graphics card says so before.",
      },
      {
        title: "Tests that catch what slipped through",
        text: "Some 45,000 small mistakes, of the kind that people make, were put into the solutions of all problems. Where no test noticed one that breaks a promise of the page, there is a test now, in more than 160 problems.",
      },
      {
        title: "Right on a busy machine, too",
        text: "How long an answer takes is counted by the processor's work and no longer by the clock, so that nothing else that runs here makes a right answer too slow.",
      },
      {
        title: "Six more at the highest level",
        text: "Matching in any graph, a code that repairs itself, a file at the size of its information, a number of twenty digits taken apart, a text that two people write at once, and a model that learns which inputs matter.",
        try: { label: "Take a number apart", run: () => openDoc("trentorch/crypto-quadratic-sieve") },
      },
    ],
  },
  {
    day: "2026-12-30",
    line: "maths and systems to solve",
    things: [
      {
        title: "Mathematics that you make happen",
        text: "A checker for proofs, numbers built from sets, Euclid's circles, epsilon and delta as a game, differential equations, groups and a doughnut's holes: the parts of the mathematics course that had nothing to solve have programs to write now.",
        try: { label: "A checker for proofs", run: () => openDoc("trentorch/logic-check-a-proof") },
      },
      {
        title: "Inside of a database, and between machines",
        text: "A page of rows, a log that is replayed after a crash, versions that nobody needs any more, votes and logs in Raft, clocks that disagree, columns that shrink. More than 800 lessons of your courses lead to problems now.",
        try: { label: "Rows on a page", run: () => openDoc("trentorch/dbstore-slotted-page") },
      },
      {
        title: "What the machine does below your program",
        text: "Bytes and signs, the stack, a pipeline that guesses, pages of memory, signals, locks and a TCP sender: problems for computer systems. And two dozen at level Mastery, for when hard is no longer hard enough.",
        try: { label: "Calls and the stack", run: () => openDoc("trentorch/sys-x86-call") },
      },
    ],
  },
  {
    day: "2026-12-29",
    line: "two side by side, read aloud",
    things: [
      {
        title: "Two beside each other",
        keys: "Alt+4",
        text: "A video beside your lesson, or a blog beside an exercise: two of the open tabs can be seen at once, with the notes and your code as ever. Where there is little room, one stands above the other. The right button on a tab puts it beside the one in front.",
      },
      {
        title: "Many links at once",
        text: "Paste a whole list of videos, articles and papers, and each gets a tab in one workspace. The words before the first link become its name.",
      },
      {
        title: "A page can be read aloud",
        keys: "Alt+Shift+L",
        text: "From where you are, or from what you have selected. What is being said is marked in the text and stays in view. You choose the voice and how fast, go a sentence back or on, and pause with the same key.",
      },
      {
        title: "Problems for stations that had none",
        text: "Automata and proofs, qubits, type checkers, program analysis, cameras and rays, circuits, transactions, secrets and defenses: stations of the map that only had lessons and links have something to solve now, from a first one to a real achievement.",
        try: { label: "See the map", run: () => go("/map") },
      },
      {
        title: "The page as you like to read it",
        text: "In the settings, under Look: letters with serifs, more room between lines and words, more contrast, and less motion. What is set on your laptop for contrast and motion counts as well.",
        try: { label: "Open the settings", run: () => run("settings.open", "look") },
      },
      {
        title: "Begin again, and take back",
        text: "A problem can be started over from its empty file, and one press brings your text back. An answer under a question is taken back by pressing it once more. Practice can leave out what you have solved, and Review shows what the coming two weeks bring.",
      },
      {
        title: "A station says what it has",
        text: "At the top of its page stand its parts, how much of each is done, and one press leads there. They stay in sight on the way down.",
        try: { label: "Data Structures", run: () => go("/topic/data-structures") },
      },
    ],
  },
  {
    day: "2026-12-28",
    line: "labs, Today, better problems",
    things: [
      {
        title: "The labs of your courses, and 48 new ones",
        keys: "Alt+Y",
        text: "They open, run and are judged here. Computer Systems has one or more for every part now, from your first wc to a shell, an allocator, locks and a web server. A lesson that ends in a lab has a door to it: the task on the left, its files on the right. Check runs the open tests, Submit the hidden ones as well, and the page says where you stand. They are on the practice page too, and in the outline of a course, each below the lesson that opens it. In the terminal beside it, lab does the same.",
        try: { label: "See all of them", run: () => go("/practice?kind=lab") },
      },
      {
        title: "Today",
        keys: "Alt+G",
        text: "The front page says what there is to do now: what you are about to forget, the next lesson, something to build with it, and three questions. One key leads from each to the next. The ring at the top shows how far you are; behind it you can leave a step out, or end the day.",
        try: { label: "Go there", run: () => go("/") },
      },
      {
        title: "A lesson leads to its problems",
        text: "At its end stand the problems that train what it teaches, the first ones first. A problem says in which lesson its idea is taught, and when it is solved the next one about it follows. Today picks from them as well. Nearly 600 lessons of your courses have some.",
        try: {
          label: "Read about prefix sums",
          run: () => openDoc("data-structures-and-algorithms/prefix-sums-and-difference-arrays"),
        },
      },
      {
        title: "Problems that say what is wrong",
        keys: "Alt+T",
        text: "Examples of algorithm problems are drawn, with the answer marked in them. When yours is wrong, you see the smallest input on which it goes wrong, and can watch that one run. When it is right, you see how its time grows beside the reference. Finished programs no longer stand in the theory unasked, and what is worth keeping comes back in your reviews.",
        try: { label: "Try one", run: () => openDoc("trentorch/sheet-trapping-rain-water") },
      },
      {
        title: "A thousand problems, written anew",
        text: "One idea each, a page that fits on a screen, code that fits beside it, an example that really runs, and tests that catch the mistakes people make. Python, NumPy, tables and plots, SQL, statistics and experiments, classical models, deep learning, pictures and graphs, learning by reward, language models, agents, GPUs and serving: outside of the algorithms, every problem on the map is a new one. Whoever draws a chart sees the bad one beside the good one. Each idea is asked for once now, a page says how the functions that it gives you are called, and Run shows what a query gives on the tables of its problem.",
        try: {
          label: "A ranking out of duels",
          run: () => openDoc("trentorch/rl-alignment-reward-modeling-bradley-terry"),
        },
      },
      {
        title: "Nothing jumps while you write",
        text: "The line shows what you have typed and nothing else: what the list of suggestions offers stays in the list, and Enter takes nothing from a list that is out of date. Inferred types no longer push the line aside that you are writing. Hold Ctrl and Alt to see them, or keep them always in the settings. The bar stands behind the last letter however fast you are, and leans in slanted text.",
      },
    ],
  },
  {
    day: "2026-12-27T19:00",
    line: "whole courses, practice, quick keys",
    things: [
      {
        title: "Your courses, from beginning to end",
        keys: "Alt+U",
        text: "Every course has a page: its parts, what each lesson is about, how far you are, and the way on. It stays beside you while you read, and every lesson leads back to it. What you read in a course counts on the map, and the other way round.",
        try: { label: "Open the courses", run: () => go("/courses") },
      },
      {
        title: "All practice in one place",
        keys: "Alt+P",
        text: "Every problem, project and mistake, found by a word, at its station or by how hard it is. What you have begun waits at the top, and Surprise me (Alt Shift S, from anywhere) picks one for you. The parts of a course say what to practice them with.",
        try: { label: "Open practice", run: () => go("/practice") },
      },
      {
        title: "One key goes on",
        keys: "Alt+G",
        text: "To the next lesson, problem, step or mistake, wherever you are. What you were reading is ticked off with that. On the front page it takes you back into your last course.",
      },
      {
        title: "The front page without a mouse",
        text: "The numbers in the margin are keys: Alt and 1 opens the first line. The arrows go through all of them, out of the field and back, and PgDn jumps to the next part of the page.",
        try: { label: "Go there", run: () => go("/") },
      },
      {
        title: "Hold Alt to see the keys",
        text: "Hold it for a moment, anywhere, and every button shows its key. Let go, and they are gone.",
      },
    ],
  },
  {
    day: "2026-12-27",
    line: "courses as routes, walks through code",
    note: "Quiz me, the exercises, Draw it and Stay beside me think with the claude command on your machine, or with a model of your own. The first time, the desk asks who should help. All the rest works without.",
    things: [
      {
        title: "Any course becomes a route",
        text: "Open the page of a course, or paste a playlist, and choose Follow. The desk finds the weeks, the lectures, their slides and the assignments. From then on the front page says what comes next, and what you finish is ticked off. Films that stand on a page, such as MIT's lectures, play here, with what is said in them.",
        try: { label: "Open a course", run: () => openLink("https://cs336.stanford.edu/", "CS336") },
      },
      {
        title: "And so does a book",
        text: "Choose Follow in the contents of a PDF, or with the right button in the library. Its chapters become the stages and its sections the steps. The desk sees which section you are reading, ticks off what you have read, and knows tomorrow where you go on.",
        try: { label: "Open the library", run: () => go("/library") },
      },
      {
        title: "Quiz me",
        keys: "Alt+Shift+Q",
        text: "A few questions about what you have just read or heard: a chapter of a lecture, a section of a paper, a page. You answer in your own words and hear what was right and what was missing. What you missed comes back in your reviews.",
        try: {
          label: "Open a lecture",
          run: () => openLink("https://www.youtube.com/watch?v=VMj-3S1tku0", "Neural networks, spelled out"),
        },
      },
      {
        title: "Give me an exercise",
        keys: "Alt+P",
        text: "A small task made from what is in front of you, in Python or C. Its tests have been tried on a solution before you see them. When they pass, there is one that is a step harder.",
      },
      {
        title: "Show me around",
        keys: "Alt+Shift+G",
        text: "Paste the address of a repository, and the desk fetches the code and leads you through it, from where it starts to what comes out. Each stop marks its lines in the editor and says what they do and why. Or ask for one thing in it, such as how its cache works. At the end you can be quizzed, or get an exercise made of what you have seen.",
        try: { label: "Walk through micrograd", run: () => around("https://github.com/karpathy/micrograd") },
      },
      {
        title: "Draw it, and Stay beside me",
        keys: "Alt+Q",
        text: "Ask can answer with a picture. And above the tests stands Stay beside me: with it every check ends with one sentence about where to look, and never with the solution.",
      },
      {
        title: "In a paper, things come to you",
        text: "Rest the pointer on [2] or on “Figure 3”, and a card shows the paper that is meant, or the figure itself. A cited paper opens with one click, and a figure can stay in view while you read on.",
        try: { label: "Open a paper", run: () => openLink("https://arxiv.org/abs/2305.13245") },
      },
      {
        title: "Every line says what it made",
        text: "Run a Python program with arrays, and at the end of each line stands the shape of what it made. When a program stops, the shapes that met stand beside the error. In notebooks and in checks, too.",
        try: { label: "Open a small network", run: example },
      },
      {
        title: "What a program prints becomes a curve",
        text: "As soon as a loss is printed a few times it is drawn, while the program runs. The last run lies behind it, and a list says what you changed for each run and how it ended.",
        try: { label: "Open a small network", run: example },
      },
      {
        title: "Find the mistake",
        text: "Some 2,000 programs with one mistake each, to be read, watched and mended. A new one waits on the front page every day.",
        try: { label: "Find one", run: () => run("hunt.open") },
      },
      {
        title: "Lectures that can be searched",
        text: "A lecture has chapters, also where its maker made none, and the links of its description. Ctrl+K finds a sentence that was said in any video you have watched, and leads to its second.",
      },
    ],
  },
];
const latest = editions[0].day;

class News {
  /** Something has come that this reader was not told about. */
  fresh = $derived(prefs.news !== latest);
  seen() {
    if (prefs.news !== latest) setPref("news", latest);
  }
}
export const news = new News();
