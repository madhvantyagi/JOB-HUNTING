# Applied Job Mistakes and Fixes

This file records problems we hit while applying to jobs and the fixes that make the process smoother.

The point is not to be perfect. The point is to reduce friction on the next application.

## Common browser / application problems

- Opening the wrong tab or switching away from the active job tab.
- Reloading pages repeatedly when the form is just slow.
- Clicking buttons too early before the page is ready.
- Missing hidden or nested buttons because the visible page state was not checked first.
- Losing context after a navigation or redirect.
- Forgetting to track which jobs were already applied to.
- Re-deriving the same personal details and form answers on every application.

## What usually works better

- Read the current job context first.
- Check `chat_memory.md` before starting a batch of applications.
- Check `generalJobfill.md` for defaults before answering a form.
- Check `AppliedJob.md` before submitting so we do not duplicate an application.
- Use screenshots to verify what is actually visible before clicking.
- Wait for the page to finish loading instead of reloading it.
- Prefer the active visible browser tab over guessing from history.
- If a form is partially filled, continue from the current state instead of starting over.

## Prioritized reading order

When starting a job application session, read files in this order:

1. `chat_memory.md`
2. `generalJobfill.md`
3. `AppliedJob.md`
4. `MadhvanTyagiResume.md`
5. `Resumes/MadhvanTyagi_op2.pdf` if visual confirmation is needed

## Browser harness lessons

- Use the harness setup flow only when the daemon is not attached.
- When a tab needs to be visible, activate it so the user can see the active state.
- Verify after every meaningful action with a screenshot or page state check.
- If a button does not click, inspect whether the tab is stale, the page is still loading, or the element is hidden behind a different overlay.
- Do not assume a navigation succeeded just because the URL changed.

## Applying workflow

- Start from the job listing, not the application form.
- Capture the job title, company, and URL before submitting.
- Decide whether the role is worth applying before filling anything long.
- Use the resume PDF for upload if the platform asks for a file.
- Add the application to `AppliedJob.md` immediately after submitting.

## Mistakes to avoid repeating

- Reopening already completed tabs.
- Refreshing forms without a reason.
- Clicking in a way that depends on exact pixel luck.
- Reusing stale assumptions about sponsor fields or eligibility fields.
- Skipping the tracking file and trying to remember everything in chat.

