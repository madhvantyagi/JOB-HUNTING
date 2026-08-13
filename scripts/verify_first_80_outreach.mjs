import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const workbookPath = "/Users/choclate/Desktop/Job Hunting/outputs/2026-08-05-first-80-company-outreach/NycJobs_first_80_company_outreach.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(workbookPath));
const problems = [];

function rowsFromSheet(name) {
  const sheet = workbook.worksheets.getItem(name);
  const values = sheet.getUsedRange().values;
  const headers = values[0];
  return {
    sheet,
    rows: values.slice(1).map((row) => Object.fromEntries(headers.map((header, index) => [header, row[index]]))),
  };
}

const companies = rowsFromSheet("Selected Companies");
const drafts = rowsFromSheet("Email Drafts");
const companyNames = new Set(companies.rows.map((row) => String(row.Company)));
const emails = new Set();
const bodiesByCompany = new Map();
const approvedStarts = [
  "Saw this job opening:", "Application:", "CS Graduate Interested in", "Software Engineer -",
  "Built and Fine-Tuned Local LLMs", "AI Engineer -", "Interested in", "New Grad SWE -",
];

if (companies.rows.length !== 80) problems.push("Expected 80 company rows, found " + companies.rows.length);
if (companyNames.size !== 80) problems.push("Expected 80 unique companies, found " + companyNames.size);
if (drafts.rows.length !== 162) problems.push("Expected 162 draft rows, found " + drafts.rows.length);

for (const row of drafts.rows) {
  const email = String(row.Email).toLowerCase();
  const body = String(row["Draft Email"]);
  const title = String(row["Listed Opening"]);
  const company = String(row.Company);
  const subject = String(row.Subject);
  if (emails.has(email)) problems.push("Duplicate recipient email: " + row.Email);
  emails.add(email);
  if (!companyNames.has(company)) problems.push("Draft company not in selected list: " + company);
  if (!body.includes(company)) problems.push("Company missing from body: " + row.Email);
  if (!body.includes(title)) problems.push("Exact title missing from body: " + row.Email);
  if (!body.includes("Outside work,")) problems.push("Personal-project paragraph missing: " + row.Email);
  if (!body.includes("Professionally,")) problems.push("Professional paragraph missing: " + row.Email);
  if (!approvedStarts.some((start) => subject.startsWith(start))) problems.push("Unapproved subject family: " + row.Email);
  if (Number(row["Word Count"]) < 110 || Number(row["Word Count"]) > 205) problems.push("Word count out of range: " + row.Email);
  if (!/^(Direct or close match|Adjacent-role ask)$/.test(String(row["Outreach Decision"]))) problems.push("Missing outreach decision: " + row.Email);
  if (/the kind of (work|product|problem)/i.test(body)) problems.push("Banned phrase: " + row.Email);
  if (/\[[^\]]+\]\(https?:|<a\b/i.test(body)) problems.push("Malformed link markup: " + row.Email);
  if (/\b(FHIR|HIPAA|Cerner experience)\b/i.test(body)) problems.push("Unsupported domain claim: " + row.Email);
  if (/[;—]/.test(body)) problems.push("Disallowed punctuation: " + row.Email);
  if (!bodiesByCompany.has(company)) bodiesByCompany.set(company, []);
  bodiesByCompany.get(company).push(body);
}

for (const [company, bodies] of bodiesByCompany.entries()) {
  if (new Set(bodies).size !== bodies.length) problems.push("Duplicate same-company body: " + company);
}
for (const company of companyNames) {
  if (!bodiesByCompany.has(company)) problems.push("Selected company has no email draft: " + company);
}

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "re-imported workbook formula error scan",
});
if (!errors.ndjson.includes("matched 0 entries")) problems.push("Formula error scan returned matches");

const inspect = await workbook.inspect({
  kind: "table",
  sheetId: "Email Drafts",
  range: "A1:P8",
  include: "values,formulas",
  tableMaxRows: 8,
  tableMaxCols: 16,
  tableMaxCellChars: 650,
  maxChars: 24000,
});
await fs.writeFile(workbookPath + ".inspect.ndjson", inspect.ndjson);
await fs.writeFile(workbookPath + ".errors.ndjson", errors.ndjson);

const renderJobs = [
  ["summary", "Summary", "A1:D20", 1.5],
  ["companies_top", "Selected Companies", "A1:N7", 1.05],
  ["companies_mid", "Selected Companies", "A38:N44", 1.05],
  ["companies_bottom", "Selected Companies", "A75:N81", 1.05],
  ["drafts_top", "Email Drafts", "A1:P6", 0.95],
  ["drafts_mid", "Email Drafts", "A79:P84", 0.95],
  ["drafts_bottom", "Email Drafts", "A158:P163", 0.95],
];
const previews = [];
for (const [label, sheetName, range, scale] of renderJobs) {
  const rendered = await workbook.render({ sheetName, range, scale, format: "png" });
  const path = "/private/tmp/first80_" + label + ".png";
  await fs.writeFile(path, new Uint8Array(await rendered.arrayBuffer()));
  previews.push(path);
}

const result = {
  workbookPath,
  sheets: workbook.worksheets.items.map((sheet) => sheet.name),
  companyRows: companies.rows.length,
  uniqueCompanies: companyNames.size,
  draftRows: drafts.rows.length,
  uniqueRecipientEmails: emails.size,
  directOrClose: drafts.rows.filter((row) => row["Outreach Decision"] === "Direct or close match").length,
  adjacentRoleAsks: drafts.rows.filter((row) => row["Outreach Decision"] === "Adjacent-role ask").length,
  minimumWords: Math.min(...drafts.rows.map((row) => Number(row["Word Count"]))),
  maximumWords: Math.max(...drafts.rows.map((row) => Number(row["Word Count"]))),
  problems,
  previews,
};
await fs.writeFile(workbookPath + ".verification.json", JSON.stringify(result, null, 2));
console.log(JSON.stringify(result, null, 2));
if (problems.length) process.exitCode = 1;
