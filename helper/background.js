// Lets sites open inside the desk, and only there. Two things are in force while a tab shows the desk, for that tab
// alone, and are taken away when it closes or goes elsewhere: the rules below, and the script that runs in the pages
// opened beside the code.
const desk = chrome.runtime.getURL("desk.html"), lift = (header) => ({ header, operation: "remove" });

async function settle() {
  const open = await chrome.runtime.getContexts({ contextTypes: ["TAB"] }), tabIds = [...new Set(open.filter((c) => c.documentUrl.startsWith(desk)).map((c) => c.tabId))], frames = { tabIds, resourceTypes: ["sub_frame"] };
  const { origin, key } = (await fetch("config.json", { cache: "no-store" }).then((r) => r.json()).catch(() => null)) || {}, host = origin && new URL(origin).hostname;
  await chrome.declarativeNetRequest.updateSessionRules({ removeRuleIds: [1, 2, 3], addRules: tabIds.length ? [
    { id: 1, action: { type: "modifyHeaders", responseHeaders: [lift("x-frame-options")] }, condition: frames },
    // A site's security policy is lifted only when it is the part that forbids framing. All others stay in force.
    { id: 2, action: { type: "modifyHeaders", responseHeaders: [lift("content-security-policy")] }, condition: { ...frames, responseHeaders: [{ header: "content-security-policy", values: ["*frame-ancestors*"] }] } },
    // The browser leaves cookies out of a WebSocket opened inside an extension's window. The app's own sockets, to the desk's own address, carry the key instead.
    ...(host ? [{ id: 3, action: { type: "modifyHeaders", requestHeaders: [{ header: "authorization", operation: "set", value: "Bearer " + key }] }, condition: { tabIds, resourceTypes: ["websocket"], initiatorDomains: [host], urlFilter: `|${origin.replace("http", "ws")}/` } }] : []),
  ] : [] });
  const has = (await chrome.scripting.getRegisteredContentScripts()).length > 0;
  if (tabIds.length && !has) await chrome.scripting.registerContentScripts([{ id: "site", js: ["site.js", "study.js"], matches: ["http://*/*", "https://*/*"], allFrames: true, runAt: "document_start", persistAcrossSessions: false }]);
  if (!tabIds.length && has) await chrome.scripting.unregisterContentScripts();
}
// One at a time: two windows may open together.
let turn = Promise.resolve();
const settled = () => (turn = turn.then(settle, settle));

// A browser started with the desk as its window opens it before the helper is there, and shows an error page. Load it again.
async function wake() {
  const live = new Set((await chrome.runtime.getContexts({ contextTypes: ["TAB"] })).map((c) => c.tabId));
  for (const t of await chrome.tabs.query({})) if (t.url?.startsWith(desk) && !live.has(t.id)) void chrome.tabs.reload(t.id);
}
chrome.runtime.onStartup.addListener(wake); chrome.runtime.onInstalled.addListener(wake);

chrome.runtime.onMessage.addListener((m, sender, reply) => { if (m !== "ready?" || !sender.url?.startsWith(desk)) return; settled().then(() => reply(true), (e) => { console.error(e); reply(false); }); return true; });
chrome.webNavigation.onCommitted.addListener((d) => { if (d.frameId === 0 && !d.url.startsWith(desk)) void settled(); });
chrome.tabs.onRemoved.addListener(() => void settled());
chrome.action.onClicked.addListener(async () => {
  const [open] = await chrome.runtime.getContexts({ contextTypes: ["TAB"] });
  if (!open) return void chrome.tabs.create({ url: desk }); await chrome.tabs.update(open.tabId, { active: true }); await chrome.windows.update(open.windowId, { focused: true });
});
