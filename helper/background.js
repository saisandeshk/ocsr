// Takes away what the desk's page has set up (rules.js) when the last desk closes or goes elsewhere, and finds the desk again.
//
// The browser keeps this script as it was when it first saw it: a helper that is loaded from a folder never gets a newer one,
// whatever its name or version. So only what need never change is here, and everything else in what the window reads itself.
const desk = chrome.runtime.getURL("desk.html"),
  desks = async () =>
    (await chrome.runtime.getContexts({ contextTypes: ["TAB"] })).filter((c) => c.documentUrl.startsWith(desk));

const tidy = () =>
  navigator.locks.request("rules", async () => {
    if ((await desks()).length) return;
    const rules = await chrome.declarativeNetRequest.getSessionRules();
    await chrome.declarativeNetRequest.updateSessionRules({ removeRuleIds: rules.map((r) => r.id) });
    if ((await chrome.scripting.getRegisteredContentScripts()).length)
      await chrome.scripting.unregisterContentScripts();
  });
chrome.tabs.onRemoved.addListener(() => void tidy());
chrome.webNavigation.onCommitted.addListener((d) => {
  if (d.frameId === 0 && !d.url.startsWith(desk)) void tidy();
});

// A browser started with the desk as its window opens it before the helper is there, and shows an error page. Load it again.
async function wake() {
  const live = new Set((await desks()).map((c) => c.tabId));
  for (const t of await chrome.tabs.query({}))
    if (t.url?.startsWith(desk) && !live.has(t.id)) void chrome.tabs.reload(t.id);
}
chrome.runtime.onStartup.addListener(wake);
chrome.runtime.onInstalled.addListener(wake);
chrome.action.onClicked.addListener(async () => {
  const [open] = await desks();
  if (!open) return void chrome.tabs.create({ url: desk });
  await chrome.tabs.update(open.tabId, { active: true });
  await chrome.windows.update(open.windowId, { focused: true });
});
