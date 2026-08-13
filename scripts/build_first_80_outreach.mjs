import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile, Workbook } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const dataPath = "/private/tmp/remaining_outreach_data.json";
const outputDir = "/Users/choclate/Desktop/Job Hunting/outputs/2026-08-05-first-80-company-outreach";
const outputPath = outputDir + "/NycJobs_first_80_company_outreach.xlsx";

const WORT_URL = "https://deepresearchagentui.vercel.app/";
const MODEL_URL = "https://github.com/madhvantyagi/Owning-Language-model";
const GITHUB_URL = "https://github.com/madhvantyagi";
const PORTFOLIO_URL = "https://madhvanTyagi.info";

await fs.mkdir(outputDir, { recursive: true });
const allRemaining = JSON.parse(await fs.readFile(dataPath, "utf8"));

function text(value) {
  return String(value ?? "").trim();
}

function firstName(name) {
  const cleaned = text(name)
    .replace(/^[^A-Za-zÀ-ÖØ-öø-ÿ]+/u, "")
    .replace(/^(Dr|Mr|Ms|Mrs)\.?\s+/i, "")
    .trim();
  return (cleaned.split(/\s+/)[0] || "there").replace(/[(),]+$/g, "");
}

function shortTitle(title, max = 72) {
  const value = text(title).replace(/\s+/g, " ");
  return value.length <= max ? value : value.slice(0, max - 3).trimEnd() + "...";
}

function normalizeTitle(title) {
  return text(title)
    .replace(/\s*@\s*/g, " at ")
    .replace(/\s*\.\.\.$/, "")
    .replace(/\s+/g, " ");
}

function laneFor(row) {
  const haystack = [row["Best Matching Opening"], row.Category, row.technicalCategory, row.companyOverview]
    .map(text).join(" ").toLowerCase();
  if (/(machine learning|artificial intelligence|\bai\b|llm|agentic|data science|computer vision|nlp)/.test(haystack)) return "AI and model systems";
  if (/(data engineer|analytics engineer|data analyst|database|data platform|quantitative|business intelligence)/.test(haystack)) return "Data and applied ML";
  if (/(site reliability|platform engineer|devops|cloud platform|infrastructure|network|security|systems administrator|service desk)/.test(haystack)) return "Infrastructure and reliability";
  if (/(health|medical|clinical|caregiver|patient|provider data)/.test(haystack)) return "Healthcare software";
  if (/(support engineer|customer support|client support|customer programs|value engineer)/.test(haystack)) return "Customer-facing engineering";
  if (/(backend|full stack|fullstack|software engineer|developer|product engineer|growth engineer|design engineer|forward deployed)/.test(haystack)) return "Backend and product engineering";
  return "Adjacent technical opening";
}

function fitFor(row) {
  const title = text(row["Best Matching Opening"]);
  const senior = /\b(senior|sr\.?|staff|principal|lead|manager|director|vice president|vp|head|architect|engineer iii)\b/i.test(title);
  const hardSpecialty = /(mainframe|network engineer|wifi|process engineer|broadcast|energy storage|solidity compiler|macro quantitative|executive assistant|mechanical|project engineer|curriculum manager)/i.test(title);
  const directSignal = /(intern|new grad|junior|associate|entry|forward deployed engineer|forward deployed data analyst|backend developer|web developer|javascript developer|product engineer|growth engineer|ai automation engineer|it system administrator|customer support engineer|client support engineer|solution engineer|threat intelligence engineer|service desk engineer)/i.test(title);
  if (directSignal && !senior && !hardSpecialty) {
    return {
      decision: "Direct or close match",
      note: "No explicit years are provided in the source sheet. The title appears individual-contributor or early-career accessible.",
      gap: "No title-based seniority gap identified",
    };
  }
  if (senior || hardSpecialty) {
    const reasons = [];
    if (senior) reasons.push("senior or leadership title");
    if (hardSpecialty) reasons.push("specialized domain not established in Madhvan's background");
    return {
      decision: "Adjacent-role ask",
      note: "The source sheet does not list years. The title indicates " + reasons.join(" and ") + ", so the email asks about a closer opening.",
      gap: reasons.join("; "),
    };
  }
  if (Number(row["Role Match"]) >= 35) {
    return {
      decision: "Direct or close match",
      note: "No explicit years are provided in the source sheet. The title appears to be an individual-contributor opening and the source role-match score is credible.",
      gap: "No title-based seniority gap identified",
    };
  }
  return {
    decision: "Adjacent-role ask",
    note: "No explicit years are provided in the source sheet. The source role-match score is low, so the email asks about a closer technical opening.",
    gap: "Low source role-match score",
  };
}

function recipientFor(row) {
  const title = normalizeTitle(row.currentTitle).toLowerCase();
  if (/(recruit|talent|people operations|people partner)/.test(title)) {
    return { type: "Recruiting contact", directAsk: "application consideration", adjacentAsk: "closest eligible opening" };
  }
  if (/(founder|chief executive|\bceo\b|\bcto\b)/.test(title)) {
    return { type: "Founder or executive", directAsk: "short interview", adjacentAsk: "closest early-career technical opening" };
  }
  if (row.targetCategory === "manager_1") {
    return { type: "Primary engineering manager", directAsk: "short interview", adjacentAsk: "closest opening or correct hiring manager" };
  }
  if (row.targetCategory === "manager_2" || /(manager|director|head|vice president|\bvp\b)/.test(title)) {
    return { type: "Adjacent engineering manager", directAsk: "correct hiring-manager introduction", adjacentAsk: "closest opening or correct hiring manager" };
  }
  if (row.targetCategory === "staff_lead" || /(staff|principal|lead)/.test(title)) {
    return { type: "Staff or principal engineer", directAsk: "technical fit check and referral", adjacentAsk: "technical fit check and team introduction" };
  }
  return { type: "Senior technical contact", directAsk: "referral or team introduction", adjacentAsk: "closest-role or team introduction" };
}

function subjectFor(row, fit, recipient, indexWithinCompany, lane) {
  const title = shortTitle(row["Best Matching Opening"]);
  const company = text(row.Company);
  if (fit.decision === "Direct or close match") {
    const choices = lane === "AI and model systems"
      ? [
          "Built and Fine-Tuned Local LLMs",
          "AI Engineer - 363M Transformer from Scratch",
          "Application: " + title + " - Madhvan Tyagi",
          "Saw this job opening: " + title,
        ]
      : lane === "Data and applied ML"
        ? [
            "CS Graduate Interested in " + title,
            "Application: " + title + " - Madhvan Tyagi",
            "Saw this job opening: " + title,
            "Software Engineer - Python + Applied ML",
          ]
        : [
            "Saw this job opening: " + title,
            "Application: " + title + " - Madhvan Tyagi",
            "CS Graduate Interested in " + title,
            "Software Engineer - Python + LLMs",
          ];
    return choices[indexWithinCompany % choices.length];
  }
  const aiConfirmed = lane === "AI and model systems";
  const choices = aiConfirmed
    ? [
        "Interested in " + company + "'s AI Team",
        "New Grad SWE - AI/LLM Experience",
        "Built and Fine-Tuned Local LLMs",
        "CS Graduate Interested in AI Engineering at " + company,
      ]
    : [
        "CS Graduate Interested in Software Engineering at " + company,
        "New Grad SWE - AI/Backend Experience",
        "Software Engineer - Python + LLMs",
        "Interested in Early-Career Engineering at " + company,
      ];
  return choices[indexWithinCompany % choices.length];
}

function personalEvidence(lane, variant) {
  const choices = {
    "AI and model systems": [
      "Outside work, I built WORT.AI (" + WORT_URL + "), a research agent with parallel researcher and reviewer sub-agents, retrieval, and FastAPI services. I also built a 363M-parameter transformer from scratch and fine-tuned Qwen3-8B in Owning Your Language Model (" + MODEL_URL + ").",
      "Outside work, I trained and evaluated local language models, including a 363M-parameter transformer built from scratch and Qwen3-8B fine-tuning work (" + MODEL_URL + "). I also built WORT.AI (" + WORT_URL + ") to test agent research and review loops in a working product.",
      "Outside work, my strongest AI proof is implementation rather than coursework. I built a transformer from scratch, fine-tuned Qwen3-8B, and created WORT.AI (" + WORT_URL + ") with separate research and review agents.",
    ],
    "Data and applied ML": [
      "Outside work, I built and fine-tuned language models in Owning Your Language Model (" + MODEL_URL + "), including a 363M-parameter transformer from scratch. That work required dataset preparation, evaluation, and careful comparison of model behavior.",
      "Outside work, I built WORT.AI (" + WORT_URL + ") across retrieval, FastAPI, and structured research outputs. I also trained local language models and evaluated generated code against test cases.",
      "Outside work, I have treated model quality as a data and evaluation problem. I built a transformer from scratch, fine-tuned Qwen3-8B, and created repeatable checks around outputs and pass rates (" + MODEL_URL + ").",
    ],
    "Infrastructure and reliability": [
      "Outside work, I built WORT.AI (" + WORT_URL + ") across FastAPI, retrieval, and sandboxed execution. I use Docker, Kubernetes, Terraform, AWS, and GCP when a project needs deployment, isolation, or repeatable infrastructure.",
      "Outside work, WORT.AI (" + WORT_URL + ") gave me hands-on ownership across services, retrieval, and execution boundaries. I also built model-evaluation jobs that run generated code in isolated environments.",
      "Outside work, I have built systems that cross application and infrastructure boundaries, including WORT.AI (" + WORT_URL + ") and containerized model-evaluation workflows with repeatable test execution.",
    ],
    "Healthcare software": [
      "Outside work, I built WORT.AI (" + WORT_URL + "), a research agent with parallel research and review loops. I also trained local language models and built a 363M-parameter transformer from scratch (" + MODEL_URL + ").",
      "Outside work, I fine-tuned Qwen3-8B and built a transformer from scratch in Owning Your Language Model (" + MODEL_URL + "). I used that work to learn model behavior through training and evaluation rather than API calls alone.",
      "Outside work, I built WORT.AI (" + WORT_URL + ") as a working agent product across research orchestration, retrieval, and backend services.",
    ],
    "Customer-facing engineering": [
      "Outside work, I built WORT.AI (" + WORT_URL + ") as a complete agent product, including the backend, retrieval path, and the interfaces needed to inspect outputs and failures.",
      "Outside work, I built and tested local-model workflows (" + MODEL_URL + ") and WORT.AI (" + WORT_URL + "). Both projects required turning ambiguous failures into specific backend, data, or evaluation fixes.",
      "Outside work, I built WORT.AI (" + WORT_URL + ") and a local language-model training project. I am comfortable tracing an issue from user-visible behavior through APIs, data, and evaluation.",
    ],
    "Backend and product engineering": [
      "Outside work, I built WORT.AI (" + WORT_URL + "), a research agent with FastAPI services, retrieval, and sandboxed execution. I also trained local language models and built a transformer from scratch (" + MODEL_URL + ").",
      "Outside work, I built WORT.AI (" + WORT_URL + ") as a working product across APIs, retrieval, and agent orchestration. I also built local-model training and evaluation workflows (" + MODEL_URL + ").",
      "Outside work, I have built full systems rather than isolated demos, including WORT.AI (" + WORT_URL + ") and a local language-model project with training, evaluation, and sandboxed code execution (" + MODEL_URL + ").",
    ],
    "Adjacent technical opening": [
      "Outside work, I built WORT.AI (" + WORT_URL + ") across FastAPI, retrieval, and agent orchestration. I also built a 363M-parameter transformer from scratch and fine-tuned Qwen3-8B (" + MODEL_URL + ").",
      "Outside work, I built a research-agent product and local-model training workflows that required backend engineering, evaluation, and production-minded debugging (" + WORT_URL + ").",
      "Outside work, my portfolio combines backend systems and applied AI, including WORT.AI (" + WORT_URL + ") and a transformer-training project (" + MODEL_URL + ").",
    ],
  };
  const laneChoices = choices[lane] ?? choices["Adjacent technical opening"];
  return laneChoices[variant % laneChoices.length];
}

function professionalEvidence(lane, variant) {
  const choices = lane === "Data and applied ML"
    ? [
        "Professionally, as a Queens College ML research assistant, I evaluated LLMs that convert unstructured text into tables and benchmarked Random Forest and SVM models. At CareSphere, I worked with PostgreSQL and Redis data paths behind an SMS agent used by more than 10,000 caregivers.",
        "Professionally, my research work at Queens College covered structured-table generation with LLMs plus Random Forest and SVM benchmarks. At CareSphere, I improved PostgreSQL and Redis paths for an agent serving more than 10,000 caregivers.",
        "Professionally, I combined applied ML evaluation at Queens College with production data ownership at CareSphere. PostgreSQL indexing and a Redis vector cache reduced peak database traffic by 35 percent for an SMS agent used by more than 10,000 caregivers.",
      ]
    : lane === "Infrastructure and reliability"
      ? [
          "Professionally, I operated CareSphere backend and agent services on AWS for more than 10,000 caregivers. I owned deployment work and improved PostgreSQL and Redis paths, reducing peak database traffic by 35 percent.",
          "Professionally, I worked on AWS deployment, backend services, PostgreSQL, and Redis for CareSphere's SMS agent used by more than 10,000 caregivers. That ownership included diagnosing production behavior and improving the data path.",
          "Professionally, I supported CareSphere's production agent and backend services for more than 10,000 caregivers. I worked across AWS, PostgreSQL, and Redis, with changes that reduced peak database traffic by 35 percent.",
        ]
      : lane === "Healthcare software" || lane === "Customer-facing engineering"
        ? [
            "Professionally, I built and operated CareSphere's SMS agent for more than 10,000 caregivers. I worked across caregiver workflows, backend services, AWS deployment, PostgreSQL, Redis, and model evaluation.",
            "Professionally, at CareSphere I supported a production SMS agent used by more than 10,000 caregivers. I owned backend and deployment work around real scheduling and caregiver workflows, not a demo environment.",
            "Professionally, I worked close to users at CareSphere while building the backend and AWS deployment for an SMS agent serving more than 10,000 caregivers. I also improved its PostgreSQL and Redis data path.",
          ]
        : [
            "Professionally, I built and operated CareSphere's SMS agent for more than 10,000 caregivers. I owned backend services, AWS deployment, PostgreSQL, Redis, and the production data path.",
            "Professionally, at CareSphere I worked across the backend and AWS deployment for an SMS agent used by more than 10,000 caregivers. PostgreSQL indexing and a Redis vector cache reduced peak database traffic by 35 percent.",
            "Professionally, I shipped backend and agent systems at CareSphere for more than 10,000 caregivers. My work covered APIs, AWS deployment, PostgreSQL, Redis, and production debugging.",
          ];
  return choices[variant % choices.length];
}

function recipientLine(row, recipient, variant) {
  const title = normalizeTitle(row.currentTitle);
  if (recipient.type === "Primary engineering manager") {
    return variant % 2 === 0
      ? "Because you manage engineering at " + row.Company + ", I wanted to contact you directly for a precise fit check."
      : "Your role as " + title + " made you the most relevant person in my list to ask about the team behind this search.";
  }
  if (recipient.type === "Adjacent engineering manager") {
    return "Your current role as " + title + " may sit near a different team, but it makes you a credible person to ask who owns this opening.";
  }
  if (recipient.type === "Staff or principal engineer") {
    return "Your perspective as " + title + " would be useful for an honest technical fit check before I approach the team.";
  }
  if (recipient.type === "Recruiting contact") {
    return "Since your role is " + title + ", I wanted to give you a concise, evidence-based reason to consider my application.";
  }
  if (recipient.type === "Founder or executive") {
    return "I am writing to you because your role as " + title + " gives you direct context on where an early-career builder could add value.";
  }
  return "Your experience as " + title + " gives you relevant context on the technical bar and the team responsible for the role.";
}

function askLine(row, fit, recipient, variant) {
  const title = text(row["Best Matching Opening"]);
  if (fit.decision === "Direct or close match") {
    const asks = {
      "Primary engineering manager": "Would you be open to a short interview to test whether my evidence maps to the " + title + " role?",
      "Adjacent engineering manager": "If another manager owns the " + title + " search, would you point me to that person or pass along my resume?",
      "Staff or principal engineer": "If this background meets the team's bar, would you consider referring me for the " + title + " role or sharing who owns it?",
      "Recruiting contact": "Would you consider my application for the " + title + " role and let me know whether a first conversation is appropriate?",
      "Founder or executive": "Would you be open to a short conversation about the " + title + " opening?",
      "Senior technical contact": "If this evidence looks relevant, would you consider referring me for the " + title + " role or introducing me to the hiring manager?",
    };
    return asks[recipient.type] ?? asks["Senior technical contact"];
  }
  const adjacent = [
    "I recognize that the " + title + " title is more senior or specialized than my current background. Is there a software, AI, data, or platform opening closer to my level, or a hiring manager you would recommend I contact?",
    "I am not claiming experience I do not have for the " + title + " opening. Would you point me toward the nearest early-career engineering role where this evidence is useful?",
    "The " + title + " opening appears above or outside my current level. If " + row.Company + " has a closer software, AI, data, or infrastructure position, would you share the right team or manager?",
    "I understand the gap between my background and the " + title + " title. Would you be willing to identify a more appropriate technical opening or pass my resume to the relevant manager?",
  ];
  return adjacent[variant % adjacent.length];
}

function buildEmail(row, companyIndex, indexWithinCompany) {
  const lane = laneFor(row);
  const fit = fitFor(row);
  const recipient = recipientFor(row);
  const variant = (companyIndex + indexWithinCompany) % 3;
  const subject = subjectFor(row, fit, recipient, indexWithinCompany, lane);
  const opening = text(row["Best Matching Opening"]);
  const openingLine = fit.decision === "Direct or close match"
    ? "I saw the " + opening + " opening at " + row.Company + " and the role is close to the backend, AI, data, and production work I have already done."
    : "I saw the " + opening + " opening at " + row.Company + ". I am using it as a reference while looking for a closer early-career fit.";
  const intro = indexWithinCompany % 2 === 0
    ? "I am Madhvan, a Queens College computer science graduate with production backend and AI-agent experience."
    : "I am Madhvan, a Queens College computer science graduate who has shipped production backend and AI systems.";
  const body = [
    "Hi " + firstName(row.contactName) + ",",
    intro,
    openingLine + " " + recipientLine(row, recipient, variant),
    personalEvidence(lane, variant),
    professionalEvidence(lane, (variant + indexWithinCompany) % 3),
    askLine(row, fit, recipient, indexWithinCompany) + " My resume is attached.",
    "Madhvan Tyagi\nGitHub: " + GITHUB_URL + "\nPortfolio: " + PORTFOLIO_URL,
  ].join("\n\n");
  const wordCount = body.trim().split(/\s+/).length;
  return {
    lane,
    fit,
    recipient,
    subject,
    body,
    wordCount,
    variationKey: row.Company + "|" + recipient.type + "|" + lane + "|v" + indexWithinCompany,
  };
}

const remainingCompanies = [...new Map(
  allRemaining
    .filter((row) => row.Selection !== "Selected")
    .sort((a, b) => Number(a.Rank) - Number(b.Rank) || text(a.Company).localeCompare(text(b.Company)))
    .map((row) => [row.Company, row]),
).values()].slice(0, 80);
const companyNames = new Set(remainingCompanies.map((row) => row.Company));
const grouped = new Map();
for (const row of allRemaining) {
  if (!companyNames.has(row.Company)) continue;
  if (!text(row.email) || !text(row.contactName) || !text(row.currentTitle)) continue;
  if (!grouped.has(row.Company)) grouped.set(row.Company, []);
  grouped.get(row.Company).push(row);
}

const emailRows = [];
remainingCompanies.forEach((company, companyIndex) => {
  const contacts = (grouped.get(company.Company) ?? [])
    .sort((a, b) => Number(a.sourceContactRow) - Number(b.sourceContactRow));
  contacts.forEach((row, indexWithinCompany) => {
    emailRows.push({ row, draft: buildEmail(row, companyIndex, indexWithinCompany) });
  });
});

function validate() {
  const problems = [];
  if (remainingCompanies.length !== 80) problems.push("Expected 80 companies, found " + remainingCompanies.length);
  const emails = emailRows.map(({ row }) => text(row.email).toLowerCase());
  if (new Set(emails).size !== emails.length) problems.push("Duplicate recipient email detected");
  for (const company of remainingCompanies) {
    if (!(grouped.get(company.Company) ?? []).length) problems.push("No contact for " + company.Company);
  }
  const approvedStarts = [
    "Saw this job opening:", "Application:", "CS Graduate Interested in", "Software Engineer -",
    "Built and Fine-Tuned Local LLMs", "AI Engineer -", "Interested in", "New Grad SWE -",
  ];
  for (const { row, draft } of emailRows) {
    const local = [];
    if (!draft.body.startsWith("Hi " + firstName(row.contactName) + ",")) local.push("greeting mismatch");
    if (!draft.body.includes(text(row.Company))) local.push("company missing");
    if (!draft.body.includes(text(row["Best Matching Opening"]))) local.push("exact title missing");
    if (!draft.body.includes("Outside work,")) local.push("personal project paragraph missing");
    if (!draft.body.includes("Professionally,")) local.push("professional paragraph missing");
    if (!approvedStarts.some((start) => draft.subject.startsWith(start))) local.push("subject family not approved");
    if (draft.wordCount < 110 || draft.wordCount > 205) local.push("word count " + draft.wordCount);
    if (/the kind of (work|product|problem)/i.test(draft.body)) local.push("banned phrase");
    if (/\[[^\]]+\]\(https?:/i.test(draft.body) || /<a\b/i.test(draft.body)) local.push("malformed link markup");
    if (/\b(FHIR|HIPAA|Cerner experience)\b/i.test(draft.body)) local.push("unsupported domain claim");
    if (/[;—]/.test(draft.body)) local.push("disallowed punctuation");
    if (local.length) problems.push(row.email + ": " + local.join(", "));
  }
  for (const company of remainingCompanies) {
    const bodies = emailRows.filter(({ row }) => row.Company === company.Company).map(({ draft }) => draft.body);
    if (new Set(bodies).size !== bodies.length) problems.push("Interchangeable duplicate body at " + company.Company);
  }
  if (problems.length) throw new Error("Draft QA failed:\n" + problems.join("\n"));
}

validate();

const workbook = Workbook.create();
const summary = workbook.worksheets.add("Summary");
const companiesSheet = workbook.worksheets.add("Selected Companies");
const draftsSheet = workbook.worksheets.add("Email Drafts");

const colors = {
  navy: "#16324F",
  blue: "#2F75B5",
  pale: "#EAF3F8",
  stripe: "#F5F9FC",
  green: "#E2F0D9",
  yellow: "#FFF2CC",
  border: "#CDD8E3",
  text: "#203040",
};

function styleHeader(sheet, range) {
  sheet.getRange(range).format = {
    fill: colors.navy,
    font: { bold: true, color: "#FFFFFF", size: 10 },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "all", style: "thin", color: colors.border },
  };
}

function stripeRows(sheet, startRow, endRow, lastColumn) {
  for (let row = startRow; row <= endRow; row += 2) {
    sheet.getRange("A" + row + ":" + lastColumn + row).format.fill = colors.stripe;
  }
}

const directCount = emailRows.filter(({ draft }) => draft.fit.decision === "Direct or close match").length;
const adjacentCount = emailRows.length - directCount;
const uniqueEmails = new Set(emailRows.map(({ row }) => text(row.email).toLowerCase())).size;
const avgWords = emailRows.reduce((sum, item) => sum + item.draft.wordCount, 0) / emailRows.length;
const summaryValues = [
  ["First 80 Remaining Companies - Recipient-Specific Outreach", null, null, null],
  ["Draft workbook only. No Gmail messages were created or sent.", null, null, null],
  [null, null, null, null],
  ["Metric", "Value", null, "Interpretation"],
  ["Selected companies", null, null, "First 80 companies from the remaining-company pool in original rank order"],
  ["Drafted contacts", null, null, "Every credible listed contact retained, including multiple people at the same company"],
  ["Unique recipient emails", uniqueEmails, null, "Duplicate-email QA passed"],
  ["Direct or close-match emails", null, null, "Title appears individual-contributor or early-career accessible"],
  ["Adjacent-role asks", null, null, "Senior or specialized title acknowledged honestly; email asks for a closer opening"],
  ["Average email word count", null, null, "Concise enough for cold outreach while retaining concrete proof"],
  ["Research decision", "No new web research", null, "Source already contained exact opening, company overview, contact role, email, and LinkedIn evidence"],
  [null, null, null, null],
  ["Writing control", "Applied", null, "write_email.md used as the authoritative strategy and wording standard"],
  ["Recipient differentiation", "Applied", null, "Same-company drafts vary by recipient authority, subject, proof order, and ask"],
  ["Experience handling", "Title-based", null, "Source did not include years. Direct vs adjacent decisions are explicitly labeled"],
  ["Required review", "Yes", null, "Check job is still live and attach the correct resume before sending"],
  [null, null, null, null],
  ["Proof asset", "URL", null, "When used"],
  ["WORT.AI", WORT_URL, null, "Agent, backend, retrieval, infrastructure, and debugging evidence"],
  ["Owning Your Language Model", MODEL_URL, null, "Local-model training, transformer implementation, and evaluation evidence"],
];
summary.getRange("A1:D20").values = summaryValues;
summary.mergeCells("A1:D1");
summary.mergeCells("A2:D2");
summary.getRange("A1:D1").format = { fill: colors.navy, font: { bold: true, color: "#FFFFFF", size: 18 }, verticalAlignment: "center" };
summary.getRange("A2:D2").format = { fill: colors.pale, font: { italic: true, color: colors.text, size: 11 }, verticalAlignment: "center" };
summary.getRange("A4:D4").format = { fill: colors.blue, font: { bold: true, color: "#FFFFFF" }, borders: { preset: "all", style: "thin", color: colors.border } };
summary.getRange("A5:D16").format = { wrapText: true, verticalAlignment: "top", borders: { preset: "all", style: "thin", color: colors.border } };
summary.getRange("A18:D18").format = { fill: colors.blue, font: { bold: true, color: "#FFFFFF" }, borders: { preset: "all", style: "thin", color: colors.border } };
summary.getRange("A19:D20").format = { wrapText: true, verticalAlignment: "top", borders: { preset: "all", style: "thin", color: colors.border } };
summary.getRange("B5").formulas = [["=COUNTA('Selected Companies'!B2:B81)"]];
summary.getRange("B6").formulas = [["=COUNTA('Email Drafts'!F2:F" + (emailRows.length + 1) + ")"]];
summary.getRange("B8").formulas = [["=COUNTIF('Email Drafts'!P2:P" + (emailRows.length + 1) + ",\"Direct or close match\")"]];
summary.getRange("B9").formulas = [["=COUNTIF('Email Drafts'!P2:P" + (emailRows.length + 1) + ",\"Adjacent-role ask\")"]];
summary.getRange("B10").formulas = [["=AVERAGE('Email Drafts'!Q2:Q" + (emailRows.length + 1) + ")"]];
summary.getRange("B10").format.numberFormat = "0.0";
summary.getRange("A1:D1").format.rowHeight = 34;
summary.getRange("A2:D2").format.rowHeight = 28;
summary.getRange("A4:D20").format.rowHeight = 32;
summary.getRange("A1:A20").format.columnWidth = 33;
summary.getRange("B1:B20").format.columnWidth = 34;
summary.getRange("C1:C20").format.columnWidth = 3;
summary.getRange("D1:D20").format.columnWidth = 72;
summary.freezePanes.freezeRows(4);
summary.showGridlines = false;

const companyHeaders = [
  "Rank", "Company", "Listed Opening", "Category", "Posted Age", "Location", "Work Arrangement",
  "Role Match", "Experience Assessment", "Outreach Decision", "Contacts Drafted", "Company Context",
  "Job URL", "Company URL",
];
const companyData = remainingCompanies.map((row) => {
  const fit = fitFor(row);
  return [
    row.Rank, row.Company, row["Best Matching Opening"], row.Category, row["Posted Age"], row.Location,
    row["Work Arrangement"], row["Role Match"], fit.note, fit.decision,
    (grouped.get(row.Company) ?? []).length, text(row.companyOverview), row["Job URL"], row["Company URL"],
  ];
});
companiesSheet.getRangeByIndexes(0, 0, companyData.length + 1, companyHeaders.length).values = [companyHeaders, ...companyData];
companiesSheet.tables.add("A1:N" + (companyData.length + 1), true, "SelectedCompaniesTable");
styleHeader(companiesSheet, "A1:N1");
companiesSheet.getRange("A2:N" + (companyData.length + 1)).format = {
  wrapText: true,
  verticalAlignment: "top",
  font: { size: 9, color: colors.text },
  borders: { preset: "all", style: "thin", color: colors.border },
};
stripeRows(companiesSheet, 3, companyData.length + 1, "N");
companiesSheet.getRange("A1:N1").format.rowHeight = 34;
companiesSheet.getRange("A2:N" + (companyData.length + 1)).format.rowHeight = 86;
const companyWidths = [8, 22, 38, 20, 17, 22, 17, 11, 54, 21, 13, 80, 38, 34];
companyWidths.forEach((width, index) => companiesSheet.getRangeByIndexes(0, index, companyData.length + 1, 1).format.columnWidth = width);
companyData.forEach((row, index) => {
  companiesSheet.getRange("J" + (index + 2)).format.fill = row[9] === "Direct or close match" ? colors.green : colors.yellow;
});
companiesSheet.freezePanes.freezeRows(1);
companiesSheet.showGridlines = false;

const draftHeaders = [
  "Rank", "Company", "Listed Opening", "Contact Name", "Current Title", "Email", "Email Type",
  "LinkedIn URL", "Recipient Type", "Subject", "Draft Email", "Evidence Lane", "Ask Type",
  "Experience Assessment", "Gap Handling", "Outreach Decision", "Word Count", "Variation Key",
  "Review Status", "Job URL", "Company URL", "Search Evidence",
];
const draftData = emailRows.map(({ row, draft }) => [
  row.Rank, row.Company, row["Best Matching Opening"], row.contactName, row.currentTitle, row.email, row.emailType,
  row.linkedInUrl, draft.recipient.type, draft.subject, draft.body, draft.lane,
  draft.fit.decision === "Direct or close match" ? draft.recipient.directAsk : draft.recipient.adjacentAsk,
  draft.fit.note, draft.fit.gap, draft.fit.decision, draft.wordCount, draft.variationKey,
  "Draft - verify live role and attach resume before sending", row["Job URL"], row["Company URL"], row.searchEvidence,
]);
draftsSheet.getRangeByIndexes(0, 0, draftData.length + 1, draftHeaders.length).values = [draftHeaders, ...draftData];
draftsSheet.tables.add("A1:V" + (draftData.length + 1), true, "EmailDraftsTable");
styleHeader(draftsSheet, "A1:V1");
draftsSheet.getRange("A2:V" + (draftData.length + 1)).format = {
  wrapText: true,
  verticalAlignment: "top",
  font: { size: 9, color: colors.text },
  borders: { preset: "all", style: "thin", color: colors.border },
};
stripeRows(draftsSheet, 3, draftData.length + 1, "V");
draftsSheet.getRange("A1:V1").format.rowHeight = 34;
draftsSheet.getRange("A2:V" + (draftData.length + 1)).format.rowHeight = 228;
const draftWidths = [
  8, 21, 38, 20, 31, 29, 11, 32, 25, 43, 90, 25, 27, 48, 31, 21, 11, 44, 34, 38, 34, 62,
];
draftWidths.forEach((width, index) => draftsSheet.getRangeByIndexes(0, index, draftData.length + 1, 1).format.columnWidth = width);
draftData.forEach((row, index) => {
  draftsSheet.getRange("P" + (index + 2)).format.fill = row[15] === "Direct or close match" ? colors.green : colors.yellow;
});
draftsSheet.freezePanes.freezeRows(1);
draftsSheet.showGridlines = false;

const exportBlob = await SpreadsheetFile.exportXlsx(workbook);
await exportBlob.save(outputPath);

const result = {
  outputPath,
  selectedCompanies: remainingCompanies.length,
  draftedContacts: emailRows.length,
  uniqueRecipientEmails: uniqueEmails,
  directOrClose: directCount,
  adjacentRoleAsks: adjacentCount,
  averageWordCount: Number(avgWords.toFixed(1)),
  firstCompany: remainingCompanies[0]?.Company,
  lastCompany: remainingCompanies.at(-1)?.Company,
};
await fs.writeFile(outputDir + "/build-result.json", JSON.stringify(result, null, 2));
console.log(JSON.stringify(result, null, 2));
