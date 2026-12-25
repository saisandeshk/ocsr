// Where the server's own parts keep things when a test calls them itself: never where the reader's desk does. They read it when they
// are loaded, so this has to be the first import.
import { homedir } from "node:os";
import { join } from "node:path";
process.env.OCSR_CACHE = process.env.OCSR_TEST_CACHE || join(homedir(), ".cache/ocsr-work/cache");
