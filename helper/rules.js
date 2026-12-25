// What is in force while a tab shows the desk, for that tab alone: sites may open inside it, and the script that runs in the
// pages opened beside the code. The desk's own page sets this up each time it opens. background.js takes it away again.
const lift = (header) => ({ header, operation: "remove" });

async function set() {
  const open = await chrome.runtime.getContexts({ contextTypes: ["TAB"] }),
    tabIds = [
      ...new Set(open.filter((c) => c.documentUrl.startsWith(location.origin + location.pathname)).map((c) => c.tabId)),
    ];
  // Some sites answer for themselves from the second visit on: their service worker fetches the page, and belongs to no tab.
  const frames = { tabIds, resourceTypes: ["sub_frame"] },
    workers = { tabIds: [chrome.tabs.TAB_ID_NONE], resourceTypes: ["xmlhttprequest"] };
  const { origin, key } =
      (await fetch("config.json", { cache: "no-store" })
        .then((r) => r.json())
        .catch(() => null)) || {},
    { hostname: host, port } = origin ? new URL(origin) : {};
  await chrome.declarativeNetRequest.updateSessionRules({
    removeRuleIds: (await chrome.declarativeNetRequest.getSessionRules()).map((r) => r.id),
    addRules: tabIds.length
      ? [
          // A site's security policy is lifted only when it is the part that forbids framing. All others stay in force.
          ...[frames, workers].flatMap((where, i) => [
            {
              id: 2 * i + 1,
              action: { type: "modifyHeaders", responseHeaders: [lift("x-frame-options")] },
              condition: where,
            },
            {
              id: 2 * i + 2,
              action: { type: "modifyHeaders", responseHeaders: [lift("content-security-policy")] },
              condition: {
                ...where,
                responseHeaders: [{ header: "content-security-policy", values: ["*frame-ancestors*"] }],
              },
            },
          ]),
          // The browser leaves cookies out of a WebSocket opened inside an extension's window. The app's own sockets, to the desk's own address, carry the key instead.
          ...(host
            ? [
                {
                  id: 5,
                  action: {
                    type: "modifyHeaders",
                    requestHeaders: [{ header: "authorization", operation: "set", value: "Bearer " + key }],
                  },
                  condition: {
                    tabIds,
                    resourceTypes: ["websocket"],
                    initiatorDomains: [host],
                    urlFilter: `|${origin.replace("http", "ws")}/`,
                  },
                },
                // The reader's own programs open as p8080.localhost and the desk's port (shared/ports.ts). What their pages
                // ask for, from there or from another program on the machine, goes the same way.
                {
                  id: 6,
                  action: {
                    type: "modifyHeaders",
                    requestHeaders: [{ header: "x-ocsr-pass", operation: "set", value: key }],
                  },
                  condition: { tabIds, initiatorDomains: ["localhost"], urlFilter: `||localhost:${port}/` },
                },
                ...[
                  [7, "http", "p"],
                  [8, "https", "s"],
                ].map(([id, scheme, name]) => ({
                  id,
                  action: {
                    type: "redirect",
                    redirect: { regexSubstitution: `http://${name}\\1.localhost:${port}/\\2` },
                  },
                  condition: {
                    tabIds,
                    initiatorDomains: ["localhost"],
                    regexFilter: `^${scheme}://(?:localhost|127\\.0\\.0\\.1|0\\.0\\.0\\.0):(\\d+)/(.*)`,
                  },
                })),
              ]
            : []),
        ]
      : [],
  });
  const has = (await chrome.scripting.getRegisteredContentScripts()).length > 0;
  if (tabIds.length && !has)
    await chrome.scripting.registerContentScripts(
      [
        // Some pages write their content into an empty frame, which has no address of its own.
        { id: "site", js: ["site.js", "study.js"], matchOriginAsFallback: true },
        { id: "cookies", js: ["cookies.js"], world: "MAIN" },
      ].map((s) => ({
        ...s,
        matches: ["http://*/*", "https://*/*"],
        allFrames: true,
        runAt: "document_start",
        persistAcrossSessions: false,
      })),
    );
}

/** One at a time: two windows may open together, and another may just be closing. */
export const settle = () => navigator.locks.request("rules", set);
