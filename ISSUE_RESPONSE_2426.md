# Status check and confirmation request - issue #2426

Sources checked: 2026-12-20 (UTC+8); live checks run around 2026-12-19 16:36 UTC.

## Scope and AI disclosure

As stated in the original issue, this proposal was prepared with AI assistance. This follow-up summary was also assembled with AI assistance from the public sources cited below. It does two things only: (1) records what can be verified from those sources, and (2) lists what still needs maintainer confirmation.

Nothing has been started: no tutorial draft, example code, tests, or pull request have been written or submitted; no existing project files have been modified, and no tutorial, example, test, or implementation file has been added. This reply is a standalone confirmation-stage note. The proposal remains in the confirmation stage, and I will wait for maintainer confirmation before starting.

## Answers at a glance

| # | Question | Short answer | Status |
|---|----------|--------------|--------|
| Q1 | Is the $25 recurring tutorial bounty still funded? | Listed in BOUNTIES.md on main, but current funding cannot be verified from public sources. | Listing verified; funding: Pending maintainer confirmation |
| Q2 | Can this topic be reserved for this account? | Claim issue was opened in the required format, but reservation is not yet effective. | Request filed; reservation: Pending maintainer confirmation |
| Q3 | Are AI-assisted drafting and testing eligible? | No AI-specific policy was found in tracked text files checked across the repository. | No rule found; eligibility: Pending maintainer confirmation |
| Q4 | Is payment through GitHub Sponsors available? | Declared in docs and FUNDING.yml, but an unauthenticated public check could not access a Sponsors page for bad-antics. | Declared in docs; availability: Pending maintainer confirmation |

## Q1 - Is the $25 recurring tutorial bounty still funded?

Direct answer: The $25 recurring tutorial bounty is still listed in BOUNTIES.md on main, but its current funding cannot be verified from public sources; I am treating it as unconfirmed until a maintainer confirms.

Verified (repository):
- BOUNTIES.md:124-127 lists the recurring micro-bounty: "$25 - write a blog post tutorial for any single stdlib module (must include a runnable example and a pinned test vector)".
- BOUNTIES.md:6-8 states that bounties are paid from the project's sponsor revenue; BOUNTIES.md:145 states payment is made within 14 days of merge.
- BOUNTIES.md:3-4 states the terms: first-come, first-merged; one bounty per person per quarter.
- BOUNTIES.md on main was last changed in commit f810488002 on 2026-04-24 (GitHub commits API for path BOUNTIES.md).

Not verified / needs maintainer confirmation:
- No public balance, payout record, or claim log was found. BOUNTIES-LOG.md, referenced at BOUNTIES.md:133, does not exist in the repository: local checkout has no such file and the GitHub contents API returns HTTP 404.
- Issue #2426 has no maintainer reply as of the check time (see Q2).
- The link to sponsor revenue is not currently visible through GitHub Sponsors (see Q4).

## Q2 - Can this topic be reserved for this account?

Direct answer: The proposal has been submitted in the claim format BOUNTIES.md asks for, but the topic is not reserved yet; the process described in BOUNTIES.md is for maintainers to mark the issue as taken, and that step has not been recorded as of the check time.

Verified (repository; live check 2026-12-20 UTC+8):
- Process: BOUNTIES.md:10-11 asks contributors to open an issue titled "[bounty] <name>" before starting so maintainers can mark it taken. BOUNTIES.md:133 says claimed bounties are dropped in BOUNTIES-LOG.md.
- Issue #2426 is open, was created on 2026-12-19T08:22:43Z by eldorado-331, and its title starts with "[bounty]". It has no assignee, no milestone, and no linked pull request; its only label is "enhancement".
- The only comment on #2426 is from a third-party account (rishn1920, author association NONE) on 2026-12-19T08:24:39Z posting "/opire try". It is not a maintainer confirmation.
- BOUNTIES-LOG.md does not exist in the repository (HTTP 404 from the GitHub contents API).

Not verified / needs maintainer confirmation:
- Whether the topic has now been marked as taken for eldorado-331, how that is recorded (assignee, label, or BOUNTIES-LOG.md entry), whether an earlier claim exists, and whether the "one bounty per person per quarter" limit (BOUNTIES.md:3) affects this claim.

## Q3 - Are AI-assisted drafting and testing eligible under the bounty?

Direct answer: A search of tracked text files across the repository found no AI-specific policy or guidance on AI-assisted drafting or testing, so eligibility is unconfirmed and needs a maintainer decision; I cannot assume it is permitted.

Verified (repository):
- BOUNTIES.md:137-145 lists the rules: "Original work, MIT-licensed, your own copyright" (line 139); signed-off commits via git commit -s (line 140); test coverage matching the style of the lane, with tests/stdlib_spiral_wave_*.ltl as the bar (lines 141-142); the right to refuse a submission but not without a written reason on the PR, first-submitted-first-reviewed (lines 143-144); payment within 14 days of merge (line 145).
- A working-tree search of tracked text files (including BOUNTIES.md, CONTRIBUTING.md, README.md, PULL_REQUEST_TEMPLATE.md, .github/, and docs/) found no AI-specific policy or guidance; AI-related matches elsewhere refer to product features, examples, or tooling, not contribution policy. CONTRIBUTING.md:162-165 states only that contributions are licensed under the same license as the project.
- The original issue states that the proposal was prepared with AI assistance.

Not verified / needs maintainer confirmation:
- How the rule "Original work, MIT-licensed, your own copyright" at BOUNTIES.md:139 applies to AI-assisted drafting and testing.
- Whether any AI-use disclosure, human review, or test-execution requirements apply.

## Q4 - Is payment through GitHub Sponsors available?

Direct answer: BOUNTIES.md and .github/FUNDING.yml list GitHub Sponsors as a funding/payment option, but as of 2026-12-20 an unauthenticated public check could not access a Sponsors page for bad-antics (the URL redirects to the profile page with HTTP 302), so GitHub Sponsors payout availability cannot be confirmed and needs maintainer confirmation.

Verified (repository; live check 2026-12-20 UTC+8):
- BOUNTIES.md:3-4 lists the payment options: "GitHub Sponsors, Ko-Fi, or BTC/LN - contributor's choice".
- .github/FUNDING.yml:1-2 declares github: bad-antics and custom: ["https://lateralus.dev"].
- Live check (unauthenticated, 2026-12-20 UTC+8): GET https://github.com/sponsors/bad-antics returns HTTP 302 with Location https://github.com/bad-antics, and the profile page shows no Sponsor button. A control request to a known sponsorable account returned HTTP 200 under the same check. This shows only that the Sponsors page was not reachable in this public check; account billing settings are not visible without authentication.
- No Ko-Fi URL, BTC address, or Lightning address was found in the repository.

Not verified / needs maintainer confirmation:
- Whether GitHub Sponsors payout is enabled for bad-antics; if it is not, which payment method is currently usable (Ko-Fi, BTC/LN, or another method) and the corresponding details.

## What needs maintainer confirmation

Before any work starts, I am requesting a maintainer to confirm:

1. Whether the $25 recurring tutorial bounty is currently funded and available.
2. Whether the topic "stdlib/testing.ltl tutorial - catching an off-by-one error with assert_eq" can be reserved for eldorado-331, and how the reservation is recorded (assignee, label, or BOUNTIES-LOG.md entry).
3. Whether AI-assisted drafting and testing are eligible under the rules at BOUNTIES.md:137-145, including how "Original work, MIT-licensed, your own copyright" applies and what disclosure or review is expected.
4. Which payment method is currently available: whether GitHub Sponsors can be used, and if not, the details for Ko-Fi, BTC/LN, or another method.

As noted at BOUNTIES.md:147, questions can also be sent by email to bounties@lateralus.dev.

## Planned next step after confirmation (not started)

If the points above are confirmed, I plan to write one blog-post tutorial for the single stdlib module stdlib/testing.ltl, covering the 15-minute block-boundary off-by-one billing example using assert_eq as proposed in the original issue. In line with BOUNTIES.md:126-127, it will include a runnable example and a pinned test vector; in line with BOUNTIES.md:140, commits will be signed off with git commit -s; test coverage will follow the style referenced at BOUNTIES.md:141-142.

No tutorial draft, code, tests, or pull request have been written or submitted yet, and no existing project files have been modified.

## Evidence sources and snapshot

Repository (snapshot commit e45f84e, 2026-12-19):
- BOUNTIES.md:3-11 and BOUNTIES.md:124-147 (bounty terms, claim process, recurring micro-bounties, rules, contact)
- .github/FUNDING.yml:1-2 (GitHub Sponsors entry)
- CONTRIBUTING.md:162-165 (license) and CONTRIBUTING.md:173-213 (no box-drawing characters policy)
- stdlib/testing.ltl:8-12 (assert_eq) and stdlib/testing.ltl:110-124 (describe/it)

Live checks (2026-12-19 around 16:36 UTC / 2026-12-20 UTC+8):
- Issue #2426 and comments: https://github.com/bad-antics/lateralus-lang/issues/2426 (open; 1 comment from rishn1920; no assignee; no linked PR)
- BOUNTIES.md history: latest commit f810488002, 2026-04-24 (GitHub commits API for path BOUNTIES.md)
- GitHub Sponsors: https://github.com/sponsors/bad-antics returns HTTP 302 to https://github.com/bad-antics
- BOUNTIES-LOG.md: GitHub contents API returns HTTP 404

Live status can change after the check time; the statements above reflect the sources as of 2026-12-20 (UTC+8).
