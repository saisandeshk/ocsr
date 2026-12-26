// Finds the course in a page, in a thread of its own (see index.ts). The first page is the one that was asked for, the others are those on
// which it goes on. `more`: where to look for these, when the first does not say enough by itself.
import { parentPort, workerData } from "node:worker_threads";
import { courseOf, elsewhere, SURE, type Course } from "../../../shared/course.ts";
import { outline } from "../../../shared/outline.ts";

export type Page = { url: string; html: string };
export type Found = { course: Course; more: string[] };

const pages: Page[] = workerData;
const [first, ...others] = pages.map((p) => outline(p.html, p.url));
const course = courseOf(first, others);
// A book made with mdBook has its contents in a page of their own.
const toc = /<iframe[^>]+src="(toc\.html)"/.exec(pages[0].html)?.[1];
const only = course.stages.flatMap((g) => g.steps.flatMap((s) => s.links.map((l) => l.kind)));
const thin = course.sure < SURE || (new Set(only).size === 1 && only[0] !== "page");
const more = toc ? [new URL(toc, first.url).href] : thin && !others.length ? elsewhere(first) : [];
parentPort!.postMessage({ course, more } satisfies Found);
