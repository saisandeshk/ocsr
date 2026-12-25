// Loaded into a desk before anything else (`--import`): every name that ends with .test is this machine, as in the test browser.
import dns from "node:dns";
import { syncBuiltinESMExports } from "node:module";
const real = dns.lookup;
dns.lookup = (name, o, done) => {
  if (!name.endsWith(".test")) return real(name, o, done);
  const all = typeof o === "object" && o.all;
  return void (done ?? o)(null, all ? [{ address: "127.0.0.1", family: 4 }] : "127.0.0.1", all ? undefined : 4);
};
syncBuiltinESMExports();
