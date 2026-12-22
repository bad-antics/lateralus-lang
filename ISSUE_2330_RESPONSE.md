# Eligibility response - issue #2330

This is an eligibility answer based on the repository snapshot at commit
`e45f84e`. It addresses only the questions asked before starting work. It is
not a claim or reservation, and it includes no implementation or benchmark
code.

## 1. Summary

| Question | Answer | Status |
|---|---|---|
| Is the $25 Python port still funded and open? | The recurring $25 port micro-bounty is listed in `BOUNTIES.md`, but real-time funding and availability cannot be confirmed from a static repo snapshot. Maintainer confirmation is needed. | Documented / live status unconfirmed |
| Would the proposed scope qualify? | The proposed scope matches the published recurring micro-bounty description, conditional on the stated requirements (idiomatic ~50-line Python original, Lateralus port compiling with `lateralus c`, and actually beating the original on wall time) and maintainer confirmation. | Conditional |
| Is AI-assisted work with OpenAI Codex acceptable? | No explicit AI-assistance or Codex policy was found in the repository documentation. This cannot be confirmed from the published docs. | Unconfirmed |
| Is there a non-crypto payout route that allows withdrawal in CNY? | `BOUNTIES.md` names GitHub Sponsors and Ko-Fi as non-crypto options, plus BTC/LN. The repository does not document payout currencies or CNY withdrawal support for any route. | Unconfirmed |

## 2. Is the $25 port bounty still funded and open?

The recurring micro-bounty entry in `BOUNTIES.md` (section "Recurring
micro-bounties", lines 124-133; entry at lines 128-130) reads:

> **$25** - port any idiomatic 50-line Python/Go/Rust program to
> Lateralus (must compile with `lateralus c` and beat the original
> on wall time)

Notes on matching the entry:

- This is a generic recurring port bounty, not a separately named "$25 Python
  port" item. A Python program port falls under its "any idiomatic 50-line
  Python/Go/Rust program" wording.
- The document also states that bounties are paid from the project's sponsor
  revenue (`BOUNTIES.md`, lines 6-8).
- Recurring micro-bounties are submitted by recording them in
  `BOUNTIES-LOG.md` when claimed, and the project says it reviews and pays
  weekly (`BOUNTIES.md`, line 133). The general rules separately state payment
  is in 14 days of merge (`BOUNTIES.md`, line 145). The document does not
  explain how these two payment-timing statements relate, so which one applies
  to recurring micro-bounties needs maintainer clarification.

What the repository can and cannot establish:

- It establishes that the $25 port micro-bounty is listed in the current
  `BOUNTIES.md` snapshot under "Recurring micro-bounties".
- It does not establish live funding, remaining budget, or current
  availability. `BOUNTIES.md` is a static document, and there is no
  `BOUNTIES-LOG.md` in this repository snapshot to check existing claims.
- Relevant general constraints: first-come, first-merged; one bounty per person
  per quarter (`BOUNTIES.md`, lines 3-4); first-submitted-first-reviewed
  (`BOUNTIES.md`, lines 143-144).

Conclusion: listed as available in the published docs, but whether it is
currently funded and open in real time must be confirmed by a maintainer.

## 3. Would the proposed scope qualify?

### 3.1 Scope mapping

| Proposed item | `BOUNTIES.md` requirement | Assessment |
|---|---|---|
| ~50-line Python reference | "any idiomatic 50-line Python/Go/Rust program" (lines 128-129) | Python is an accepted source language; the original should be idiomatic and about 50 lines. |
| Lateralus port | "port ... to Lateralus" (lines 128-129) | Matches. |
| Native `lateralus c` build compared with Python on identical inputs | "must compile with `lateralus c` and beat the original on wall time" (lines 129-130) | Compiling with `lateralus c` matches. Qualification requires the Lateralus build to actually beat the Python original on wall time; merely comparing the two does not by itself satisfy the "beat the original" condition. |
| Results checked before timing | Consistent with correctness-first benchmarking and the test-coverage rule (lines 141-142) | Fits the proposal, but does not replace the wall-time requirement. |
| Aligned 15-minute intervals, average of 15 one-minute readings, ties keep the first interval | Algorithm behavior proposed in the issue | Consistent with the proposal; see 3.2 for the numeric example. |

The timing boundary for "beat the original on wall time" is not defined in
`BOUNTIES.md`: it does not state whether wall time includes process startup,
input loading, or output, nor whether runs are repeated or warmed up. That
boundary should be confirmed with the maintainer so both implementations are
measured identically.

Conclusion: under the published description, the proposed scope fits the
recurring $25 port micro-bounty, subject to satisfying the conditions above
(idiomatic ~50-line Python original, `lateralus c` compilation, and beating
the original on wall time) and to maintainer confirmation.

### 3.2 Numeric example and tie rule

The issue's readings are partitioned into non-overlapping aligned windows of 15
consecutive one-minute readings:

- First window: 14 readings of 1,000 W followed by 1 reading of 4,000 W.
  Total = 14 * 1,000 + 4,000 = 18,000 W. Average = 18,000 / 15 = 1,200 W.
- Second window: 15 readings of 1,200 W. Total = 15 * 1,200 = 18,000 W.
  Average = 18,000 / 15 = 1,200 W.

Both windows average 1,200 W. To keep the first interval on a tie, the
implementation must only replace the current best window when a later window's
average is strictly greater (not equal). The first window therefore remains
the winner.

### 3.3 Submission rules and claim process

The rules in `BOUNTIES.md` (lines 137-147) that apply to a future submission:

- Original work, MIT-licensed, your own copyright (line 139).
- Signed-off commits (`git commit -s`) (line 140).
- Test coverage matching the style of the relevant lane (lines 141-142).
- The project may refuse a submission, but will give a written reason on the
  PR; first-submitted-first-reviewed (lines 143-144).
- Payment is in 14 days of merge (line 145); for recurring micro-bounties the
  document also says review and pay weekly (line 133). The relationship
  between these two statements is not explained and needs maintainer
  clarification.
- To claim, open an issue titled `[bounty] <name>` before starting so it can
  be marked taken (lines 10-11). This issue already uses a `[bounty]` title,
  but no reservation or claim is made by this response.

## 4. Is AI-assisted work with OpenAI Codex acceptable?

Searched for an explicit policy in `BOUNTIES.md`, `CONTRIBUTING.md`,
`README.md`, `PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/`, and
`.github/FUNDING.yml`. None of these documents state whether AI-assisted
implementation or testing, or OpenAI Codex specifically, is permitted or
prohibited.

The only related rules are:

- Original work, MIT-licensed, your own copyright (`BOUNTIES.md`, line 139).
- Signed-off commits (`BOUNTIES.md`, line 140).

These rules do not explicitly address AI tools, so they cannot be read as
either permission or prohibition.

Conclusion: unconfirmed. This needs a maintainer answer before starting work.

## 5. Is there a non-crypto payout route that allows withdrawal in CNY?

`BOUNTIES.md` (lines 3-4) states:

> Payment via GitHub Sponsors, Ko-Fi, or BTC/LN - contributor's choice.

Categorized:

- Non-crypto routes named: GitHub Sponsors and Ko-Fi.
- Crypto route named: BTC/LN.

Related configuration:

- `.github/FUNDING.yml` (lines 1-2) lists GitHub Sponsors for `bad-antics` and a
  custom link to `https://lateralus.dev`. It does not configure a Ko-Fi link
  and contains no currency or withdrawal information.
- The repository documentation does not mention CNY, RMB, renminbi, payout
  currencies, or withdrawal methods for either GitHub Sponsors or Ko-Fi.

Conclusion: GitHub Sponsors and Ko-Fi are the two non-crypto routes named in
`BOUNTIES.md`, but the repository does not document whether either supports
withdrawal in CNY. This cannot be confirmed from the published docs and needs
maintainer confirmation (and a check of the platform's regional support). No
other payout channel is listed, so none should be assumed.

## 6. Reservation and next steps

- This response is an eligibility answer only.
- No reservation or claim is made, and no implementation or benchmark work is
  included or started.
- Open items requiring maintainer confirmation:
  1. Whether the $25 port micro-bounty is currently funded and open.
  2. Confirmation of the proposed scope and its conditions, including the exact
     wall-time measurement boundary (process startup, input loading/output,
     repetitions/warmup).
  3. Whether AI-assisted work and OpenAI Codex are acceptable.
  4. Whether any non-crypto payout route supports withdrawal in CNY.
  5. How the weekly micro-bounty payment wording (line 133) relates to the
     14-days-after-merge rule (line 145).
- If the bounty is confirmed later, the claim step in `BOUNTIES.md` (lines
  10-11) is to open an issue titled `[bounty] <name>` before starting work.
  Questions can also go to `bounties@lateralus.dev` (`BOUNTIES.md`, line 147).

## 7. Sources

Line numbers refer to the repository snapshot at commit `e45f84e`; on GitHub
main, the same text is identified by the section headings and quoted wording.

- [`BOUNTIES.md`](https://github.com/bad-antics/lateralus-lang/blob/main/BOUNTIES.md):
  - lines 3-4: first-come/first-merged, one per person per quarter, payment
    methods
  - lines 6-8: bounties paid from sponsor revenue
  - lines 10-11: claim issue title and marking taken
  - lines 124-133: "Recurring micro-bounties" section, including the $25
    50-line Python/Go/Rust port entry (lines 128-130) and
    `BOUNTIES-LOG.md`/weekly payment (line 133)
  - lines 137-147: "Rules in a nutshell"
- [`.github/FUNDING.yml`](https://github.com/bad-antics/lateralus-lang/blob/main/.github/FUNDING.yml):
  GitHub Sponsors and custom funding link configuration
- Policy and documentation files checked for AI-assistance/Codex wording:
  `BOUNTIES.md`, `CONTRIBUTING.md`, `README.md`, `PULL_REQUEST_TEMPLATE.md`,
  `.github/ISSUE_TEMPLATE/`, `.github/FUNDING.yml`. Search terms included
  `AI-assisted`, `AI assisted`, `artificial intelligence`, `OpenAI`, `Codex`,
  `ChatGPT`, `Copilot`, `GitHub Copilot`; no matches were found in these files.
- Absence checks: no `BOUNTIES-LOG.md` in this snapshot; search terms `CNY`,
  `RMB`, `renminbi`, `yuan`, `PayPal`, `Wise`, `Alipay`, `WeChat Pay`,
  `bank transfer`, `payout`, and `withdrawal` across repository documentation
  found no payout-currency or CNY withdrawal statements; the only payment
  methods documented are those in `BOUNTIES.md`, lines 3-4.
