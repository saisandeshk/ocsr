// Whether the page that is open is a course, told here in the window from what the page itself shows. The bar of a site offers to
// follow it then. This is loaded with the first page.
import { courseOf, elsewhere, summary, SURE, type Course } from "../../../../shared/course";
import { outline } from "../../../../shared/outline";
import { read } from "./course.svelte";

const say = (c: Course) => (c.sure >= SURE ? `${c.title}: ${summary(c.stages)}` : "");
/** What there is to follow, in a few words, or nothing. Without `html`, which only the helper can bring, the machine looks. */
export async function spot(url: string, html?: string): Promise<string> {
  const page = html ? outline(html, url) : null;
  const here = page && say(courseOf(page));
  // Some are only the front of a course, with its schedule and its videos on pages of their own. The machine reads these.
  if (here || (page && elsewhere(page).length < 2)) return here || "";
  return read(url, html).then(
    ({ course }) => say(course),
    () => "",
  );
}
