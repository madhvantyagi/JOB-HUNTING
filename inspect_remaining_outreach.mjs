import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const files = [
  "/Users/choclate/Desktop/Companies_Extract/NycJobswithemails.xlsx",
  "/Users/choclate/Desktop/Job Hunting/outputs/2026-08-04-email-outreach-50pct/NycJobs_50pct_personalized_emails.xlsx",
];

const source = await SpreadsheetFile.importXlsx(await FileBlob.load(files[0]));
const prior = await SpreadsheetFile.importXlsx(await FileBlob.load(files[1]));
const selectionValues = prior.worksheets.getItem("Company Selection").getUsedRange().values;
const selectionHeader = selectionValues[0];
const selectionRows = selectionValues.slice(1).map((row) => Object.fromEntries(selectionHeader.map((key, i) => [key, row[i]])));
const selectionCounts = Object.groupBy(selectionRows, (row) => row.Selection ?? "blank");
console.log("SELECTION_COUNTS", Object.fromEntries(Object.entries(selectionCounts).map(([key, rows]) => [key, rows.length])));

const remainingCompanies = new Map(selectionRows.filter((row) => row.Selection !== "Selected").map((row) => [row.Company, row]));
const contactsValues = source.worksheets.getItem("LinkedIn Contacts").getUsedRange().values;
const contactsHeader = contactsValues[0];
const allContacts = contactsValues.slice(1).map((row, index) => ({
  ...Object.fromEntries(contactsHeader.map((key, i) => [key, row[i]])),
  sourceContactRow: index + 2,
}));

function parseEmails(value) {
  if (!value) return [];
  return String(value).split(/\n+/).map((line) => line.trim()).filter(Boolean).map((line) => {
    const match = line.match(/^(Work|Personal):\s*(\S+@\S+)$/i);
    return match ? { type: match[1][0].toUpperCase() + match[1].slice(1).toLowerCase(), email: match[2] } : null;
  }).filter(Boolean);
}

const remainingContacts = [];
for (const contact of allContacts) {
  const selection = remainingCompanies.get(contact["Company Name"]);
  if (!selection) continue;
  const emails = parseEmails(contact["Apollo Emails (Type)"]);
  if (!emails.length) continue;
  const chosen = emails.find((entry) => entry.type === "Work") ?? emails[0];
  remainingContacts.push({
    ...selection,
    contactName: contact["Contact Name"],
    currentTitle: contact["Current Title"],
    targetCategory: contact["Target Category"],
    linkedInUrl: contact["LinkedIn URL"],
    searchEvidence: contact["Search Evidence"],
    reviewStatus: contact["Review Status"],
    email: chosen.email,
    emailType: chosen.type,
    sourceContactRow: contact.sourceContactRow,
  });
}

const jobsValues = source.worksheets.getItem("Qualified Jobs").getUsedRange().values;
const jobsHeader = jobsValues[0];
const jobs = jobsValues.slice(1).map((row) => Object.fromEntries(jobsHeader.map((key, i) => [key, row[i]])));
const jobByCompanyAndTitle = new Map(jobs.map((job) => [`${job["Company Name"]}\u0000${job["Job Title"]}`, job]));
for (const contact of remainingContacts) {
  const job = jobByCompanyAndTitle.get(`${contact.Company}\u0000${contact["Best Matching Opening"]}`);
  contact.companyOverview = job?.["Company Overview"] ?? "";
  contact.technicalCategory = job?.["Technical Category"] ?? contact.Category;
}

await fs.writeFile("/private/tmp/remaining_outreach_data.json", JSON.stringify(remainingContacts, null, 2));
console.log("REMAINING", JSON.stringify({ companies: remainingCompanies.size, contacts: remainingContacts.length }));
console.log("CATEGORY_COUNTS", JSON.stringify(Object.fromEntries(Object.entries(Object.groupBy(remainingContacts, (row) => row.Category)).map(([key, rows]) => [key, rows.length]))));
console.log("TARGET_COUNTS", JSON.stringify(Object.fromEntries(Object.entries(Object.groupBy(remainingContacts, (row) => row.targetCategory)).map(([key, rows]) => [key, rows.length]))));
console.log("EMAIL_DRAFT_HEADERS", JSON.stringify(prior.worksheets.getItem("Email Drafts").getRange("A1:AB2").values));
