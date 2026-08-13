# Apollo Email Extraction Notes

## Scope
- Source workbook: `yc_companies.xlsx`
- Sheet: `Companies`
- Input column: J (`Founder LinkedIn URLs`)
- After the scope correction, process every LinkedIn URL in column J, not only the first two.
- Exact unique URLs processed: 593
- Apollo email results: 470 addresses; 466 marked `verified`
- No phone reveal, phone enrichment, organization enrichment, or email guessing was used.

## Repeatable extraction method
1. Read each non-empty column-J cell and parse lines in the form `Person Name: LinkedIn URL`.
2. Preserve the source row number, company name, website, person name, and exact LinkedIn URL.
3. Deduplicate only exact repeated LinkedIn URLs.
4. Call Apollo's people bulk match endpoint in batches of up to 10.
5. Pass only `name`, `linkedin_url`, and the source `organization_name`.
6. Keep `reveal_personal_emails=false` and `reveal_phone_number=false`.
7. Map Apollo's `matches[i]` back to the input person at index `i`; a null match stays blank.
8. Write only Apollo's returned `email` value. Never infer an address from a company domain or naming pattern.
9. Group successful contacts by original Excel row and write them into column Q, `Gmail`, as:
   `Name, email; Name, email`
10. Leave the cell blank when no email is returned.

## Corrections learned
- The first pass capped each company at two people and produced 556 candidates. The correct rule is every LinkedIn URL in column J, which produced 593 candidates.
- Apollo's response includes profile metadata automatically, but only the returned email field is retained.
- The original row number must travel with every lookup; otherwise contacts from companies with multiple founders can be written to the wrong row.
- Do not rerun a completed batch: successful matches spend credits and cannot be undone.
- Store compact results after each batch so an interrupted run can resume without re-enriching earlier URLs.

## Final workbook mapping
- Output workbook: `yc_companies_with_gmails.xlsx`
- New column: Q, header `Gmail`
- Rows with at least one email: 290
- Total email entries written: 470
- Unresolved/no-email entries remain blank.

