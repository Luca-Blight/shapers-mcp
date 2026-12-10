---
name: shapers-shortlist
description: Use Shapers MCP to find engineers or researchers for a role brief and produce a shortlist with attributed public work, source links, and unanswered hiring questions.
---

# Build a shortlist from public work

Extract the work the hire will own, required outcomes, and preferences from the brief. Preserve the user's location constraint if they specify one. Keep tool names and example projects as preferences unless the brief requires them.

Call the connected Shapers `find_candidates` tool with the brief as `input`. Pass `location` only when required. Read the structured candidates and coverage fields. If the account is out of credits or the service fails, report the error and stop. If the service returns zero results, report the coverage note. State when results are degraded or only partially screened.

For each promising match, inspect the linked public work. Identify the credited role and the exact change, publication, or result that supports a requirement. If the initial match links only to a project, find the individual's attributed artifact or mark their specific contribution unverified. Use the returned stable identifier for any necessary `get_profile` lookup. Keep each source identity separate unless there is evidence linking the accounts.

Return the person's name or public handle, their credited contribution, a direct source link, the requirement it supports, and one unresolved requirement with a follow-up question. Keep unsupported matches out of the shortlist. Leave interest, availability, and production ownership unknown unless directly evidenced. A shortlist request ends with the report.
