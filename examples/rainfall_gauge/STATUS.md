# Administrative Status (issue #2195)

本文件只记录资格与付款相关的事实和来源，不构成认领或提交。技术实现与性能结果
见 `README.md` 与 `results/`。

## 来源核查记录

### 1. Issue #2195

- URL: https://github.com/bad-antics/lateralus-lang/issues/2195
- 抓取时间: 2026-12-19T19:52Z（页面数据）
- 标题: `[bounty] Python port for rainfall gauge resets and storm totals`
- 作者: WhiteSailLabs
- 创建时间: 2026-12-17T09:33:06Z；更新时间: 2026-12-17T09:45:58Z
- 状态: OPEN，项目状态 Backlog
- Assignees: 无（No one assigned）
- Labels / Milestone / Projects / Linked PRs: 无
- 评论数: 0（`totalCommentsCount: 0`，timeline 为空）；**没有维护者回复**
- Issue 原文要求: 询问 Codex 协助是否 eligible、$25 recurring Python port slot
  是否开放、中国大陆银行付款是否可行，并明确 "Please leave this unassigned if
  the listed payout methods are the only options."

### 2. 仓库官方规则 `BOUNTIES.md`

- 第 3-4 行: "Payment via GitHub Sponsors, Ko-Fi, or BTC/LN -- contributor's
  choice."（仅列出这三种付款方式，未列出银行转账或中国大陆银行付款）
- 第 10-11 行: "If you want to claim a bounty, open an issue titled `[bounty]
  <name>` on the repo before you start so we can mark it taken."
- 第 124-131 行 Recurring micro-bounties: "$25 -- port any idiomatic 50-line
  Python/Go/Rust program to Lateralus (must compile with `lateralus c` and beat
  the original on wall time)"；"Drop them in `BOUNTIES-LOG.md` when claimed;
  we'll review and pay weekly."
- 第 137-145 行 Rules: 原创、MIT、签名提交、测试覆盖、14 天内付款。未提及
  AI/Codex 协助是否允许。其中 "Original work, MIT-licensed, your own
  copyright" 对 Codex 协助的资格没有明确说明。

## 逐项状态

| 事项 | 状态 | 依据 |
|---|---|---|
| Codex 协助是否允许 | 待确认（pending maintainer confirmation） | Issue #2195 无评论/无维护者回复；BOUNTIES.md 无 AI/Codex 政策条款，不能自行假定 eligible |
| $25 Python port 槽位是否开放 | 未获确认 | Issue 为 OPEN 且无 assignee，但无维护者确认槽位与规则；未预留、未认领 |
| 中国大陆银行付款是否可行 | 按现有官方规则不可用 | BOUNTIES.md 仅列出 GitHub Sponsors、Ko-Fi、BTC/LN；issue 要求若仅列出的付款方式可用则保持未分配 |
| 技术性能条件（编译后移植须在 wall time 胜过 Python） | 本次实测满足 | `results/benchmark.json`: median 0.001368 s vs 0.052250 s，`compiled_port_wins: true`；仅为技术结果 |

## 实际处理结果

- 任务保持**未分配**：未在 GitHub 上 assign 该 issue，也未做任何外部状态修改。
- **未认领槽位**：未新建或修改 `BOUNTIES-LOG.md`，未在 issue 中预留/申请。
- **未申请付款、未添加付款方式**：不假定也不扩展中国大陆银行付款渠道。
- Codex 协助资格与付款可行性均标记为**待维护者确认**；在获得可追溯确认前，不声称
  已确认，也不以技术产出替代行政确认。
- `results/` 中的性能结论只说明该 issue 的提交性能条件在本次实测中成立，不等于
  已满足资格、槽位或付款条件，也不代表已经提交。

若维护者后续在 issue #2195 或官方规则中给出明确确认，应由人工重新核对来源后再
决定是否提交和认领。
