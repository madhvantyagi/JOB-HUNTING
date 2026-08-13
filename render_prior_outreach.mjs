import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const inputPath = "/Users/choclate/Desktop/Job Hunting/outputs/2026-08-04-email-outreach-50pct/NycJobs_50pct_personalized_emails.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(inputPath));
const image = await workbook.render({ sheetName: "Email Drafts", range: "A1:L8", scale: 1.4, format: "png" });
await fs.writeFile("/private/tmp/prior_email_drafts_preview.png", new Uint8Array(await image.arrayBuffer()));
console.log("/private/tmp/prior_email_drafts_preview.png");
