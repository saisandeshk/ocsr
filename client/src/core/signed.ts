// Some sites give a file only to people who have signed in. The machine has not; the browser on the laptop may have.
// Where there is a helper, the site feature sets `fetch`: the file as the reader gets it, or null when they do not get it either.
export const signed: { fetch?: (url: string) => Promise<{ data: Blob; name?: string } | null> } = {};
