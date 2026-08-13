import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const workbookPath = "/Users/choclate/Desktop/Job Hunting/outputs/2026-08-05-email-outreach-remaining-50pct/NycJobs_remaining_50pct_personalized_emails.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const draftSheet = workbook.worksheets.getItem("Email Drafts");
const used = draftSheet.getUsedRange();
const values = used.values;
const headers = values[0];
const rows = values.slice(1).map((row) => Object.fromEntries(headers.map((header, index) => [header, row[index]])));
const problems = [];
const emails = new Set();

if (rows.length !== 278) problems.push("expected 278 draft rows, found " + rows.length);
for (const row of rows) {
  const exactSubject = "Madhvan Tyagi | " + row["Job Title"];
  if (row.Subject !== exactSubject) problems.push("subject mismatch for " + row.Email);
  if (!String(row["Draft Email"]).includes(String(row["Job Title"]))) problems.push("job title missing for " + row.Email);
  if (!String(row["Draft Email"]).includes(String(row.Company))) problems.push("company missing for " + row.Email);
  if (!String(row["Draft Email"]).includes("Professionally,")) problems.push("professional paragraph missing for " + row.Email);
  if (!String(row["Draft Email"]).includes("Outside work,")) problems.push("project paragraph missing for " + row.Email);
  if (/the kind of (work|product|problem)/i.test(String(row["Draft Email"]))) problems.push("banned phrase for " + row.Email);
  if (/\[[^\]]+\]\(https?:|<a\b/i.test(String(row["Draft Email"]))) problems.push("non-raw link markup for " + row.Email);
  const email = String(row.Email).toLowerCase();
  if (emails.has(email)) problems.push("duplicate recipient " + row.Email);
  emails.add(email);
}

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "re-imported workbook formula error scan",
});
if (!errors.ndjson.includes("matched 0 entries")) problems.push("formula error scan returned matches");

const tail = await workbook.inspect({
  kind: "table",
  sheetId: "Email Drafts",
  range: "A275:O279",
  include: "values,formulas",
  tableMaxRows: 5,
  tableMaxCols: 15,
  tableMaxCellChars: 400,
  maxChars: 14000,
});
await fs.writeFile(workbookPath + ".tail.inspect.ndjson", tail.ndjson);

const summaryPreview = await workbook.render({ sheetName: "Email Outreach Summary", range: "A1:D16", scale: 1.6, format: "png" });
await fs.writeFile("/private/tmp/remaining_email_summary_preview.png", new Uint8Array(await summaryPreview.arrayBuffer()));
const tailPreview = await workbook.render({ sheetName: "Email Drafts", range: "A275:O279", scale: 1.25, format: "png" });
await fs.writeFile("/private/tmp/remaining_email_tail_preview.png", new Uint8Array(await tailPreview.arrayBuffer()));

const result = {
  workbookPath,
  sheets: workbook.worksheets.items.map((sheet) => sheet.name),
  usedRange: used.address,
  draftRows: rows.length,
  uniqueEmails: emails.size,
  problems,
  formulaErrorScan: errors.ndjson,
  summaryPreview: "/private/tmp/remaining_email_summary_preview.png",
  tailPreview: "/private/tmp/remaining_email_tail_preview.png",
};
console.log(JSON.stringify(result, null, 2));
if (problems.length) process.exitCode = 1;
