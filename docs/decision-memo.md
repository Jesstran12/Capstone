# Decision memo: NVDA valuation × Riverbend Reserve

**To:** the Riverbend Scholarship Reserve investment committee · **From:** Jess Tran, lead analyst ·
**Date:** 2026-12-10 · **Data as of:** 2026-09-30 (portfolio), 2026-09-23 (NVDA)

> **AI announcement.** I used Claude Code (Anthropic, Claude Opus 5.5) to build this system and draft parts of this
> memo; inside it, Purdue GenAI Studio reads filings, and code checks every output. Google Gemini reviewed the
> AI-written tests. I wrote all three Locked predictions with AI off. The analysis and the decision are mine.
>
> **Education, not investment advice.** A FIN 43900 course project on a hypothetical client.

## 1. Recommendation

**Part 1, the action: defer.** Hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15, with no direct
NVIDIA position, and ask whether the 6.5% objective is still achievable. **Range:** equity 30% to 35%; 30% (BIL 70 /
VTI 15 / VXUS 15) if the committee holds the 10% loss limit as a hard line (§4). Valued forward, no mix of the five
funds passes the objective (M5): the best reaches 5.03%, and the held mix 2.85%, so holding is a pause, not a pass.

**Part 2, the system: defer.** I set the condition before the test: "defer if, after VXUS is valued, no mix passes
M5." It was met. The system showed that the earlier answer rested on one fund's past returns. It moves back to
revise once the objective is answered, the bond funds are valued forward, and the VXUS growth rate is sourced.

## 2. Evidence: what joining the two projects changed

| Question | Each project alone | Integrated |
|---|---|---|
| Buy NVDA at $225.51? | P1: no; $124 ($80 to $187) | Still no: $111 ($71 to $168), one rate, one terminal rule |
| What should Riverbend hold? | P2: 65 / 0 / 0 / 20 / 15, PASS | Valued forward, no mix passes M5 |
| Does the reserve own NVDA? | Not asked | Yes, 1.27% through VTI |
| Is NVIDIA special? | Not asked | No: of 22 stocks (39.6% of VTI), only UnitedHealth is worth more than its price; VTI 12.51% → −2.03% |

NVIDIA's past 52% a year supplied about 3.3 of VTI's 12.51 points. With VTI's largest holdings valued instead, the
search chose BIL 60 / VXUS 40, which passed M5 by 0.04 points, in 51% of resampled histories, and only because
VXUS stayed on its past 10.75%. Valued like VTI (2.59% yield plus 3% growth), VXUS returns 5.59% and no mix
passes. The joined system also found a 26 bp gap between the projects' risk-free rates and a Project 1 terminal
value implying a 118% return on new capital; both are fixed, and neither changes the call. Output:
[`output/integration-run.txt`](../output/integration-run.txt).

## 3. Assumptions and what the system cannot establish

- **VXUS growth (3%) is a judgment.** At 4% still no mix passes (Locked record 3); one passes only near 5.4%.
- **Bond funds use past returns,** including 2022; at today's yields they would return more, likely below 6.5%.
- **The AI's judgment.** 12 of 18 admitted driver proposals cite quotes that never discuss their margin; the
  answer is the same without them.
- **Events.** A 100 bp rate rise lifts the held return to 3.41%; a recession lowers it to 2.27%. None reaches 6.5%.

## 4. Risks and triggers

| Trigger | Now | Action |
|---|---|---|
| 12-month return below −10% | +8.30% | Stop; move to bills |
| A 30% equity fall costs 10.50%, past the 10% limit | 35% equity | If the limit is a hard line: 70 / 0 / 0 / 15 / 15 (the fall costs 9.0%; forward return 3.14%) |
| NVIDIA 8-K naming a new CEO or CFO | Fired after the as-of date (11-12, 11-23) | Review Project 1's low case |
| NVDA below its $111 base value | $225.51 | Reopen initiation |
| Data Center revenue falls, or margin guidance below 72% | Not yet read | Rebuild the low case |

## 5. Locked Changed-Input Records

Three records, each predicted with AI off and committed before the run (validation record §4). Two tested
NVIDIA's terminal assumptions and the decision held both times. The third tested the input the defer rests on:
VXUS growth at 4% instead of 3% matched all four predicted numbers, and still no mix passes.

## 6. Committee ask

1. Defer the action: hold Project 2's weights, and decide whether to lower the objective, widen the fund menu,
   or accept a target the forward estimates say is unlikely to be met.
2. Rule the system defer until those three conditions are met.
3. Say whether the 10% loss limit is a hard line; if it is, approve cutting equity to 30%.
