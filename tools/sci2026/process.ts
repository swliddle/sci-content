import { runProcessSci2026 } from "../lib/process-talkbody-sci2026.js";

runProcessSci2026().catch((err) => {
    console.error("Error processing talkbody tables:", err);
    process.exit(1);
});
