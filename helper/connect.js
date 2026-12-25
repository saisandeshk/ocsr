// The first screen of the app: here a machine is added. An address and a password, and then what becomes true, one after the other,
// on a line. It is loaded only in the app, and only when it is needed: once a machine is known, nobody sees it. What it shows
// comes from app/link.js, and so do most of its words.
/** @import { Adding, Ask, Link, Status } from "../shared/link.ts" */

/** Each step in its three times: still to come, now, and true. */
const steps = {
  found: ["Find the machine", "Looking for the machine", "Found the machine"],
  in: ["Sign in", "Signing in", "It let you in"],
  set: ["Set up ocsr there", "Setting up ocsr there", "ocsr is set up there"],
  key: [
    "Give this laptop a key of its own",
    "Giving this laptop a key of its own",
    "This laptop has a key of its own now",
  ],
  up: ["Start the desk", "Starting the desk", "The desk is running"],
};
/** What the buttons say: to go on, while the machine thinks about it, and to leave it. */
const words = {
  host: ["Yes, go on", "Going on", "No"],
  password: ["Sign in", "Signing in", "Cancel"],
  code: ["Go on", "Going on", "Cancel"],
  phrase: ["Unlock it", "Unlocking it", "Cancel"],
  setup: ["Set it up", "Setting it up", "Not now"],
};

const box = document.createElement("dialog");
box.id = "connect";
box.innerHTML = `<div>
  <svg viewBox="0 0 24 24" width="34" height="34" aria-hidden="true"><path d="M5.500 6h5a3.500 3.500 0 0 1 3.500 3.500v5a3.500 3.500 0 0 0 3.500 3.500H18.500" fill="none" stroke-width="2.600" stroke-linecap="round"/><circle cx="5.500" cy="6" r="2.900" stroke-width="2.200"/><circle cx="18.500" cy="18" r="2.900" stroke-width="2.200"/></svg>
  <h1></h1>
  <p class="lead"></p>
  <form class="to">
    <label for="to">Address</label>
    <input id="to" placeholder="you@machine" autocomplete="off" spellcheck="false" aria-describedby="to-note">
    <p class="note" id="to-note" role="alert"></p>
    <menu><button class="go">Connect</button><button type="button" class="leave">Cancel</button></menu>

    <div class="known"><h2>This laptop knows</h2><ul></ul></div>
  </form>
  <div class="way">
    <ol></ol>
    <form class="pane"></form>
    <pre></pre>
  </div>
</div>`;
/** @param {string} s @returns {any} */
const $ = (s) => box.querySelector(s);
/** @param {string} tag @param {Record<string, any>} [o] @param {(Node | string)[]} inside @returns {any} */
const el = (tag, o = {}, ...inside) => {
  const e = Object.assign(document.createElement(tag), o);
  e.append(...inside);
  return e;
};
const write = (/** @type {Element} */ e, /** @type {string} */ text) =>
  e.textContent === text || (e.textContent = text);
/** The line below a field: what is wrong with it, else what helps. */
function note(/** @type {HTMLInputElement} */ field, /** @type {string} */ wrong, hint = "") {
  const p = box.querySelector("#" + field.getAttribute("aria-describedby"));
  field.ariaInvalid = String(!!wrong);
  p.classList.toggle("wrong", !!wrong);
  write(p, wrong || hint);
}
const HINT = "What you write after ssh. On the machine, ./ocsr laptop prints it.";

// Nobody sees it before it has its looks.
await new Promise((done) => {
  document.head.append(el("link", { rel: "stylesheet", href: "connect.css", onload: done, onerror: done }));
});

/** @type {Link} */
let link;
/** @type {Status} */
let is = { state: "none" };
/** The desk has asked for it, to add another machine. */
let wanted = false;
/** The machine that has just been added, for as long as the desk is on its way. @type {Adding | null} */
let last = null;
/** What the question below the line is, and whether it has its answer. */
let shown = "",
  sent = false;

const needed = () => wanted || is.state === "none" || !!is.add;
export function open(/** @type {Link} */ to, /** @type {Status} */ status, asked = false) {
  if (!link) {
    link = to;
    link.on(draw);
    document.body.append(box);
  }
  wanted ||= asked;
  draw(status);
}
/** The desk is here, or there is something else to say. */
export function close() {
  if (needed()) return;
  last = null;
  box.close();
}
/** One step back: from the machine to its address, and from there to the desk, when there is one. */
function back() {
  const { add } = is;
  if (!add) wanted = false;
  else {
    $("#to").value = add.to;
    if (!add.waits) wanted = true;
    link.answer(null);
  }
  close();
}

function draw(/** @type {Status} */ s) {
  if (is.add?.done.includes("up") && !s.add) [last, wanted] = [is.add, false];
  is = s;
  if (!needed() && !last) return box.close();
  if (!box.open) box.showModal();
  const add = is.add ?? last,
    wrong = add?.failed?.code === "address" ? add.failed.text : "",
    way = !!add && !wrong,
    at = way ? "way" : "to",
    turned = box.dataset.at !== at;
  box.dataset.at = at;
  write($("h1"), way ? add.called || add.to : is.state === "none" ? "Where is your desk?" : "Another machine");
  write($(".lead"), !way ? "Give the address of its machine once. From then on this app opens it by itself." : add.to);
  if (way) return line(add);
  shown = "";
  $(".leave").hidden = is.state === "none";
  note($("#to"), wrong, HINT);
  if (!turned && !wrong) return;
  void machines();
  $("#to").focus();
  $("#to").select();
}
/** Those from before: one of them may be what is wanted. */
async function machines() {
  const all = (await link.machines()).filter((m) => is.state === "none" || !m.used);
  $(".known").hidden = !all.length;
  $("ul").replaceChildren(
    ...all.map(({ name, to }) => {
      const b = el("button", { type: "button" }, el("b", { textContent: name }), el("span", { textContent: to }));
      b.onclick = () => {
        wanted = false;
        link.use(name);
      };
      return el("li", {}, b);
    }),
  );
}

/** The line, and below it what is asked or what went wrong. */
function line(/** @type {Adding} */ add) {
  const all = add.near ? ["found", "up"] : ["found", "in", "key", "up"];
  if (add.sets || is.ask?.kind === "setup") all.splice(add.near ? 1 : 2, 0, "set");
  const at = all.find((s) => !add.done.some((d) => d === s)),
    ol = $("ol");
  // The same elements stay, so that one can see what changes.
  all.forEach((s, i) => {
    if (ol.children[i]?.dataset.step !== s && ol.children.length < all.length) {
      const li = el("li");
      li.dataset.step = s;
      ol.insertBefore(li, ol.children[i] ?? null);
    }
  });
  while (ol.children.length > all.length) ol.lastChild.remove();
  all.forEach((s, i) => {
    const li = ol.children[i],
      now = s !== at || add.waits ? "" : add.failed ? "bad" : is.ask ? "asks" : "now",
      done = !at || i < all.indexOf(at);
    li.dataset.step = s;
    li.dataset.is = done ? "done" : now;
    li.ariaCurrent = now ? "step" : null;
    write(li, steps[s][done ? 2 : now === "now" ? 1 : 0]);
  });
  $("pre").hidden = !add.said.length;
  write($("pre"), add.said.join("\n"));
  below(add);
}
function below(/** @type {Adding} */ add) {
  const form = $(".pane"),
    q = is.ask,
    bad = add.failed,
    now = JSON.stringify([q, bad, add.waits, add.done]);
  if (now === shown) return;
  shown = now;
  if (!q && !bad && !add.waits) {
    // The answer is on its way. The question stays until there is something new to say, so that nothing jumps.
    if (!sent || form.dataset.done !== add.done.join()) form.replaceChildren();
    return;
  }
  sent = false;
  form.dataset.done = add.done.join();
  form.replaceChildren(
    ...(q
      ? question(q)
      : bad
        ? [
            el("p", { className: "bad", role: "alert", textContent: bad.text }),
            buttons(bad.code === "changed" ? "It was set up anew" : "Try again", "Another address"),
          ]
        : [
            el("p", {
              textContent: "This address came from a link, or from a line that was pasted. Is it your machine?",
            }),
            buttons("Yes, go on", "No"),
          ]),
  );
  // Where to go on may be wrong, that takes more than another Enter.
  const careful = bad?.code === "changed";
  form.classList.toggle("careful", careful);
  (form.querySelector("input") ?? form.querySelector(careful ? "menu :last-child" : ".go")).focus();
}
const buttons = (/** @type {string} */ yes, /** @type {string} */ no) =>
  el(
    "menu",
    {},
    el("button", { className: "go", textContent: yes }),
    el("button", { type: "button", textContent: no, onclick: back }),
  );
function question(/** @type {Ask} */ { kind, title, text, fields, wrong = "", code }) {
  const only = kind === "password" || kind === "phrase",
    hint = kind === "password" ? text : "",
    [yes, , no] = words[kind];
  return [
    ...(only ? [] : [el("h2", { textContent: title })]),
    ...(text && !hint ? [el("p", { className: "said", textContent: text })] : []),
    ...fields.flatMap((f, i) => {
      const input = el("input", { id: "answer" + i, type: f.secret ? "password" : "text", autocomplete: "off" });
      input.spellcheck = false;
      input.ariaInvalid = String(!!wrong);
      input.setAttribute("aria-describedby", "note");
      if (f.secret)
        input.onkeyup = (/** @type {KeyboardEvent} */ e) =>
          note(input, wrong, e.getModifierState("CapsLock") ? "Caps Lock is on." : hint);
      return [el("label", { htmlFor: input.id, textContent: only ? title : f.label }), input];
    }),
    ...(fields.length
      ? [el("p", { className: wrong ? "note wrong" : "note", id: "note", role: "alert", textContent: wrong || hint })]
      : []),
    buttons(yes, no),
    ...(code
      ? [
          el(
            "p",
            { className: "hint" },
            ...["Its fingerprint, which ", el("code", { textContent: "./ocsr laptop" }), " prints there as well:"],
            el("code", { className: "print", textContent: code }),
          ),
        ]
      : []),
  ];
}

$(".to").onsubmit = (/** @type {SubmitEvent} */ e) => {
  e.preventDefault();
  link.add($("#to").value);
};
$("#to").oninput = () => note($("#to"), "", HINT);
$(".leave").onclick = back;
$(".pane").onsubmit = (/** @type {SubmitEvent} */ e) => {
  e.preventDefault();
  const { add, ask } = is;
  if (sent || !add) return;
  if (!ask) return add.failed?.code === "changed" ? link.anew(add.to) : link.add(add.to);
  sent = true;
  const inputs = [...$(".pane").querySelectorAll("input")];
  for (const i of inputs) i.readOnly = true;
  write($(".pane .go"), words[ask.kind][1]);
  link.answer(inputs.map((i) => i.value));
};
box.addEventListener("keydown", (e) => {
  // Held a little too long, the Enter of one question would answer the next.
  if (e.key === "Enter" && e.repeat) e.preventDefault();
  if (e.key !== "Escape") return;
  e.preventDefault();
  back();
});
