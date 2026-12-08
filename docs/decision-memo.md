# Decision memo: NVDA valuation × Riverbend Reserve

**To:** the Riverbend Scholarship Reserve investment committee · **From:** Jess Tran, lead analyst ·
**Date:** _(submission date)_ · **Data as of:** 2026-09-30 (portfolio), 2026-09-23 (NVDA)

> **AI announcement.** I used Claude Code (Anthropic, model Claude Opus 5.5) to help me build this system. Claude wrote most of the code and drafted parts of this memo; the recommendation and the decision are mine. Inside the system, Purdue GenAI Studio reads company filings, proposes valuation drivers and writes short notes; code checks every output and makes every decision. I wrote both Locked predictions before each run, checked the AI's output, and made the decision. The analysis and the decision are mine.
>
> **Education, not investment advice.** This is a FIN 43900 course project on a hypothetical client, and nothing in it is a recommendation to buy or sell.

## 1. Recommendation

**Part 1, the action: defer. Hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15, and ask the
committee whether the 6.5% objective is still achievable.** No direct NVIDIA position.

- **Why defer.** The system's earlier answer, BIL 60 / VXUS 40, passed M5 by only 0.04 points, in only 51% of
  300 resampled histories, and only because VXUS was valued on its past 10.75%. Valued forward like VTI (2.59%
  dividend yield plus 3% growth = 5.59%), no mix of the five funds passes. With equity capped at 70%, the best is
  70% VXUS + 30% BIL = 5.03%, below 6.5%.
- **Biggest risk of deferring.** Project 2's mix also fails M5 once VTI is valued forward (3.63%). Holding it
  keeps the reserve where it is; it is not a passing answer.
- **The question for the committee.** On forward estimates, 6.5% is out of reach for this five-fund menu.
  Should the committee lower the objective, widen the menu, or accept a target the forward estimates say is
  unlikely to be met?
- **Conditions.** The reversal triggers in §5 still apply. The fired NVIDIA Item 5.02 trigger means the
  committee reviews Project 1's low case before the next decision.

**Part 2, the system: defer.** I set this condition before the test: "It moves to defer if, after VXUS is valued,
no mix passes M5." After VXUS was valued, no mix passes. The system did what it should: it gathered the data, ran
the analysis and showed that the earlier answer rested on one fund's past returns. The decision stays with me and
the committee. It moves back to revise once three things happen: the committee answers the objective question,
the bond funds are valued forward like the equity funds, and the VXUS growth assumption is sourced rather than
assumed.

## 2. Why: what joining the two projects changed

| Question | Each project alone | Integrated |
|---|---|---|
| Should the fund buy NVDA at $225.51? | P1: no; value $124 (range $80 to $187) at its 5.00% convention | Unchanged at the DGS10 rate and the desk's terminal rule (repair R1): $111 (range $71 to $168) |
| What should Riverbend hold? | P2: BIL 65 / VTI 20 / VXUS 15, PASS | 60 / 0 / 0 / 0 / 40 under every P1 case, PASS, with VXUS on its past return; no mix passes once VXUS is valued forward (defer, §1) |
| Does the reserve already own what the analyst says not to buy? | Not asked | Yes: 1.27% of the reserve sits in NVDA through VTI |
| Is NVIDIA a special case? | Not asked | No. Of the 22 stocks the desk values with an FCFF DCF (39.6% of VTI), only UnitedHealth is worth more than its price with the admitted AI drivers; VTI's estimate falls from 12.51% to between −4.75% and +0.38%, and the answer is again 60 / 0 / 0 / 0 / 40, PASS, with VXUS on its past return |
| Are both equity funds valued the same way? | Not asked | Not until the fix: valued forward like VTI, VXUS returns 5.59%, not 10.75%, and no mix passes M5 (the best reaches 5.03%) |

**The mechanism.** NVDA returned 52.26% a year over Project 2's 58-month window. At its 6.36% weight it
supplied about 3.3 of VTI's 12.51-point return estimate. Project 2 treated that history as an expected
return; Project 1 says the price already exceeds the high case. Replacing NVDA's history with Project 1's
view (−7.29%, −0.98% or +5.54% a year) cuts VTI's estimate to 8.72% to 9.54%, and the lowest-risk
passing mix drops VTI entirely. The portfolio still passes all seven mandate rules; volatility rises
from 5.29% to 6.15%.

**The desk confirms it is not one stock.** The same method, run on VTI's largest US companies with SEC facts
filed by 2026-09-30 and the AI drivers the guard admitted (18 of 22), finds one stock, UnitedHealth, priced
below its base value; only ExxonMobil, Procter & Gamble, UnitedHealth and Netflix offer a positive implied
return. Two checks temper the result. Prices imply a median equity risk premium of 1.61% against the desk's
4.42%, so the engine is conservative relative to the market. And 12 of the 18 admitted AI proposals cite quotes
that never discuss the margin they propose. JPM and BAC, valued with an excess-return model, are also below
their prices; they are shown in the app but not yet in the look-through.

## 3. Cross-component tests

| Test | Result | What it means |
|---|---|---|
| Contradiction: P1 "do not initiate" vs P2 holding NVDA through VTI | **Found.** 1.27% look-through. A fall to the $71 low case costs the reserve 0.87%, inside the 10% loss limit; the verdict under the low case is PASS | The contradiction is real but small in loss terms; it matters through the return estimate, not the shock |
| Shared input: the risk-free rate | **Failed, then fixed.** P1 as submitted uses 5.00%; the DGS10 value P2 holds for the September close is 5.26%, 26 bp apart (tolerance 25 bp). The capstone now reruns every P1 case at 5.26%: NVDA's base value moves from $123.93 to $120.43, the range to $78–$180 | The NVDA call does not change; the integrated system now uses one rate. P1's own engine and record are unchanged |

## 4. What the system cannot establish

- What VXUS will earn. Its forward estimate (dividend yield plus growth) depends on a growth rate that is a
  judgment: at 3% no mix passes; a mix passes only if VXUS reaches about 8%, which needs about 5.4% growth.
- What the bond funds will earn. IEF and LQD are still estimated from their past returns, which include the
  2022 rate rise; valued at today's yields they would return more, though likely still below 6.5%.
- Whether the AI's drivers are right. The guard checks that quotes are real and numbers sourced; 12 of 18
  admitted proposals cite quotes that never discuss the margin they propose. Visa is not valued (shares are
  reported only by class); JPM and BAC are valued but not yet in the look-through.
- The NVDA weight inside VTI over time; a constant weight overstates the effect.
- That NVIDIA's price will converge to any case value in five years; the conversion is a convention.
- Whether the 10% loss limit is "never" or "one year in twenty" (Project 2's open committee question).
- Anything after 2026-09-30, until the AI component has read the Q3 FY2027 release and its output has
  passed the guard.
- Whether a market event rescues the objective. The event lab (tab 5) runs an event through NVIDIA's WACC and
  pro-forma and the held mix: a 100 bp rate rise lifts the forward return from 2.85% to 3.41% (BIL earns the
  higher rate) and a recession lowers it to 2.27%; none of the presets reaches 6.5%. Event sizes are judgments.
- A sudden shock such as a change of chief executive. Project 1's three cases differ only in growth,
  margin, operating expenses and cost of equity; none models a leadership event, and no DCF input says how
  one would play out. The system can only notice one (trigger below) and send it to the committee.

## 5. Triggers that would change it

The action is deferred, so these triggers now say when to revisit, not when to reverse.

| Trigger | Now | Reverses to |
|---|---|---|
| Verified NVDA weight in VTI below about 1% (NVDA hand-off alone) | 6.36% (VTI N-PORT, period 30 Jun 2026, filed 28 Aug 2026); the 30 Sep report shows 7.15% but was filed 27 Nov 2026, after the as-of date (cross-check only) | Project 2's original 65 / 0 / 0 / 20 / 15 |
| Admitted AI drivers lift the desk's look-through VTI estimate to 10.5% or more (VTI re-enters at 10 points; at 12.5% the original weights return) | 18 of 22 admitted; −2.03% (base) | the VTI cut is reduced; rerun the search |
| NVDA price falls below the base value ($111 at the DGS10 rate, desk terminal rule) with P1's checks passing | $225.51 | P1 re-opens initiation; the VTI cut is unwound |
| Data Center revenue falls quarter on quarter (AI component, guarded) | not yet read | P1 rebuilds as the low case; the VTI cut stands |
| Gross-margin guidance below 72% and falling (AI component, guarded) | not yet read | P1 margin path −3 pp |
| Trailing 12-month portfolio return below −10% (P2 STOP-2) | +8.30% | stop, move to bills |
| NVIDIA files an 8-K Item 5.02 naming its CEO or CFO (Morning Book: code reads the item code, AI reads the text, guarded) | Clear at 2026-09-30 (the July 5.02 is an EVP, not CEO/CFO). **Fired after the as-of date:** 2026-11-12 Huang resigned, Kress interim CEO; 2026-11-23 Huang reinstated (guarded AI readings, 2026-12-06) | committee review: rerun Project 1's low case before the next decision; no automatic change |
| Risk-free rate the system uses for NVDA differs from DGS10 by more than 25 bp | 0 bp (fixed; P1 as submitted: 26 bp) | re-align before any decision use |

### Track record of the investment component (`python src/track_record.py`)

Scope: Project 2's search and mandate check only, replayed at every month-end from 2023-11 to 2026-09 using
prices to that month, then holding the chosen weights for the next 12 months. Project 1 and the desk cannot
be replayed point-in-time without each month's filings, so this does not test them.

| Measure | Result |
|---|---|
| Month-ends replayed | 35 |
| A mix passing every rule existed | 24 of 35 (69%); none in 2023-11 to 2024-07 or 2025-03 to 2025-04 |
| Holds with a full 12 months to score | 12 |
| Of those, 12-month loss beyond the 10% limit | 0; worst 12-month result +7.80% |
| Mean one-way turnover between consecutive passing months | 7.0% (largest 20.0%) |
| Last month (2026-09) | 65 / 0 / 0 / 20 / 15, Project 2's answer as submitted |

## 6. Locked Changed-Input Record

Two Locked runs, each predicted with AI off and committed before the run, got the direction of NVIDIA's value and the decision right. Cutting RONIC from 0.20 to 0.10 lowered the desk's NVIDIA value 10.9% and VTI's estimate 0.71 points, as predicted, but for a different reason: the look-through used Project 1's NVIDIA value, so the move came from the other 20 stocks. Giving Project 1 the desk's terminal rule (R1) lowered NVIDIA's value 8% ($120.43 to $110.85), but VTI moved only 0.09 points, not drastically as predicted, because NVIDIA is 6.36% of VTI. The portfolio stayed 60 / 0 / 0 / 0 / 40, PASS, both times. Details: [`validation-and-ai-use.md`](validation-and-ai-use.md) §4.

## 7. Committee ask

1. Defer the action: hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15, and answer whether the
   6.5% objective is still achievable: lower the objective, widen the menu, or accept a target the forward
   estimates say is unlikely to be met.
2. Rule on the system: defer, with re-review once the objective is answered, the bond funds are valued forward
   and the VXUS growth assumption is sourced.
3. Answer Project 2's open question on the loss limit.

Evidence, tests and the AI-use record: [validation-and-ai-use.md](validation-and-ai-use.md).
