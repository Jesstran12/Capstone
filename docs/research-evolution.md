# Research evolution: Capstone

> **AI announcement.** I used Claude Code (Anthropic, model Claude Opus 5.5) to build this system and to draft
> this record from the repository's dated history; inside the system, Purdue GenAI Studio reads filings and
> proposes valuation drivers, and code checks every output. The analysis and the decision are mine.
>
> **Education, not investment advice.** A FIN 43900 capstone on a hypothetical client.

> **Not submitted.** The capstone assignment says Editions A and B are mine to keep and compare; this is that record.

## Edition A

No capstone Edition A was submitted to the Brightspace checkpoint (window 2026-11-19 18:00 to 2026-11-24
13:30 ET). As the Week 15 handout requires, it is not recreated or backdated here.

### The starting point used instead: Projects 1 and 2 as finished

The capstone began from two finished projects, so their final positions, dated and in my own words, are its
starting point. They are not a capstone Edition A: neither was written for the capstone or filed at its
checkpoint.

- **Project 1, Edition B (19 Oct 2026),** in
  [`archive/project1-nvda/docs/research-evolution.md`](../archive/project1-nvda/docs/research-evolution.md):
  "Do not initiate NVIDIA at $225.51 (23 Sep 2026); keep on watch." Value $124 base, $80 to $187 across the low
  and high cases, on an FCFF DCF at a 5.00% risk-free convention. It in turn moved from my Project 1 Edition A
  (3 Sep 2026, filed before Project 1's AI work): "Watch-defer… defer initiation until the valuation bridge is
  completed."
- **Project 2, as submitted (23 Nov 2026),** in [`investment/docs/decision-memo.md`](../investment/docs/decision-memo.md).
  Project 2 had no Edition A or B (course ruling, 2026-10-14); its submitted decision is its final position:
  pilot BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15, with a range rather than a point, and reject the DGS10 signal.
  Every fund's expected return was its 58-month average, so VTI's 12.51% carried NVIDIA's 52.26% a year.

## Edition B

### Current decision and intended user

The intended user is the Riverbend Scholarship Reserve's investment committee (hypothetical $5m reserve, 4%
payout, 6.5% return objective). As of 2026-09-30:

- **Action: defer.** Hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15, and ask the committee
  whether the 6.5% objective is still achievable. No direct NVIDIA position.
- **System: defer.** It moves back to revise once the committee answers the objective question, the bond funds
  are valued forward like the equity funds, and the VXUS growth assumption is sourced.

### How the position moved

| Date | Position | Source |
|---|---|---|
| 2026-09-03 | Project 1 Edition A (before AI): NVIDIA watch-defer, pending a verified price and a completed valuation bridge | Project 1 Edition A, my words |
| Project 1 (October) | NVIDIA: do not initiate at $225.51; value $124 (range $80 to $187) | Project 1 as submitted |
| Project 2 (2026-11-23) | Riverbend: pilot BIL 65 / VTI 20 / VXUS 15; reject the DGS10 signal | Project 2 as submitted |
| 2026-12-03 | First integrated draft: keep the pilot, move VTI toward 0 and into VXUS (BIL 60 to 65 / VTI 0 to 20 / VXUS 15 to 40); system "revise, then approve" | `63a2f7e`, AI-drafted proposal |
| 2026-12-06, 19:08 | My call: pilot BIL 60 / VXUS 40, system "revise". Condition set before the test: "defer if, after VXUS is valued, no mix passes M5" | `c05b0b7` |
| 2026-12-06, 20:12 | VXUS valued forward like VTI: 5.59%, not 10.75%. No mix passes M5 | `c797173` |
| 2026-12-06, 20:29 | My call: defer the action and the system | `6c1ad56` |

### Starting point to Edition B

| Item | Starting point: Projects 1 and 2 as finished | Edition B (now) | Primary driver of change | Evidence or test that justified the change |
|---|---|---|---|---|
| Thesis / recommendation | NVIDIA: do not initiate at $225.51, keep on watch, $124 ($80 to $187) (Project 1 Edition B). Riverbend: pilot 65 / 0 / 0 / 20 / 15, signal rejected (Project 2). Neither project asked whether the reserve already owns NVIDIA | Defer: hold 65 / 0 / 0 / 20 / 15 and ask whether 6.5% is achievable; system defer | **Mixed:** my own analysis set the test (condition 2 of my 12-06 pilot: re-run once VXUS is valued like VTI); AI built the forward valuation in the analyst review (§5b, fix 1) | Valued forward, VXUS returns 2.59% yield + 3% growth = 5.59%, and no mix of the five funds passes M5; the best under the 70% equity cap reaches 5.03%. The 60 / 40 mix passes M5 in only 51% of 300 resampled histories. `output/integration-run.txt`; `tests/test_fixes.py` |
| Data / source choice | Project 1: NVIDIA's filings and XBRL, a 5.00% risk-free convention. Project 2: hand-copied Yahoo prices, DGS10 5.26%. Two risk-free rates; nothing linked NVIDIA to VTI (the first integrated draft used a 6.5% weight, an AI-proposed judgment) | NVIDIA 6.36% from VTI's N-PORT filed by the as-of date; one rate (DGS10 5.26%) for both components; 22 of VTI's largest US companies valued from SEC filings made by 2026-09-30; hand-copied prices checked against a second source | **Mixed:** course instruction (point-in-time data); my decision to use only the holdings report filed by the as-of date, not the later September report; AI wrote the fetchers | Repair R2 run (6.36%; decision unchanged); `shared_rate_test` (26 bp gap found, then fixed); `tests/test_data_checks.py` |
| Assumption / model design | Project 1: terminal value FCFF × (1 + g) / (WACC − g), which implied a 118% return on new capital. Project 2: every expected return a trailing average, so VTI's estimate rested on NVIDIA's past 52% a year | NVIDIA's terminal reinvestment g / RONIC at 0.20, as on the desk (base value $120.43 → $110.85); the whole covered top of VTI valued (VTI 12.51% → −2.03%, base) | **Own analysis:** my result on Locked record 1 named the inconsistency ("Project 1 and the desk value NVDA with different terminal assumptions"), which became repair R1 | Locked records 1 and 2 (`validation-and-ai-use.md` §4), each predicted with AI off and committed before its run |
| Risk / limitation / uncertainty | Project 1: the growth path after FY2027 is the valuation (67.6% of value terminal). Project 2: the target clears 6.5% by 0.04 points on past averages; weights unstable, so a pilot, not adoption | The 6.5% objective looks out of reach on forward estimates; the VXUS growth rate is a judgment; the AI guards check facts, not judgment; a CEO trigger fired after the as-of date | **Mixed:** my own check of an AI output; AI-assisted live runs | The 2026-12-05 morning note passed the guard but misread the page; I rejected it and a code check now refuses such notes (§5). 12 of 18 admitted AI driver proposals cite quotes that never discuss the margin (§5b, fix 6) |

### One consequential check that supports the position

Before valuing VXUS forward, I wrote down what result would move the recommendation to defer: "no mix passes
M5" (commit `c05b0b7`, 19:08). The forward valuation came an hour later (`c797173`, 20:12) and met that
condition, so the defer follows from a test set in advance, not from a result chosen afterwards. The visible
output shows it: with both equity funds valued forward, the mandate search returns no passing mix.

### One AI output I tested

The 2026-12-05 morning note from GenAI Studio (llama3.3:70b) passed the guard, because every number in it was on
the page. Reading it line by line against the page, I found it called M3 "close to wrong" when M3 had 56 points
of room, missed M5 (0.04 points of room), and left out the fired NVIDIA CEO trigger. I **rejected** it; the code
now refuses any note that omits a fired trigger or the rule with the least room (`validation-and-ai-use.md` §5).

### What changed from Projects 1 and 2 to Edition B, and why?

The NVIDIA call held: Project 1 ended at do not initiate, and the capstone keeps it, with a lower value ($111 base) once Project 1 and the desk use one terminal rule and one risk-free rate. The
portfolio call changed twice. Joining the projects first pointed to moving US equity into VXUS, because
NVIDIA's past returns no longer stood in for its expected return. That answer rested on treating the two equity
funds differently: VTI valued forward, VXUS on its past. When I required equal treatment, the move to VXUS
disappeared and so did every passing mix. The driver was mixed. Course instruction set the point-in-time rules;
my own analysis set the equal-treatment test and the condition for deferring before the run; AI built the
forward valuation and found the asymmetry in its review. The evidence that justified the change is the forward
search with no passing mix, the 51% resampled pass rate of the earlier answer, and the condition fixed in
advance. What would change it again: a committee answer on the objective, bond funds valued at today's yields,
and a sourced VXUS growth rate.
