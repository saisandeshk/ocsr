import type { Clip } from "../../../../shared/web";

/** What a video is called until it has said its own title. */
export const names = { youtube: "YouTube video", list: "YouTube playlist", vimeo: "Vimeo video", file: "Video" };

/** Why a video does not play. YouTube gives one and the same number to a video that is gone, one that is private and one
    that may only be watched on YouTube; whether anything is `known` about it tells them apart. */
export function why(
  on: Clip["on"],
  error: string,
  known: boolean,
): { title: string; text: string; retry: boolean; /** Signing in helps. */ enter?: boolean } {
  const site = on === "vimeo" ? "Vimeo" : "YouTube";
  if (on === "file")
    return {
      title: "This video file did not open",
      text: "It may be gone, or in a format this browser does not play.",
      retry: true,
    };
  if (error === "silent")
    return {
      title: `${site} does not answer`,
      text: "The player did not load. This laptop may be offline, or the site may be blocked on this network.",
      retry: true,
    };
  if (error === "stopped")
    return {
      title: "YouTube has stopped playing",
      text: "It does that to visitors who are not signed in. This lecture plays only on its own page, so sign in to YouTube once, and it plays on.",
      retry: true,
      enter: true,
    };
  if (error === "2")
    return {
      title: "This address does not lead to a video",
      text: "Check the link for a missing letter.",
      retry: false,
    };
  if (!/^1\d\d$|Privacy|Password|NotFound/i.test(error))
    return { title: "The player stopped", text: `${site} reported a problem while playing.`, retry: true };
  if (known)
    return {
      title: `This video plays only on ${site}`,
      text: "Its owner does not let it play inside other pages.",
      retry: false,
    };
  return {
    title: "This video is not available",
    text: "It was removed, or it is private. If it is shared with you, it opens where you are signed in.",
    retry: false,
  };
}
