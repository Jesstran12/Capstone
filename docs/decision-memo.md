# Decision memo: NVDA valuation × Riverbend Reserve

**To:** the Riverbend Scholarship Reserve investment committee · **From:** Jess Tran, lead analyst ·
**Date:** _(submission date)_ · **Data as of:** 2026-09-30 (portfolio), 2026-09-23 (NVDA)

> **AI announcement.** I used Claude Code (Anthropic) to write most of the code and to draft this
> memo. Inside the system, Purdue GenAI Studio reads each company's 10-K MD&A and proposes valuation
> drivers, writes investor-panel memos and briefs, and extracts earnings-release triggers; code checks
> every output and makes every decision. The analysis and the decision are mine.
>
> **Education, not investment advice.** A FIN 43900 capstone on a hypothetical client.

## 1. Recommendation

**Part 1, the action: adopt the system's answer as a pilot, BIL 60 / IEF 0 / LQD 0 / VTI 0 / VXUS 40.**
From Project 2's 65 / 0 / 0 / 20 / 15: sell all VTI (−20), add VXUS (+25), trim BIL (−5); total equity
rises from 35% to 40%. No direct NVIDIA position.

- **Why this mix.** It is the lowest-risk mix that passes all seven rules under every estimate the
  system makes: VTI on its past return, the NVDA hand-off (low, base, high) and the desk look-through (low, base, high).
  Once VTI is valued forward, adding VTI while BIL stays at 60% fails M5: 60 / 0 / 0 / 5 / 35 returns 6.43% to 6.48% on the hand-off
  and 5.76% to 6.02% on the desk; Project 2's 65 / 0 / 0 / 20 / 15 returns 5.78% to 5.94% and 3.08% to 4.11%,
  against the 6.5% objective. A partial move is therefore not a cautious middle: keeping VTI at 5% passes only with less BIL and more VXUS
  (for example 40 / 0 / 0 / 5 / 55), which carries more risk. Losses
  stay well inside the limits: one-year 95% loss estimate 3.59%, worst 12 months −5.49%, both against 10%.
- **Biggest risk.** It passes M5 by 0.04 points (6.54% against 6.5%), and partly because VXUS is still valued on its
  own past returns while VTI's largest holdings are valued forward.
- **Conditions.**
  1. M5 is watched daily on the Morning Book: if BIL's return estimate falls below 3.66%, M5 fails; re-run the search.
  2. Re-run when VXUS's holdings are valued forward, as VTI's are; until then the VTI-to-VXUS move is partly a
     product of that asymmetry.
  3. The reversal triggers in §5 apply. One has already fired after the as-of date (NVIDIA's Item 5.02 filings
     naming a top officer): the committee reviews Project 1's low case before the next decision.
  4. The reserve would hold no US equity. That adds currency and concentration risk the mandate does not
     measure; the committee should accept it knowingly or set a US-equity floor, which the rules can meet only at 5% and only with less BIL and more VXUS.

**Part 2, the system: revise.** The system works: it runs from a fresh clone, reproduces both projects' known answers, and its checks and Locked runs caught three real problems. Those were Project 1's 26 bp risk-free gap, a VTI holdings file filed after the as-of date, and a Project 1 terminal value that implied a 118% return on new capital. It is not yet ready to approve, for three reasons. First, the guards check facts, not judgment. The 5 December morning note passed with only printed numbers while missing the fired CEO trigger and M5. A code check added on 6 December now refuses it, but other judgment gaps may remain. Second, the earnings-release triggers are still "not known," although NVIDIA's Q3 earnings 8-K is on file. Third, the recommended mix passes M5 by 0.04 points, partly because VXUS is valued on its own past returns while VTI's largest holdings are valued forward.

What would change the rating. It moves to approve once NVIDIA's earnings release has been read through the guarded AI component, VXUS is valued forward and the search re-run, and the corporate side has a track record as the investment side does. It moves to defer if, after VXUS is valued, no mix passes M5, or if a guarded release reading reverses a trigger.

## 2. Why: what joining the two projects changed

| Question | Each project alone | Integrated |
|---|---|---|
| Should the fund buy NVDA at $225.51? | P1: no; value $124 (range $80 to $187) at its 5.00% convention | Unchanged at the DGS10 rate and the desk's terminal rule (repair R1): $111 (range $71 to $168) |
| What should Riverbend hold? | P2: BIL 65 / VTI 20 / VXUS 15, PASS | 60 / 0 / 0 / 0 / 40 under every P1 case, PASS |
| Does the reserve already own what the analyst says not to buy? | Not asked | Yes: 1.27% of the reserve sits in NVDA through VTI |
| Is NVIDIA a special case? | Not asked | No. All 22 stocks the desk can value (39.6% of VTI) are worth less than their prices on their own filed history; VTI's estimate falls from 12.51% to between −3.94% and +0.11%, and the answer is again 60 / 0 / 0 / 0 / 40, PASS |

**The mechanism.** NVDA returned 52.26% a year over Project 2's 58-month window. At its 6.36% weight it
supplied about 3.3 of VTI's 12.51-point return estimate. Project 2 treated that history as an expected
return; Project 1 says the price already exceeds the high case. Replacing NVDA's history with Project 1's
view (−7.29%, −0.98% or +5.54% a year) cuts VTI's estimate to 8.72% to 9.54%, and the lowest-risk
passing mix drops VTI entirely. The portfolio still passes all seven mandate rules; volatility rises
from 5.29% to 6.15%.

**The desk confirms it is not one stock.** The same method, run on the 24 largest US companies with SEC
facts filed by 2026-09-30, finds no covered stock priced below its base value; only JNJ, UNH, PG and HD
offer a positive implied return. The finding is robust to NVIDIA, but it rests on history-only drivers
until the AI driver proposals have run and passed the guard (§4).

## 3. Cross-component tests

| Test | Result | What it means |
|---|---|---|
| Contradiction: P1 "do not initiate" vs P2 holding NVDA through VTI | **Found.** 1.27% look-through. A fall to the $71 low case costs the reserve 0.87%, inside the 10% loss limit; the verdict under the low case is PASS | The contradiction is real but small in loss terms; it matters through the return estimate, not the shock |
| Shared input: the risk-free rate | **Failed, then fixed.** P1 as submitted uses 5.00%; the DGS10 value P2 holds for the September close is 5.26%, 26 bp apart (tolerance 25 bp). The capstone now reruns every P1 case at 5.26%: NVDA's base value moves from $123.93 to $120.43, the range to $78–$180 | The NVDA call does not change; the integrated system now uses one rate. P1's own engine and record are unchanged |

## 4. What the system cannot establish

- That VXUS will out-earn VTI. The move comes from valuing VTI's largest holdings while VXUS's history
  is still taken as its estimate; the desk does not value VXUS's holdings.
- A forward view of each company beyond its filed history, until the AI driver proposals are admitted.
  Banks and Visa are not valued at all (method or data).
- The NVDA weight inside VTI over time; a constant weight overstates the effect.
- That NVIDIA's price will converge to any case value in five years; the conversion is a convention.
- Whether the 10% loss limit is "never" or "one year in twenty" (Project 2's open committee question).
- Anything after 2026-09-30, until the AI component has read the Q3 FY2027 release and its output has
  passed the guard.
- A sudden shock such as a change of chief executive. Project 1's three cases differ only in growth,
  margin, operating expenses and cost of equity; none models a leadership event, and no DCF input says how
  one would play out. The system can only notice one (trigger below) and send it to the committee.

## 5. Triggers that would reverse it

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

### Track record of the investment component (`python track_record.py`)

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

1. Approve the action in Part 1 as a pilot: move the reserve from 65 / 0 / 0 / 20 / 15 to BIL 60 / VXUS 40, with its four conditions, and accept knowingly that the reserve would hold no US equity, or set a US-equity floor (possible only at 5%, with less BIL and more VXUS).
2. Rule on the system: revise, with re-review after the Q3 FY2027 release has been run through the AI component.
3. Answer Project 2's open question on the loss limit.

Evidence, tests and the AI-use record: [validation-and-ai-use.md](validation-and-ai-use.md).
