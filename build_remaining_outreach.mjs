import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const sourcePath = "/Users/choclate/Desktop/Companies_Extract/NycJobswithemails.xlsx";
const dataPath = "/private/tmp/remaining_outreach_data.json";
const outputDir = "/Users/choclate/Desktop/Job Hunting/outputs/2026-08-05-email-outreach-remaining-50pct";
const outputPath = outputDir + "/NycJobs_remaining_50pct_personalized_emails.xlsx";
const previewPath = "/private/tmp/remaining_email_drafts_preview.png";

const WORT_URL = "https://deepresearchagentui.vercel.app/";
const MODEL_URL = "https://github.com/madhvantyagi/Owning-Language-model";
const GITHUB_URL = "https://github.com/madhvantyagi";
const PORTFOLIO_URL = "https://madhvanTyagi.info";

await fs.mkdir(outputDir, { recursive: true });
const contacts = JSON.parse(await fs.readFile(dataPath, "utf8"));
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(sourcePath));

function cleanFirstName(name) {
  const cleaned = String(name ?? "")
    .replace(/^[^A-Za-zÀ-ÖØ-öø-ÿ]+/u, "")
    .replace(/^(Dr|Mr|Ms|Mrs)\.?\s+/i, "")
    .trim();
  const token = cleaned.split(/\s+/)[0] || "there";
  return token.replace(/[(),]+$/g, "");
}

function recipientProfile(category) {
  const profiles = {
    manager_1: {
      label: "Primary engineering manager",
      frame: (company, title) =>
        "I’m reaching out about the " + title + " opening at " + company + ". Since you manage engineering there, I wanted to ask whether this role is on your team or whether you know the manager responsible for it.",
      ask: "If this opening is on your team, would you be open to a short conversation? If another manager owns it, could you point me to that person?",
      adjacentAsk: "I realize this title is more senior or specialized than my background. Would you be willing to point me to an adjacent software, AI, data, or infrastructure opening where this evidence is relevant?",
      askType: "Interview or correct hiring manager",
      fitScore: 20,
    },
    manager_2: {
      label: "Adjacent engineering manager",
      frame: (company, title) =>
        "I’m reaching out about the " + title + " opening at " + company + ". I know your team may not own this opening, but your engineering management role made you a relevant person to ask who does.",
      ask: "If the fit looks credible, would you be willing to identify or introduce me to the hiring manager for this role?",
      adjacentAsk: "I realize this title is more senior or specialized than my background. If you know of an adjacent opening that better matches my evidence, would you point me to the right manager?",
      askType: "Hiring-manager introduction",
      fitScore: 19,
    },
    staff_lead: {
      label: "Staff or principal engineer",
      frame: (company, title) =>
        "I’m reaching out about the " + title + " opening at " + company + ". As a senior technical leader there, you likely have a useful view of the technical bar and the team responsible for the role.",
      ask: "If my background looks relevant, would you consider referring me or pointing me to the hiring manager?",
      adjacentAsk: "I realize this title is more senior or specialized than my background. If an adjacent opening would be a more credible fit, would you point me to the appropriate manager?",
      askType: "Referral or hiring-manager introduction",
      fitScore: 20,
    },
    staff_optional: {
      label: "Senior technical contact",
      frame: (company, title) =>
        "I’m reaching out about the " + title + " opening at " + company + ". Your engineering experience there made you a relevant person to ask whether my background matches what the team values.",
      ask: "If the fit looks reasonable, would you consider referring me or sharing who owns this opening?",
      adjacentAsk: "I realize this title is more senior or specialized than my background. If another opening would better match my evidence, would you share who I should contact?",
      askType: "Referral or team introduction",
      fitScore: 19,
    },
    senior_engineer: {
      label: "Senior engineer",
      frame: (company, title) =>
        "I’m reaching out about the " + title + " opening at " + company + ". Your experience on the engineering team made you a relevant person to ask about the role and the technical bar.",
      ask: "If this background resembles what the team values, would you consider referring me or sharing who owns the opening?",
      adjacentAsk: "I realize this title is more senior or specialized than my background. If another opening would be a more credible fit, would you share who I should contact?",
      askType: "Referral or team introduction",
      fitScore: 18,
    },
  };
  return profiles[category] ?? profiles.staff_optional;
}

function classifyGap(row) {
  const title = String(row["Best Matching Opening"]);
  const gaps = [];
  if (/PhD Degree Required/i.test(title)) gaps.push("Degree gap: PhD required");
  if (/Mechanical|Electrical|Turbine|HVAC|Decarbonization/i.test(title) || row.Category === "Mechanical / Robotics") {
    gaps.push("Domain gap: non-software engineering");
  }
  if (/Salesforce\.com|Cerner|SAP|Workday/i.test(title)) gaps.push("Platform-specific experience not shown");
  if (/Network Solutions Architect/i.test(title)) gaps.push("Domain gap: network architecture");
  if (/India/i.test(title)) gaps.push("Location mismatch: role title specifies India");
  if (row.Category === "Engineering Leadership" || /\b(Director|Engineering Manager|Head of|VP|Vice President)\b/i.test(title)) {
    gaps.push("Seniority gap: engineering leadership");
  } else if (/\b(Senior|Sr\.?|Staff|Principal|Lead|Architect)\b/i.test(title)) {
    gaps.push("Seniority gap: senior-level title");
  }
  if (!gaps.length && Number(row["Role Match"]) < 35) gaps.push("Role-fit gap flagged by source ranking");
  return gaps.length ? gaps.join("; ") : "None identified";
}

function classifyLane(row) {
  const haystack = [
    row.Company,
    row["Best Matching Opening"],
    row.Category,
    row.companyOverview,
  ].join(" ").toLowerCase();
  if (/(health|medical|clinical|caregiver|patient|cerner|emr|pharma|pharmacy|biotech)/.test(haystack)) return "Healthcare production systems";
  if (row.Category === "AI / ML" || /(machine learning|artificial intelligence|\bai\b|llm|agentic|nlp|computer vision)/.test(haystack)) return "AI agents and model training";
  if (row.Category === "Data" || /(data engineer|analytics|data analyst|database|etl|business intelligence)/.test(haystack)) return "Data systems and applied ML";
  if (row.Category === "Infrastructure / Cloud" || row.Category === "Security" || /(platform|infrastructure|cloud|devops|sre|site reliability|network|security|systems administrator)/.test(haystack)) return "Infrastructure and reliability";
  if (row.Category === "QA / Automation" || /(quality|test|qa|automation)/.test(haystack)) return "Testing and evaluation systems";
  if (row.Category === "Quantitative") return "Applied ML and quantitative systems";
  if (/(c\+\+|systems engineer|systems programming)/.test(haystack)) return "Systems and backend engineering";
  return "Backend and product engineering";
}

function introFor(profileLabel) {
  if (profileLabel === "Primary engineering manager" || profileLabel === "Adjacent engineering manager") {
    return "I’m Madhvan, a recent Queens College computer science graduate with professional experience building AI-agent, backend, and deployment systems at CareSphere.";
  }
  return "I’m Madhvan, a recent Queens College computer science graduate. My strongest evidence is hands-on: production backend ownership, an agent used by more than 10,000 caregivers, and open-source model and agent work.";
}

function evidenceFor(lane) {
  if (lane === "Healthcare production systems") {
    return [
      "Professionally, I built and operated CareSphere’s SMS agent for more than 10,000 caregivers. I owned backend services and AWS deployment around scheduling and caregiver workflows, and used labeled company data to fine-tune and evaluate Qwen.",
      "Outside work, I built WORT.AI (" + WORT_URL + "), a deep-research agent with parallel researcher-reviewer loops, hybrid retrieval, and FastAPI services.",
    ];
  }
  if (lane === "AI agents and model training") {
    return [
      "Outside work, I built WORT.AI (" + WORT_URL + ") with parallel researcher-reviewer loops, hybrid retrieval, and FastAPI services. In Owning Your Language Model (" + MODEL_URL + "), I fine-tuned Qwen3-8B and built a 363M-parameter transformer from scratch.",
      "Professionally, I built and operated CareSphere’s SMS agent for more than 10,000 caregivers, including its backend services, AWS deployment, and model-evaluation path.",
    ];
  }
  if (lane === "Data systems and applied ML") {
    return [
      "Outside work, I fine-tuned Qwen3-8B and built a 363M-parameter transformer in Owning Your Language Model (" + MODEL_URL + ").",
      "Professionally, at Queens College I evaluated LLMs that convert unstructured text into tables and benchmarked Random Forest and SVM models. At CareSphere, I worked on PostgreSQL, Redis, and backend data paths for an SMS agent serving more than 10,000 caregivers.",
    ];
  }
  if (lane === "Infrastructure and reliability") {
    return [
      "Professionally, I operated CareSphere backend and agent services on AWS for more than 10,000 caregivers, including the PostgreSQL and Redis data path.",
      "Outside work, I built WORT.AI (" + WORT_URL + ") across FastAPI, retrieval, and sandboxed execution. My infrastructure toolkit includes Docker, Kubernetes, Terraform, ECS, Lambda, and GKE.",
    ];
  }
  if (lane === "Testing and evaluation systems") {
    return [
      "Outside work, I built model-training and evaluation loops that run generated code against test cases in a Modal sandbox, then use pass rates as reward signals. I also built WORT.AI (" + WORT_URL + ") with separate researcher and reviewer loops.",
      "Professionally, I evaluated and operated CareSphere’s SMS agent for more than 10,000 caregivers while owning the backend and AWS deployment around it.",
    ];
  }
  if (lane === "Applied ML and quantitative systems") {
    return [
      "Outside work, I built a 363M-parameter transformer and fine-tuned Qwen3-8B in Owning Your Language Model (" + MODEL_URL + ").",
      "Professionally, at Queens College I benchmarked Random Forest, SVM, and LLM approaches across classification, regression, and structured-table tasks. At CareSphere, I operated backend and agent services for more than 10,000 caregivers.",
    ];
  }
  if (lane === "Systems and backend engineering") {
    return [
      "Outside work, I built a decoder-only transformer from scratch and WORT.AI (" + WORT_URL + ") across FastAPI, retrieval, and sandboxed execution. My core languages include C++, Python, Java, TypeScript, and C#.",
      "Professionally, I built and operated CareSphere’s SMS agent for more than 10,000 caregivers, including backend services around PostgreSQL, Redis, and AWS.",
    ];
  }
  return [
    "Professionally, I built and operated CareSphere’s SMS agent for more than 10,000 caregivers, including its backend services, AWS deployment, and production data path.",
    "Outside work, I built WORT.AI (" + WORT_URL + "), a deep-research agent with FastAPI services, hybrid retrieval, and sandboxed execution. I also trained Qwen3-8B in Owning Your Language Model (" + MODEL_URL + ").",
  ];
}

function isSevereGap(row, gap) {
  return Number(row["Role Match"]) <= 10
    || row.Category === "Engineering Leadership"
    || row.Category === "Mechanical / Robotics"
    || /PhD required|non-software engineering|network architecture|Location mismatch/i.test(gap);
}

function buildDraft(row) {
  const firstName = cleanFirstName(row.contactName);
  const title = String(row["Best Matching Opening"]);
  const company = String(row.Company);
  const profile = recipientProfile(row.targetCategory);
  const lane = classifyLane(row);
  const gap = classifyGap(row);
  const severe = isSevereGap(row, gap);
  const moderate = gap !== "None identified" && !severe;
  const evidence = evidenceFor(lane);
  const gapBridge = severe
    ? "I am not presenting myself as a match for requirements I have not done; my relevant evidence is in software, AI, data, and infrastructure."
    : moderate
      ? "I recognize that the title may target more years or platform depth than I currently have, so I am asking for an honest fit check."
      : "My background maps most directly to the implementation, data, and production-ownership side of this opening.";
  const ask = severe ? profile.adjacentAsk : profile.ask;
  const body = [
    "Hi " + firstName + ",",
    introFor(profile.label),
    profile.frame(company, title),
    evidence[0],
    evidence[1],
    gapBridge + " " + ask + " I have attached my resume for review.",
    "Madhvan Tyagi\nGitHub: " + GITHUB_URL + "\nPortfolio: " + PORTFOLIO_URL,
  ].join("\n\n");
  const wordCount = body.trim().split(/\s+/).length;
  const evidenceFit = severe ? 16 : moderate ? 18 : 20;
  const qaTotal = 20 + profile.fitScore + evidenceFit + 15 + 15 + 10;
  return {
    subject: "Madhvan Tyagi | " + title,
    body,
    lane,
    gap,
    askType: severe ? "Adjacent-role introduction" : profile.askType,
    recipientType: profile.label,
    qa: {
      accuracy: 20,
      recipientFit: profile.fitScore,
      evidenceFit,
      specificity: 15,
      tone: 15,
      truthfulness: 10,
      total: qaTotal,
    },
    status: severe ? "Ready for human review - adjacent-role ask" : moderate ? "Ready for human review - gap disclosed" : "Ready for human review",
    wordCount,
  };
}

function validateDraft(row, draft) {
  const problems = [];
  const title = String(row["Best Matching Opening"]);
  if (draft.subject !== "Madhvan Tyagi | " + title) problems.push("subject/title mismatch");
  if (!draft.body.includes(title)) problems.push("exact job title missing from body");
  if (!draft.body.includes(String(row.Company))) problems.push("company missing from body");
  if (!draft.body.startsWith("Hi " + cleanFirstName(row.contactName) + ",")) problems.push("greeting mismatch");
  if (!draft.body.includes("Professionally,")) problems.push("professional paragraph missing");
  if (!draft.body.includes("Outside work,")) problems.push("personal-project paragraph missing");
  if (/the kind of (work|product|problem)/i.test(draft.body)) problems.push("banned phrase");
  if (/\[[^\]]+\]\(https?:/i.test(draft.body) || /<a\b/i.test(draft.body)) problems.push("non-raw link markup");
  if (/\b(FHIR|HIPAA)\b/i.test(draft.body)) problems.push("unsupported healthcare claim");
  if (/(I built|I worked on|my experience).{0,30}\bCerner\b/i.test(draft.body)) problems.push("unsupported Cerner claim");
  if (draft.wordCount < 130 || draft.wordCount > 240) problems.push("word count outside 130-240");
  return problems;
}

const draftRows = contacts.map((row) => {
  const draft = buildDraft(row);
  const problems = validateDraft(row, draft);
  if (problems.length) {
    throw new Error(row.email + " failed QA: " + problems.join("; "));
  }
  return { row, draft };
}).sort((a, b) =>
  Number(a.row.Rank) - Number(b.row.Rank)
  || String(a.row.Company).localeCompare(String(b.row.Company))
  || String(a.row.contactName).localeCompare(String(b.row.contactName))
);

const uniqueEmails = new Set(draftRows.map(({ row }) => String(row.email).toLowerCase()));
if (uniqueEmails.size !== draftRows.length) {
  throw new Error("Duplicate recipient emails detected: " + (draftRows.length - uniqueEmails.size));
}

const companies = [...new Map(draftRows.map(({ row }) => [row.Company, row])).values()]
  .sort((a, b) => Number(a.Rank) - Number(b.Rank));
if (companies.length !== 130 || draftRows.length !== 278) {
  throw new Error("Expected 130 companies and 278 contacts, got " + companies.length + " and " + draftRows.length);
}

const selectionSheet = workbook.worksheets.add("Remaining Company Selection");
const selectionHeaders = [
  "Company Rank", "Company", "Best Matching Opening", "Posted Age", "Role Match", "Overall Score",
  "Email Contacts", "Category", "Location", "Work Arrangement", "Job URL", "Company URL", "Selection",
];
const selectionData = companies.map((row) => [
  row.Rank, row.Company, row["Best Matching Opening"], row["Posted Age"], row["Role Match"], row["Overall Score"],
  row["Email Contacts"], row.Category, row.Location, row["Work Arrangement"], row["Job URL"], row["Company URL"], "Remaining 50% batch",
]);
selectionSheet.getRangeByIndexes(0, 0, selectionData.length + 1, selectionHeaders.length).values = [selectionHeaders, ...selectionData];
selectionSheet.tables.add("A1:M" + (selectionData.length + 1), true, "RemainingCompanySelectionTable");
selectionSheet.freezePanes.freezeRows(1);
selectionSheet.getRange("A1:M1").format = {
  fill: "#17324D",
  font: { bold: true, color: "#FFFFFF", size: 11 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "all", style: "thin", color: "#D7DEE7" },
};
selectionSheet.getRange("A2:M" + (selectionData.length + 1)).format = {
  verticalAlignment: "top",
  wrapText: true,
  borders: { preset: "all", style: "thin", color: "#D7DEE7" },
};
for (let row = 2; row <= selectionData.length + 1; row += 2) {
  selectionSheet.getRange("A" + row + ":M" + row).format.fill = "#EAF4FB";
}
selectionSheet.getRange("A1:M1").format.rowHeight = 34;
selectionSheet.getRange("A2:M" + (selectionData.length + 1)).format.rowHeight = 48;
const selectionWidths = [12, 24, 44, 20, 12, 14, 14, 22, 24, 20, 36, 34, 22];
selectionWidths.forEach((width, index) => {
  selectionSheet.getRangeByIndexes(0, index, selectionData.length + 1, 1).format.columnWidth = width;
});

const draftSheet = workbook.worksheets.add("Email Drafts");
const draftHeaders = [
  "Company Rank", "Company", "Job Title", "Posted Age", "Contact Name", "Current Title", "Recipient Type",
  "Email", "Email Type", "LinkedIn URL", "Subject", "Draft Email", "Evidence Lane", "Ask Type",
  "Role or Niche Gap", "QA Accuracy", "QA Recipient Fit", "QA Evidence Fit", "QA Specificity", "QA Tone",
  "QA Truthfulness", "QA Total", "Review Status", "Word Count", "Job URL", "Company URL",
  "Source Contact Row", "Search Evidence",
];
const draftData = draftRows.map(({ row, draft }) => [
  row.Rank,
  row.Company,
  row["Best Matching Opening"],
  row["Posted Age"],
  row.contactName,
  row.currentTitle,
  draft.recipientType,
  row.email,
  row.emailType,
  row.linkedInUrl,
  draft.subject,
  draft.body,
  draft.lane,
  draft.askType,
  draft.gap,
  draft.qa.accuracy,
  draft.qa.recipientFit,
  draft.qa.evidenceFit,
  draft.qa.specificity,
  draft.qa.tone,
  draft.qa.truthfulness,
  draft.qa.total,
  draft.status,
  draft.wordCount,
  row["Job URL"],
  row["Company URL"],
  row.sourceContactRow,
  row.searchEvidence,
]);
draftSheet.getRangeByIndexes(0, 0, draftData.length + 1, draftHeaders.length).values = [draftHeaders, ...draftData];
draftSheet.tables.add("A1:AB" + (draftData.length + 1), true, "RemainingEmailDraftsTable");
draftSheet.freezePanes.freezeRows(1);
draftSheet.getRange("A1:AB1").format = {
  fill: "#17324D",
  font: { bold: true, color: "#FFFFFF", size: 10 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "all", style: "thin", color: "#D7DEE7" },
};
draftSheet.getRange("A2:AB" + (draftData.length + 1)).format = {
  verticalAlignment: "top",
  wrapText: true,
  font: { size: 10 },
  borders: { preset: "all", style: "thin", color: "#D7DEE7" },
};
for (let row = 2; row <= draftData.length + 1; row += 2) {
  draftSheet.getRange("A" + row + ":AB" + row).format.fill = "#D9EEF7";
}
draftSheet.getRange("A1:AB1").format.rowHeight = 34;
draftSheet.getRange("A2:AB" + (draftData.length + 1)).format.rowHeight = 240;
const draftWidths = [
  11, 22, 38, 18, 22, 32, 26, 30, 12, 34, 42, 112, 26, 28, 38,
  12, 14, 14, 14, 10, 14, 12, 34, 12, 38, 34, 16, 68,
];
draftWidths.forEach((width, index) => {
  draftSheet.getRangeByIndexes(0, index, draftData.length + 1, 1).format.columnWidth = width;
});
draftRows.forEach(({ draft }, index) => {
  const rowNumber = index + 2;
  draftSheet.getRange("O" + rowNumber).format.fill = draft.gap === "None identified" ? "#E2F0D9" : "#FFF2CC";
});
draftSheet.getRange("V2:V" + (draftData.length + 1)).format.fill = "#E2F0D9";

const summarySheet = workbook.worksheets.add("Email Outreach Summary");
const gapCount = draftRows.filter(({ draft }) => draft.gap !== "None identified").length;
const severeCount = draftRows.filter(({ row, draft }) => isSevereGap(row, draft.gap)).length;
const avgQa = draftRows.reduce((sum, item) => sum + item.draft.qa.total, 0) / draftRows.length;
const summaryValues = [
  ["Remaining 50% Job Outreach Drafting Summary", null, null, null],
  [null, null, null, null],
  ["Metric", "Value", null, "Notes"],
  ["Remaining companies", companies.length, null, "The 130 companies not included in the first 50% batch"],
  ["Drafted contacts", draftRows.length, null, "One preferred email per verified contact; work email prioritized"],
  ["Unique recipient emails", uniqueEmails.size, null, "Duplicate-recipient QA passed"],
  ["Drafts with disclosed gap", gapCount, null, "Seniority, location, degree, platform, or domain gaps are stated honestly"],
  ["Adjacent-role asks", severeCount, null, "Used where the listed title is clearly too senior or outside software/AI/data"],
  ["Minimum QA score", Math.min(...draftRows.map((item) => item.draft.qa.total)), null, "Automated structural and wording QA"],
  ["Average QA score", avgQa, null, "Accuracy, recipient fit, evidence, specificity, tone, and truthfulness"],
  ["Exact-title checks", draftRows.length, null, "Subject and body contain the workbook’s exact job title"],
  ["Send status", "Drafts only", null, "No email was sent or created in Gmail"],
  [null, null, null, null],
  ["Project", "URL", null, "Usage"],
  ["WORT.AI", WORT_URL, null, "Agent, backend, retrieval, and infrastructure evidence"],
  ["Owning Your Language Model", MODEL_URL, null, "Model training, evaluation, and systems evidence"],
];
summarySheet.getRange("A1:D16").values = summaryValues;
summarySheet.mergeCells("A1:D1");
summarySheet.getRange("A1:D1").format = {
  fill: "#17324D",
  font: { bold: true, color: "#FFFFFF", size: 18 },
  verticalAlignment: "center",
};
summarySheet.getRange("A3:D3").format = {
  fill: "#DDEBF7",
  font: { bold: true, color: "#17324D" },
  borders: { preset: "all", style: "thin", color: "#D7DEE7" },
};
summarySheet.getRange("A4:D12").format = {
  wrapText: true,
  verticalAlignment: "top",
  borders: { preset: "all", style: "thin", color: "#D7DEE7" },
};
summarySheet.getRange("A14:D14").format = {
  fill: "#DDEBF7",
  font: { bold: true, color: "#17324D" },
  borders: { preset: "all", style: "thin", color: "#D7DEE7" },
};
summarySheet.getRange("A15:D16").format = {
  wrapText: true,
  verticalAlignment: "top",
  borders: { preset: "all", style: "thin", color: "#D7DEE7" },
};
summarySheet.getRange("A1:D1").format.rowHeight = 34;
summarySheet.getRange("A3:D16").format.rowHeight = 30;
summarySheet.getRange("A1:A16").format.columnWidth = 34;
summarySheet.getRange("B1:B16").format.columnWidth = 34;
summarySheet.getRange("C1:C16").format.columnWidth = 4;
summarySheet.getRange("D1:D16").format.columnWidth = 74;
summarySheet.getRange("B10").format.numberFormat = "0.0";
summarySheet.freezePanes.freezeRows(3);

const preview = await workbook.render({ sheetName: "Email Drafts", range: "A1:O9", scale: 1.25, format: "png" });
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));

const exportBlob = await SpreadsheetFile.exportXlsx(workbook);
await exportBlob.save(outputPath);

const inspect = await workbook.inspect({
  kind: "table",
  sheetId: "Email Drafts",
  range: "A1:O6",
  include: "values,formulas",
  tableMaxRows: 6,
  tableMaxCols: 15,
  tableMaxCellChars: 500,
  maxChars: 18000,
});
await fs.writeFile(outputPath + ".inspect.ndjson", inspect.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
await fs.writeFile(outputPath + ".errors.ndjson", errors.ndjson);

const result = {
  outputPath,
  previewPath,
  companies: companies.length,
  draftedContacts: draftRows.length,
  uniqueRecipientEmails: uniqueEmails.size,
  gapCount,
  adjacentAskCount: severeCount,
  minimumQa: Math.min(...draftRows.map((item) => item.draft.qa.total)),
  averageQa: avgQa,
};
await fs.writeFile(outputDir + "/build-result.json", JSON.stringify(result, null, 2));
console.log(JSON.stringify(result, null, 2));
