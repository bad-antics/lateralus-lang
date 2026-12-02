# Bounty claims

## 2026-12-02: quick_sort data loss, issue #1468

- Reporter: @duzhen2233-collab.
- Report: [Python quick_sort silently discards NaN and can return an empty list](https://github.com/bad-antics/lateralus-lang/issues/1468).
- Requested category and amount: USD 10, recurring minimal-reproducer bug report in BOUNTIES.md.
- Review state: pending maintainer confirmation of originality, eligibility, and acceptance. No award or payment has been confirmed.
- Tested revision: `09170d7e90fa283125d66fcaf5d709c55f640a03`; CPython 3.12.14; macOS 26.7.1, arm64.
- Observed behavior: `quick_sort([1.0, float("nan"), 2.0])` returns `[]`; moving NaN to the beginning returns `[1.0, 2.0]`. The report requests element preservation or explicit rejection, without imposing a NaN ordering policy.
- This entry tracks the existing report #1468. It is not another report, a second bounty request, or an algorithm fix.
- The investigation and this record used Codex AI assistance and were reviewed before submission.
