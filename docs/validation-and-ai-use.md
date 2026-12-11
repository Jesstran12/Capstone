# Validation and AI use: Capstone

> **AI announcement.** I used Claude Code (Anthropic) to help me build this system: model Claude Fable 5.1 and 5.2 for Projects 1 and 2, and Claude Opus 5.5 for the capstone. Claude wrote most of the code and the tests. Inside the running system, Purdue GenAI Studio (llama3.3:70b) reads each company's 10-K and proposes valuation drivers (`ai_desk.propose_drivers`, the load-bearing call), writes investor memos and committee briefs, reads NVIDIA's 8-K filings (`ai_filings.read_8k`) and writes the Morning Book note. Code checks every output before it is used and makes every decision. I wrote all three Locked predictions before each run, chose to use only data filed by the as-of date, checked the AI's output against the filings and the page it came from, and made the decision. Google Gemini reviewed the AI-written tests as a second, independent check (validation record §6c). The analysis and the decision are mine. The full record is in `docs/validation-and-ai-use.md`.
>
> **Education, not investment advice.** This is a FIN 43900 course project on a hypothetical client, and nothing in it is a recommendation to buy or sell.

Written for a reader who wants to challenge the system. Reproduce with `python src/integration.py` and
`python -m pytest -q tests` from the repository root.

## 1. Claims most likely to reverse the decision

| # | Claim | Test | Result | Action |
|---|---|---|---|---|
| 1 | The hand-off is material | `test_handoff_is_material_it_changes_the_portfolio` | Passes: VTI 20 → 0 under every P1 case | The action changes |
| 2 | The move depends on the NVDA weight in VTI | Weight sensitivity: 0%, 3%, 6.5%, 10% | 0% no change; 3% → 60/0/0/15/25; 6.36% (verified, June N-PORT), 6.5% and 10% → 60/0/0/0/40 | Condition on the action: the weight, now verified |
| 3 | The integrated base reproduces Project 2 | `test_history_run_reproduces_project2_as_submitted` | 65/0/0/20/15, PASS | The hand-off adds, it does not alter P2 |
| 4 | Project 1's numbers cross correctly | `test_handoff_as_submitted_reproduces_project1`; `test_handoff_is_aligned_to_the_dgs10_rate_with_checks_passing` | As submitted $80.31 / $123.93 / $186.63; at the DGS10 rate (each ke +26 bp, full reruns, checks pass) $78.39 / $120.43 / $180.47; price $225.51 | The capstone uses the aligned values |
| 5 | No data after the as-of date | `test_nvda_history_uses_project2_months_and_no_later_data`; `test_shared_rate_is_point_in_time_and_flags_the_gap` | Last NVDA close 2026-09-23; DGS10 value 2026-09-29 | |
| 6 | The AI's numbers are in the source | Guard tests (5 trigger, 5 desk) | Rejects invented numbers, invented quotes, unit conversions, out-of-bound drivers, a changed persona decision, unparseable output | AI output used only when admitted |
| 7 | The desk's finding is not NVIDIA alone | `test_look_through_moves_vti_and_keeps_a_passing_portfolio` | 22 stocks, 39.6% of VTI: VTI 12.51% → −2.03% (base, 18 admitted AI drivers); 60/0/0/0/40 PASS | The action rests on the whole top of VTI |
| 8 | The generic engine is right | Known answer by hand (`test_engine_known_answer_by_hand`); P1 cross-check | Exact to 1e-9; NVDA $110.88 (history-only drivers) vs P1 $120.43 at the same DGS10 rate (−7.9%, inside the 15% tolerance); with R1's terminal rule P1 gives $110.85 (gap 0.03%) | P1's full model stays authoritative for NVDA |
| 9 | The desk uses nothing after the as-of date | `test_no_price_or_share_count_after_the_as_of_date`; fetcher keeps only facts filed by 2026-09-30 | Passes | |
| 10 | The desk's values reflect each company's future | Live AI batch, 2026-12-04: 17 of 21 driver proposals admitted | **Qualified.** The admitted proposals are generic: nine companies share one of three identical growth paths, and UNH's path accelerates from 5% to 9% (value $305 → $659) with nothing in its quotes supporting acceleration. The guard checks sourcing and bounds, not judgment | The portfolio answer is unchanged with or without AI drivers (base case VTI −2.03% with them vs −2.24% on history only), so the action does not rest on them; this gap is one reason the system is not rated "approve" (memo Part 2: defer) |

## 2. Known answers and reused suites

| Check | Expected | Got |
|---|---|---|
| Project 1 suite (`corporate/tests`) | 17 pass | 17 pass |
| Project 2 suite (`investment/tests`) | 37 tests | 35 pass without Streamlit (2026-12-10, after the placebo repair); the 2 app tests need Streamlit |
| Capstone suite (`tests/`) | 89 tests | 88 pass in a clean environment without Streamlit (2026-12-10); the one app test needs Streamlit installed |
| Persona decisions on NVDA vs the Lab 18–19 memos | Own the business / Pass / Own it; owner earnings 8,132 → 96,676; growth 68.30% | match |
| Implied return at value = price | ke exactly | ke |
| Implied return at value = half the price, 5 years | ke + 0.5^(1/5) − 1 | match |
| VTI swap, w = 10%, view 0%, history 50% | VTI − 5.00 points, other funds unchanged | match |
| VTI′ at the low case, by hand from unrounded inputs: 12.5057 + 0.06355 × (−7.2888 − 52.2573) | 8.72% | 8.72% |

## 3. Cross-component tests

**Test A, contradiction.** Project 1: "Do not initiate at this price; keep on watch." Project 2's
portfolio holds VTI 20% × 6.36% = 1.27% of the reserve in NVDA. If NVDA fell to the low-case value
($71.39 at the DGS10 rate with the desk's terminal rule, −68.3%), the reserve would lose 0.87%. With the low case as VTI's NVDA view, the mandate
verdict is PASS at 60/0/0/0/40. Result: contradiction found; it moves the allocation, not the
mandate verdict.

**Test B, failure of a shared input.** Project 1 discounts at a 5.00% risk-free rate (course
convention). Project 2 holds DGS10; the value known at the September close is 5.26% (2026-09-29, the
one-day-lag rule from Project 2's signal). Gap 26 bp against a 25 bp tolerance: **failed**. Moving P1's
cost of equity by the gap lowers NVDA's base value from $123.93 to $120.43; the NVDA action does not
change. **Fixed (2026-12-05):** `integration.nvda_handoff` now reruns every P1 case with its cost of equity
+26 bp (CAPM at a fixed ERP), so the integrated system, the desk and the portfolio use one rate. P1's engine
and its own record are unchanged. `shared_rate_test` now tests the rate the system uses (gap 0 bp, pass) and
still reports the as-submitted gap (26 bp, fail); `test_shared_rate_is_point_in_time_and_the_system_uses_one_rate`.

## 4. Locked Changed-Input Record

> **Record note.** I wrote the prediction below with AI off and pasted it into this file word for word. No AI
> session ran `RONIC = 0.10`; the committed code and output are at `RONIC = 0.20`.

### My prediction (AI off, committed before the run)

Prediction (written before the run): Lowering RONIC from 0.20 to 0.10 will lower both NVDA's estimated value and VTI's return estimate. NVDA's value will fall by roughly 10–15%. VTI's estimate will fall by only a fraction of a point, because NVDA is about 6.5% of VTI and the other valued stocks each move a little.

Reasoning: The model's terminal cash flow is NOPAT × (1 − g / RONIC), with g = 3%. At RONIC = 0.20, NVDA reinvests 15% of its NOPAT to grow at 3% and keeps 85% as cash flow. At 0.10, it has to reinvest 30% and keeps only 70%. That is about 18% less terminal cash flow. Most of NVDA's value sits in the terminal value, so the per-share value falls by a bit less than 18%.

RONIC is a judgment about NVDA's moat after year 5: how much it earns on each new dollar it invests. NVDA's data center business and strong position in the industry are what justify 0.20. The stock's fall from about $251 to roughly $150 after Jensen Huang's resignation, his return and the ongoing investigation are a reason to test the weaker case. If leadership turmoil wears down that advantage, new investment earns less, growth costs more capital, and the business is worth less. This run puts a number on that risk.

Decision effect: 60/0/0/0/40 (BIL 60 / VXUS 40) holds no VTI, so it holds no NVDA. A lower VTI estimate makes VTI even less attractive, so the weights should not change and PASS stays PASS. The volatility you'd expect from the leadership news doesn't enter this run, because the mandate measures risk from historical prices, not from the DCF.

| Field | Entry |
|---|---|
| Input changed | `RONIC` in `stock_valuation.py`: return on new invested capital after year 5; sets terminal reinvestment g / RONIC |
| Old value (units) | 0.20 (20% a year) |
| New value (units) | 0.10 (10% a year) |
| Expected direction of the output (AI off) | NVDA's value falls roughly 10–15%; VTI's estimate falls by a fraction of a point (prediction above) |
| Expected decision effect (AI off) | Weights stay 60 / 0 / 0 / 0 / 40; PASS stays PASS (prediction above) |
| Prediction commit (link and time) | <https://github.com/Jesstran12/Capstone/commit/a992cd187abf3b94d6b0fc7d7e9da5a278878cf0>, 2026-12-05 21:51:37 −0500, pushed before the run |
| Actual output, before → after | **RONIC = 0.20 (before):**<br>`NVDA       5546   6.50   228.38    53.53   38.48   73.27  1.78  13.1    52.5   -12.1  +44.0`<br>`Look-through Low : 38.8% of VTI valued; VTI 12.51% -> -4.39%; 60 / 0 / 0 / 0 / 40 PASS`<br>`Look-through Base: 38.8% of VTI valued; VTI 12.51% -> -1.74%; 60 / 0 / 0 / 0 / 40 PASS`<br>`Look-through High: 38.8% of VTI valued; VTI 12.51% -> 0.58%; 60 / 0 / 0 / 0 / 40 PASS`<br>**RONIC = 0.10 (after):**<br>`NVDA       5546   6.50   228.38    47.68   34.65   64.59  1.78  13.1    52.5   -13.8  +49.1`<br>`Look-through Low : 38.8% of VTI valued; VTI 12.51% -> -4.97%; 60 / 0 / 0 / 0 / 40 PASS`<br>`Look-through Base: 38.8% of VTI valued; VTI 12.51% -> -2.45%; 60 / 0 / 0 / 0 / 40 PASS`<br>`Look-through High: 38.8% of VTI valued; VTI 12.51% -> -0.28%; 60 / 0 / 0 / 0 / 40 PASS`<br>Unchanged in both runs: Project 1's NVDA value $123.93 ($120.43 at DGS10); NVDA-only hand-off, P1 base case, VTI 9.16%, 60 / 0 / 0 / 0 / 40 PASS. Full per-stock comparison below. |
| Decision changes? | No. The weights stayed 60/0/0/0/40 (BIL 60 / VXUS 40) and the verdict stayed PASS in all three cases (see the result below) |
| Why it matched, or not | See my result below |


> **Record note (2026-12-05).** This run was made before the
> risk-free fix in Test B (§3), with Project 1's NVDA cases at 5.00%. After the fix the base-case look-through
> at RONIC 0.20 is −1.75% instead of −1.74% (low −4.40%, high +0.55%); every other number in the record is
> unaffected, and the decision effect is the same.

### My result (written after the run)

Result: NVDA's desk value fell 10.9%, from $53.53 to $47.68. VTI's estimate fell 0.71 pp in the base case (0.58 low, 0.86 high). The weights stayed 60/0/0/0/40 (BIL 60 / VXUS 40) and the verdict stayed PASS in all three cases. The direction, the size and the decision matched my prediction. The reason I gave for VTI's move did not.

Why NVDA fell about 11%: The terminal cash flow is NOPAT × (1 − g / RONIC), with g = 3%. Cutting RONIC from 0.20 to 0.10 drops the share of NOPAT NVDA keeps from 85% to 70%, a 17.6% cut to terminal cash flow. The year 1–5 cash flows don't change. About two thirds of NVDA's value is terminal, so the value falls by about 62% of 17.6%, which is 10.9%. Stocks with more than 80% of value in the terminal, like WMT, UNH and ABBV, fell 16–18%.

Why VTI fell: Not because of NVDA. The look-through uses Project 1's NVDA value ($123.93, use_p1_for_nvda=True), and Project 1's terminal value has no RONIC term, so NVDA's slice of VTI didn't change. The 0.71 pp came from the other 20 valued stocks, each adding its VTI weight times its change in implied return. AAPL, MSFT and GOOGL contributed about 0.11–0.12 pp each.

Decision effect: The portfolio holds no VTI, so a lower VTI estimate only makes VTI less attractive. The weights and PASS didn't change.

What I'd change: Project 1 and the desk value NVDA with different terminal assumptions. Before using RONIC as a lever on NVDA, the hand-off should add RONIC to Project 1's terminal value or run the look-through with use_p1_for_nvda=False.

Per-stock comparison (base case, from the two runs):

| Stock | Value at 0.20 | Value at 0.10 | Change | Implied return, 0.20 → 0.10 |
|---|---:|---:|---:|---|
| NVDA | $53.53 | $47.68 | -10.9% | -12.1% → -13.8% |
| AAPL | $93.55 | $81.66 | -12.7% | -12.6% → -14.7% |
| GOOGL | $99.72 | $86.61 | -13.1% | -11.8% → -14.0% |
| MSFT | $270.07 | $232.76 | -13.8% | -2.4% → -5.0% |
| AMZN | $53.98 | $46.29 | -14.2% | -15.3% → -17.5% |
| META | $243.14 | $209.07 | -14.0% | -9.4% → -11.8% |
| AVGO | $48.99 | $43.46 | -11.3% | -21.7% → -23.3% |
| TSLA | $22.88 | $20.50 | -10.4% | -30.1% → -31.3% |
| LLY | $491.02 | $415.40 | -15.4% | -8.0% → -10.7% |
| AMD | $15.45 | $14.11 | -8.7% | -38.1% → -39.0% |
| WMT | $37.33 | $31.11 | -16.7% | -10.2% → -13.1% |
| JNJ | $158.04 | $134.46 | -14.9% | -2.5% → -5.4% |
| MA | $322.95 | $279.02 | -13.6% | -1.2% → -3.8% |
| PLTR | $6.61 | $6.10 | -7.7% | -37.2% → -38.0% |
| ABBV | $144.56 | $118.54 | -18.0% | -3.9% → -7.3% |
| ORCL | $45.20 | $39.12 | -13.5% | -8.2% → -10.5% |
| COST | $245.70 | $213.53 | -13.1% | -13.8% → -15.9% |
| PG | $116.54 | $99.14 | -14.9% | 3.4% → 0.4% |
| UNH | $659.07 | $555.64 | -15.7% | 20.7% → 17.0% |
| NFLX | $38.69 | $33.88 | -12.4% | 0.3% → -2.0% |
| HD | $162.63 | $135.69 | -16.6% | -0.9% → -4.1% |

### Second Locked Changed-Input Record: repair R1, one terminal assumption for NVDA

> **Record note.** The change below was defined and fixed before the prediction. I committed the prediction
> (9fe6251) before any R1 code existed; the code (`integration.terminal_value_per_share`,
> `nvda_handoff(terminal=...)`, flag `ALIGN_TERMINAL`) and both runs came after. The output rows below are the
> run's printed lines; I wrote "Why it matched" and the result.

**What changes, exactly.** Project 1's terminal value is `FCFF_FY2031 × (1 + g) / (WACC − g)`, so its
terminal reinvestment is whatever FY2031 happens to reinvest. Project 1's own assumption card says this is
2.5% of net income for 3% growth forever, a 118% return on retained cash. The desk values every other stock
with reinvestment = g / RONIC at RONIC = 0.20. R1 gives NVDA's hand-off the desk's rule and changes nothing
else:

`terminal cash flow = NOPAT_FY2031 × (1 + g) × (1 − g / RONIC) + SBC add-back_FY2031 × (1 + g)`

Same g (3%), WACC, NOPAT, SBC treatment, bridge and cases as Project 1 at the DGS10 rate. Done in
`integration.nvda_handoff` behind a flag, like the risk-free alignment; Project 1's `engine.py` is not edited.

### My prediction (AI off, committed before the code was written or run)

The cot of equity move the terminal multiple by about 11% which I think the price of NVDIA would go down in near future while VTI would drastically drop to as AI contributes big impact onto overall market and this friday, market did not do well. What project 1 misses is it did not anticipate the real life event (Jensen Huan affair, nvidia stock drastically jumped, market crashed). NVDIA would still pass the 60/0/0/0/40

_Facts used: the case inputs and the ~11% terminal-multiple step were explained to me before I wrote this; the prediction and reasoning are mine._

| Field | Entry |
|---|---|
| Input changed | NVDA's terminal reinvestment in the hand-off: P1's FY2031 reinvestment (implied 118% return on retained cash) → g / RONIC with RONIC = 0.20, as on the desk |
| Old value (units) | implied return on new capital ≈ 118% a year (P1 assumption card) |
| New value (units) | 20% a year (`stock_valuation.RONIC`) |
| Expected direction of the output (AI off) | See the prediction above |
| Expected decision effect (AI off) | See the prediction above |
| Prediction commit (link and time) | <https://github.com/Jesstran12/Capstone/commit/9fe62513515abe45ba40bd687812669daf82f82a>, 2026-12-05 23:25:53 −0500, pushed before any R1 code was written |
| Actual output, before → after | **R1 off (before, P1's own terminal):**<br>`Low   value $  78.39  ke 13.3%  implied return -5.79% a year`<br>`Base  value $ 120.43  ke 12.3%  implied return +0.47% a year`<br>`High  value $ 180.47  ke 11.3%  implied return +6.90% a year`<br>`P1 Low / Base / High case: VTI 8.82% / 9.21% / 9.62%; 60 / 0 / 0 / 0 / 40 PASS in each`<br>`Look-through Low / Base / High: VTI 12.51% -> -4.68% / -1.96% / 0.44%; 60 / 0 / 0 / 0 / 40 PASS in each`<br>**R1 on (after, g / RONIC at 0.20):**<br>`Low   value $  71.39  ke 13.3%  implied return -7.29% a year`<br>`Base  value $ 110.85  ke 12.3%  implied return -0.98% a year`<br>`High  value $ 167.96  ke 11.3%  implied return +5.54% a year`<br>`P1 Low / Base / High case: VTI 8.72% / 9.12% / 9.54%; 60 / 0 / 0 / 0 / 40 PASS in each`<br>`Look-through Low / Base / High: VTI 12.51% -> -4.77% / -2.05% / 0.36%; 60 / 0 / 0 / 0 / 40 PASS in each`<br>Terminal cash flow (FY2032, $bn), P1 → R1: low 210 → 178 (−15.4%), base 315 → 277 (−12.1%), high 443 → 400 (−9.6%). P1's FY2031 reinvestment as a share of NOPAT: low −1.5%, base 2.6%, high 5.4%; R1: 15% in every case. Terminal share of EV: low 59.7% → 55.7%, base 66.9% → 64.0%, high 73.1% → 71.0%. Unchanged: NVDA price $225.51, P1's action (do not initiate), NVDA look-through 1.27%, every weight and verdict. Low-case shock −65.2% → −68.3%, costing the reserve −0.83% → −0.87%. Tests: capstone 55, P1 17, P2 35 pass (app tests need Streamlit, run locally). |
| Decision changes? | No. 60 / 0 / 0 / 0 / 40 (BIL 60 / VXUS 40), PASS, in the NVDA-only hand-off and in all three look-through cases; P1's action unchanged |
| Why it matched, or not | Value fell as predicted (−8%) and the decision held; VTI moved 0.09 points, not drastically, because NVIDIA is only 6.36% of VTI. Price was never tested: R1 changes an assumption, not the market. |

### My result (written after the run)

Result: My prediction got the direction of NVIDIA's value and the decision right, and the size of VTI's move wrong. NVIDIA's value fell 8% in the base case, from $120.43 to $110.85 (low $78.39 → $71.39, high $180.47 → $167.96), and the portfolio stayed 60/0/0/0/40 with PASS in every case. VTI did not drop drastically: its estimate moved from 9.21% to 9.12%. What fell was the model's value, not NVIDIA's price, which stayed at $225.51. R1 changes an assumption, so it cannot test my claim that the price would go down in the near future. The value fell because growth has to be paid for. Project 1 grew NVIDIA 3% a year forever while reinvesting only 2.6% of its after-tax operating profit, an implied 118% return on new capital. R1 uses the desk's rule instead, the one in Damodaran's stable-growth model and McKinsey's value driver formula: Reinvestment Rate = Growth Rate / Return on Capital. At a 20% return, NVIDIA must reinvest 15% and keeps less cash, so the terminal cash flow fell 12.1% in the base case. It fell most in the low case (15.4%), where Project 1 had assumed growth while NVIDIA was actually shrinking its investment. VTI barely moved because it is weighted by market cap. NVIDIA is 6.36% of the fund in Vanguard's 30 June 2026 N-PORT filing, so a 1.45-point fall in NVIDIA's expected return (+0.47% to −0.98%) moves VTI by about 6.36% × 1.45 ≈ 0.09 points. My "drastically" ignored that weight. R1 also had a side effect: Project 1 now values NVIDIA at $110.85, almost exactly the desk engine's $110.88 on history-only drivers, so the 8% gap between the two models is gone

### Third Locked Changed-Input Record: VXUS growth, the input the defer rests on

Both records above were run before the decision moved to defer (2026-12-06), and neither tests the input that
decision now rests on: VXUS's long-run growth (Project 2's feedback asked for a record on the decision's own input).
This one does. The prediction was committed and pushed before the run, in
[`6e6d3f1`](https://github.com/Jesstran12/Capstone/commit/6e6d3f14cbdc342f70b3199e7b4012772fe65eea) (2026-12-10 04:32:41 −0500); the run and
result followed in [`752aae3`](https://github.com/Jesstran12/Capstone/commit/752aae36498c563acf4d7fd1f80e4f9f3221d868) (04:36:02 −0500). The two
files are [`vxus-growth-prediction.txt`](vxus-growth-prediction.txt) and [`vxus-growth-result.txt`](vxus-growth-result.txt),
unchanged since those commits.

**My prediction (AI off, committed before the run), as committed:**

> Locked prediction, written 2026-12-10 before running `python scripts/vxus_growth_run.py 0.04` (VXUS growth 3% -> 4%; every other input unchanged, AI drivers off).

Raising VXUS growth from 3% to 4% should lift its forward return one-for-one, from 5.59% to about 6.59%, because the 2.59% dividend yield does not move, so VXUS on its own would clear the 6.5% objective. No mix should pass M5 anyway, because the 70% equity cap stops the portfolio from holding VXUS alone. The best mix under the cap, BIL 30 / VXUS 70, should rise by 0.70 x 1 point, from 5.03% to about 5.73%, still about 0.8 points short, and the held 65 / 0 / 0 / 20 / 15 should move only from 2.85% to about 3.00%. The decision to defer should not change: the condition I set before the test was "defer if no mix passes M5," and 4% is still below the roughly 5.4% growth the memo says a passing mix needs.

| Field | Entry |
|---|---|
| Input changed | VXUS long-run dividend growth in `fund_forward.forward_return`, run with `scripts/vxus_growth_run.py` |
| Old value (units) | 3% a year (the desk's terminal growth, `stock_valuation.TERMINAL_GROWTH`) |
| New value (units) | 4% a year |
| Expected direction of the output (AI off) | VXUS 5.59% → about 6.59%; best mix 5.03% → about 5.73%; held mix 2.85% → about 3.00% (prediction above) |
| Expected decision effect (AI off) | No mix passes M5; defer unchanged (prediction above) |
| Prediction commit (link and time) | <https://github.com/Jesstran12/Capstone/commit/6e6d3f14cbdc342f70b3199e7b4012772fe65eea>, 2026-12-10 04:32:41 −0500, pushed before the run |
| Actual output, before → after | **3% (before):** VXUS 5.59%; no mix passes; best mix 5.03%; held 2.85%, FAIL: M5. **4% (after):** VXUS 6.59%; no mix passes; best mix 5.73%; held 3.00%, FAIL: M5. VTI's look-through stayed at −2.03% in both runs |
| Decision changes? | No. No mix passes M5, so the condition set before the VXUS test ("defer if no mix passes M5") still holds |
| Why it matched, or not | All four predicted values and the decision matched (result below). One detail of the prediction's first line did not: the run used the admitted AI drivers (VTI −2.03% is the with-drivers figure), not "AI drivers off". The predicted numbers do not depend on it |

**My result (written after the run), as committed:**

```
Locked Changed-Input Record: result, 2026-12-10. One input changed: VXUS growth 3% -> 4%. Prediction committed and pushed first in 6e6d3f1 (docs/vxus-growth-prediction.txt).

BEFORE: python scripts/vxus_growth_run.py
VXUS growth 3.00%: VXUS forward return 5.59% (VTI look-through base -2.03%)
  Mandate search, both equity funds forward: no mix passes
  Best mix under the 70% equity cap, BIL 30 / VXUS 70: 5.03% against the 6.5% objective
  Held 65 / 0 / 0 / 20 / 15: 2.85%, FAIL: M5

AFTER: python scripts/vxus_growth_run.py 0.04
VXUS growth 4.00%: VXUS forward return 6.59% (VTI look-through base -2.03%)
  Mandate search, both equity funds forward: no mix passes
  Best mix under the 70% equity cap, BIL 30 / VXUS 70: 5.73% against the 6.5% objective
  Held 65 / 0 / 0 / 20 / 15: 3.00%, FAIL: M5

PREDICTION VS ACTUAL
VXUS forward return: predicted 6.59%, actual 6.59%. Match.
Any mix passes M5: predicted no, actual no. Match.
Best mix return: predicted 5.73%, actual 5.73%. Match.
Held mix: predicted 3.00%, actual 3.00% (FAIL: M5). Match.
Defer decision: predicted unchanged, actual unchanged. No mix passes M5, so the pre-set condition still holds.

WHAT IT SHOWS
The model behaved as its structure says it should: VXUS growth passes one-for-one into its return, and a portfolio feels it only by its VXUS weight (0.70 points for the best mix, 0.15 for the held mix). VTI's look-through stayed at -2.03%, so nothing else moved. Even with VXUS alone above 6.5%, the 70% equity cap keeps every mix short, so the defer decision does not rest on the 3% growth assumption; a one-point change in either direction is not close to flipping it.
```

## 5. The AI components

The system has four guarded GenAI tasks. The load-bearing one is `ai_desk.propose_drivers`: an admitted
proposal replaces the history-only default in `stock_valuation.evaluate`, so it moves every value, case,
implied return, VTI's estimate and the mandate search. The table below is for the release-trigger task;
the desk tasks are in the README's AI table.

| Task | Function | Guard | Decision made by code |
|---|---|---|---|
| Drivers from the MD&A (load-bearing) | `ai_desk.propose_drivers` | `stock_valuation.check_drivers` (growth −20% to 60% a year; margin within the filed 5-year range ± 5 pp) and `ai_desk.guard_drivers` (quotes verbatim; rationale numbers sourced) | values, cases, implied returns, portfolio |
| Investor memos | `ai_desk.investor_memo` | decision line equals code's; every number printed by code | persona decision (Labs 18–19 rules) |
| Committee brief | `ai_desk.committee_brief` | every number printed by code; length | none |
| Release triggers | `ai_triggers.extract_trigger_facts` | below | trigger fired or not |

Every live call is cached in `data/ai_cache/` with its prompt, model, raw output and time, and the guard
re-runs on cached output every time the system loads.

### Release-trigger task

| | |
|---|---|
| File and function | `ai_triggers.py` → `extract_trigger_facts` (the call), `guard` (the check), `evaluate_triggers` (the decision, in code) |
| Route | Purdue GenAI Studio, OpenAI-compatible `chat/completions`, model `llama3.1:latest`, temperature 0 |
| Work code cannot do | Read a free-text earnings release whose wording and layout change each quarter and locate Data Center revenue, the prior quarter, gross margin and next-quarter guidance |
| Guard | Every field present; numbers in a plausible range; every number written in the release; every quote verbatim in the release; Data Center ≤ total revenue. Any failure refuses the whole extraction |
| What the model never does | Decide a trigger. `evaluate_triggers` compares the admitted numbers |
| Fallback | Manual protocol: `run_manual` writes the exact prompt; the pasted output goes through the same guard |

### Live batch results (2026-12-04, `llama3.3:70b`, all calls cached in `data/ai_cache/`)

| Task | Admitted | Refused, and why |
|---|---:|---|
| Drivers (first run) | 3 of 21 | 18: my prompt asked for "five decimals"; the model returned one number to five decimal places. Guard correct; **prompt corrected** |
| Drivers (corrected prompt and quote check) | 17 of 21 | GOOGL: quote edited with "..."; WMT: quote; MA: rationale rounded a filed margin to "55"; COST: margin 40% against a filed 3.3%–3.8% |
| Investor memos | 71 of 72 | GOOGL Burry: owner earnings "73,495", a figure code never printed (filed values 72,764 and 73,266) |
| Committee briefs | 21 of 21 | (two first-run calls timed out and were rerun) |
| XOM, 2026-12-06 (added after the batch) | drivers, 3 memos, brief: all admitted | — (drivers' quotes are boilerplate: the guard checks they exist, not that they support the numbers) |
| NVIDIA Item 5.02 8-Ks, 2026-12-06 | 3 of 3 | — (code then counted an EVP's retirement as a top-officer change: substring bug, fixed with a test) |
| Morning notes, 2026-12-06 | 2 of 2 | — (the 2026-12-05 note passed but misreads the page: calls M3, with 56 points of room, "close to wrong" and omits the fired CEO trigger) |

Guard corrections made during the batch, each with a test: (1) quote comparison ignores bullets, ™ ® ©, curly
quotes and dash styles, which the model drops (AMD, AVGO, ORCL); (2) a quote may end before its sentence does
(one trailing punctuation mark ignored; WMT, UNH, PLTR); (3) the number guard ignores sign, as Lab 18's did:
it had falsely refused JPM's correct "negative 147,782". Edited and spliced quotes (GOOGL, ABBV first run)
still fail. Known gap: numbers written in words ("Ten point Sixty-six percent") pass the guard unchecked.

### Documented challenge or correction

| Field | Entry |
|---|---|
| Date, model, route (API or manual) | 2026-12-06 17:22 −0500, `llama3.3:70b`, Purdue GenAI Studio API (`ai_filings.morning_note`) |
| Release used (source link) | The Morning Book page for 2026-12-05 vs 2026-09-30 (`python src/morning_book.py 2026-12-05 2026-09-30`), built by code from NVIDIA's Item 5.02 8-Ks of 2026-11-12 (<https://www.sec.gov/Archives/edgar/data/1045810/000104581026000082/>) and 2026-11-23 (accession 0001045810-26-000090), FRED and the mandate measures |
| Raw output (or file) | [`data/ai_cache/note-bd023c74573a68a4e3ef45e2.json`](../data/ai_cache/note-bd023c74573a68a4e3ef45e2.json): "The mandate room shows that M2 and M3 are close to wrong with measured values of 0.00 and 60.00. What is wrong is not explicitly stated in the report, but areas for concern may be identified. New information includes the 8-K filings from various companies such as NVDA, MSFT, and META, and upcoming events like the FOMC meeting on 2026-12-08 and 2026-12-09." Guard result: admitted |
| What was wrong or challenged | Two conclusions are false, and the fact a committee member most needs is missing. (1) It calls M2 and M3 "close to wrong." M3 has the most room of any rule: the reserve is 60.00% against a 4.0% minimum, so 56.00 points. M2's +0.00 is structural, because IEF, LQD and VTI sit at 0%, which long-only allows, and the market can't push them below it. The rule that actually is close to wrong is M5: the return estimate is 6.54% against the 6.5% objective, 0.04 points of room, and BIL's return only has to slip from 3.73% to 3.66% to break it. The note never mentions M5. (2) It says "what is wrong is not explicitly stated in the report." The trigger board shows one trigger fired: NVIDIA's Item 5.02 8-Ks (2026-07-02, 2026-11-12, 2026-11-23), two of which name a top officer. The note mentions NVDA only among "various companies" filing 8-Ks. It also skips the two "not known" triggers, even though NVIDIA's earnings 8-K (Item 2.02, 2026-11-17) is on file to read. |
| How it was found (guard message or your own check) | The guard admitted it. Every number in the note (0.00, 60.00, the FOMC dates) appears on the printed page, and it has no buy/sell wording. The guard checks numbers, not conclusions. I found the errors by reading the note line by line against the page it was written from: the mandate-room table (M3 room +56.00, M5 room +0.04) and the trigger board (one fired, two not known). |
| Correction and resulting trigger status | Reject the note: it isn't shown to the committee, and the page's panels stand on their own. The code check that would have caught it: require the note to name every fired trigger and the rule with the least room among those the market can move (M3–M7; today M5), and refuse it otherwise. The trigger stays fired. Code decided it from EDGAR's item codes and the guarded 8-K readings. The note only describes the page and can't change a trigger's status. |

Correction implemented (2026-12-06): `ai_filings.morning_note` now also refuses a note that omits any fired trigger
or the rule with the least room among M3–M7 (`note_must_name`); the documented note is refused ("omits the fired
trigger …; omits M5"), the 2026-09-30 note is still admitted, and three tests cover it
(`tests/test_morning_book.py`). Record note: this code entered the repository inside commit `ac271bb`, whose
message mentions only the §5 placeholder, because that commit used `git commit -a`.

### AI analyst and event lab (added 2026-12-08, at the professor's request: AI that fetches and reads by itself)

| | AI analyst (`src/ai_analyst.py`) | Event lab (`src/event_lab.py`) |
|---|---|---|
| AI calls | `suggestion_reason` (one line per suggested stock), `read_earnings` (headline figures of the latest earnings release), `explain` (the portfolio comparison) | `interpret` (a plain-English event into eight model inputs), `exposure` (NVIDIA's MD&A on the event), `explain` (the result) |
| Work code cannot do | Read a press release whose wording changes each quarter; write the comparison in plain English | Turn a free-text question ("what if the Fed hikes 1%?") into sized inputs; find the sentence in a 10-K that shows exposure |
| What code does | Ranks candidates by implied return at the as-of date's price; fetches the 8-K Item 2.02 and its EX-99.1 from EDGAR; values the stock; searches the mandate with the stock (≤ 10% each, counted as equity); writes the portfolio only on Add | Applies the inputs to Project 1's engine (WACC components, five pro-forma years; the engine not edited), the desk and the held mix (BIL reprices with the rate) |
| Guard | Every figure's quote must appear verbatim in the release and the figure in its quote; every number in a reason or explanation must appear in the facts given | Every input must be a number inside stated limits (rates ±300 bp …) or the whole answer is refused; the exposure quote must be verbatim; explanation numbers must come from the results |
| The user decides | Add / Undo / Reset; nothing changes otherwise | The inputs appear in an editable table; Run with these inputs |
| Fallback | Chat waits at most 45 s, then shows code's results; after a failure, live calls are skipped for 10 minutes; manual protocol in the tab | Code matches the question to a preset (`_code_match`) and says so |
| Run record | On 2026-12-08 Purdue GenAI Studio returned HTTP 504 (gateway time-out) to every call, including a one-word test; no live output from these tasks is cached yet. The code paths, guards and fallbacks are tested (`tests/test_ai_analyst.py`, `tests/test_event_lab.py`), including a guard refusing an invented net-income quote | same |

Two judgments added with these tools, stated on screen: a stock held directly counts as equity under M4 and is capped
at 10% of the reserve (rule S1, the capstone's, not Project 2's); in the event lab, a desk stock's margin moves in
proportion to its own margin (each point of the event = 5% of it), so a cut sized for NVIDIA's 73% gross margin does
not wipe out a 4%-margin retailer. The Projection tab (`src/projection.py`) uses no AI: base = the estimated return
compounded, low / high = 5th and 95th percentile from the portfolio's volatility, net of expense ratios and yearly
rebalancing, after the 4% payout.

## 5b. Analyst review and fixes (2026-12-06)

I asked Claude Code to act as a committee analyst and list the system's weaknesses. It listed eight; I approved fixing all of them. Each
is in the app with tests (`tests/test_fixes.py`, `tests/test_scenario.py`, `tests/test_desk.py`).

| Fix | Result | Effect on the decision |
|---|---|---|
| 1. VXUS valued forward like VTI (`fund_forward.py`): dividend yield from data (12-month total return ÷ price return, Project 2 adjusted closes and Nasdaq unadjusted closes) + growth (3%, the desk's terminal rate) | VXUS 2.59% + 3% = 5.59% (history 10.75%); no mix passes M5; the best under M4 is 70% VXUS + 30% BIL = 5.03%. A mix passes only with VXUS at about 8%. Valuing the uncovered 60% of VTI forward too: VTI −7.08%, still no mix | **Changed it.** The condition in Part 2 ("defer if, after VXUS is valued, no mix passes M5") was met; my call: defer and ask the committee |
| 2. Calibration: equity risk premium each price implies (`scenario.implied_erp`) | Median 1.61% (14 stocks) against the desk's 4.42%; 10 stocks not justified at any premium ≥ 0 | The engine is conservative relative to the market |
| 3. Pass probability (`portfolio_tools.pass_probability`, Project 2's bootstrap, seed 43900) | 60/40 passes M5 in 51% of 300 resampled histories (expected return 1.5% to 11.2%, 5th–95th); 0% with VXUS forward | Supports deferring |
| 4. Trade ticket | 65/0/0/20/15 → 60/0/0/0/40 on $5m: turnover 25%, cost $2,500 at 0.10% | None (shown only if 60/40 is adopted later) |
| 5. Banks: excess-return model (`stock_valuation.value_financial`) | JPM $256.66 vs $330.83; BAC $36.85 vs $54.43. Visa still uncovered (shares only by class) | Shown, kept out of the committed look-through (it would move VTI −2.03% → −2.41%; portfolio unchanged) |
| 6. AI drivers beside their quotes (`ai_desk.driver_support`) | 12 of 18 admitted proposals cite quotes that never discuss the proposed margin; JNJ, PG and XOM quotes never discuss growth | A judgment gap the guard leaves; flagged in the app |
| 7. Committee pack | One HTML page from the app (prints to PDF) | None |
| 8. Point-in-time banner | Prices and values frozen at 30 Sep 2026 | None |

Not yet done, stated as conditions in memo Part 2: the bond funds (IEF, LQD) are still estimated from their past
returns, and the VXUS growth rate is a judgment, not a sourced figure.

## 6. Named AI uses in building the system

| Tool and model | Date | Task | Disposition | Independent check |
|---|---|---|---|---|
| Claude Code, Claude Opus 5.5 | 2026-12-03 | Wrote `integration.py`, `ai_triggers.py`, `app.py`, the capstone tests and drafts of these documents | Accepted after the checks; I made the recommendation and the system rating | Both reused suites pass unchanged; known answers in §2; app renders in a headless test |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | Proposed a constant 6.5% NVDA weight in VTI | **Qualified:** kept as a labelled judgment; the sensitivity shows the action depends on it | Weight sweep in §1; **verified 2026-12-05: 6.36%** from VTI's 30 Jun 2026 N-PORT (filed 2026-08-28, before the as-of date) |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | Built the stock desk (`desk_data.py`, `stock_valuation.py`, `ai_desk.py`, desk tab, `tests/test_desk.py`) | Accepted after the checks | Known answer by hand; P1 cross-check on NVDA; persona decisions reproduce the Lab 18–19 memos; 32 tests |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | First desk engine held the latest year's net capital spending (capex − D&A) as a share of revenue for ever | **Corrected:** values were not credible (AMZN $11.66, AMD $12.81, WMT $19.35) because 2025's AI capex was treated as permanent while growth faded to 4%. Reinvestment now follows growth through each company's sales-to-capital ratio, with terminal reinvestment g / RONIC | AMZN $45.73, WMT $37.33; the direction of the finding (prices above values) did not change |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | First fetcher used the cover-page share count | **Corrected:** XBRL companyfacts drops per-class counts, so GOOGL, META and PLTR had none and MA and V had one class only (MA $68bn market cap). Switched to diluted weighted-average shares, P1's basis; Visa still has no total and is marked not covered | MA $487bn |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | SEC's ticker list mapped XOM to ExxonMobil Holdings Corp (CIK 2115436), with no 10-K by the as-of date | **Rejected** the silent substitution of the old CIK: which entity traded as XOM on 2026-09-30 could not be established from the cached sources; XOM left out and the reason recorded | **Revisited 2026-12-05:** VTI's N-PORT for 2026-09-30 lists ExxonMobil Holdings Corp (CUSIP 30233Q108), and its 8-K12B (2026-07-01) makes it successor issuer to Exxon Mobil Corp. XOM is now valued from CIK 34088's FY2025 10-K, shares from the joint Q2 2026 10-Q (basic: no diluted count filed), both filed before the as-of date. Value $133.22 on history-only drivers (implied +3.2%), $156.99 with its admitted AI drivers (implied +6.4%), vs a price of $162.75 |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | Drafted a memo trigger "VTI estimate above about 9%" | **Corrected** by a sweep: VTI re-enters only at 10.5%; at 9% and 10% the answer is still 60/0/0/0/40 | trigger now 10.5% |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | Moved the hardcoded SEC contact email to `SEC_USER_AGENT` and rewrote git history | Accepted | `git grep` over all commits finds no email |
| Claude Code, Claude Opus 5.5 | 2026-12-10 | Drafted Edition B (`docs/research-evolution.md`) from the dated commits and this record; rewrote third-person passages into my voice; added the data checks and the visible output file | Draft; every position and call in Edition B is one I made on the date and commit it cites | Each cited commit exists and says what the table says |
| Claude Code, Claude Fable 5.1 and 5.2 | 2026-09 to 2026-11 | Project 1 and Project 2 | As recorded in each project's own `docs/validation-and-ai-use.md` | Same |
| Google Gemini (web, Auto mode; version not shown) | 2026-12-10 | Reviewed the AI-written tests in `tests/test_integration.py` as a second, independent system | Two findings accepted, one qualified (its proposed assertion failed on correct code) | §6c; the strengthened tests pass |

## 6b. What the AI did well, where it struggled, and what I checked myself

| | Claude Code (built the system) | Purdue GenAI Studio, llama3.3:70b (runs inside it) |
|---|---|---|
| Did well | Wrote the integration layer so both reused suites still pass unchanged; in the analyst review (§5b) it found the VTI/VXUS asymmetry that changed the decision to defer; the cold run it ran found a silent wrong result (cached AI answers ignored on a fresh clone) and it fixed it with a regression test | Admitted output on most tasks: 17 of 21 driver proposals, 71 of 72 investor memos, 21 of 21 committee briefs, 3 of 3 Item 5.02 8-K readings |
| Struggled | First valuation engine treated 2025's AI capital spending as permanent (AMZN $11.66); first share counts made Mastercard a $68bn company; proposed a constant 6.5% NVIDIA weight; drafted a VTI trigger at 9% that a sweep showed should be 10.5%; wrote parts of the record about me in the third person ("the student"); rewritten into my voice on 2026-12-10 | Proposals are generic (nine companies share one of three growth paths; UNH accelerates with no supporting quote); 12 of 18 admitted proposals cite quotes that never discuss the margin; invented an owner-earnings figure (GOOGL); the 2026-12-05 morning note misread the mandate room and left out the fired CEO trigger |
| What I checked myself | The R1 terminal rule against Damodaran's stable-growth model and McKinsey's value-driver formula (my result, §4); the choice to use only VTI's holdings report filed by the as-of date, not the later September one (my decision, 2026-12-05); my own cold run from a fresh clone (§8) | The morning note line by line against the page it was written from (§5), which led to a code check that now refuses such notes; the guard's refusals in the live batch |

Second sources for the inputs, checked by code on 2026-12-10, are in [`data-cards.md`](evidence/data-cards.md) and
`tests/test_data_checks.py`: the hand-copied ETF prices against Nasdaq, and Project 1's hand-typed NVIDIA
statements against SEC XBRL.

## 6c. Two independent AI systems compared: a second check of the AI-written tests

Claude wrote most of the tests, so a second, independent system reviewed them. On 2026-12-10, at my request,
Claude Code gave the same task to itself and to Google Gemini (gemini.google.com, signed out, "Auto" mode; the
model version is not shown): name the three tests in `tests/test_integration.py` that could still pass if the
code were wrong, a bug each would miss, and the assertion that would catch it. Claude's answer was saved before
Gemini's was read. Both answers, Gemini's verbatim: [`second-ai-review-2026-12-10.md`](evidence/second-ai-review-2026-12-10.md).

| Test | Claude | Gemini | Check run on it | Disposition and change |
|---|---|---|---|---|
| `test_implied_return_rises_with_value` | Weak: ordering only | Weak: ordering only | Agreed; a wrong horizon or a missing ke term keeps the order | **Accepted.** Each case now matches the formula, and the values are pinned (−7.29%, −0.98%, +5.54%) |
| `test_handoff_is_material_it_changes_the_portfolio` | Weak: "something moved" | Weak: a wrong-sign hand-off passes | Agreed | **Accepted.** The Project 1 case runs must be exactly 60 / 0 / 0 / 0 / 40, with VTI below the base run |
| `test_nvda_history_uses_project2_months_and_no_later_data` | Also weak (listed fourth) | Weak; proposed `last == est["months"][-1]` | Ran it: that assertion would **fail on correct code**, because `last` is NVIDIA's last close (2026-09-23) and the month label is "2026-09" | **Qualified.** The window is pinned instead (2021-12 to 2026-09, 58 months), with the last close inside its final month and the return at 52.26% |
| `test_contradiction_is_detected_and_measured` | Weak: signs only | Not listed | Ran it: a tenfold error in the look-through would pass | **Accepted** from Claude alone: 1.27% and −0.87% pinned |

Result: the two systems agreed on two of three, and each found one the other ranked lower. One of Gemini's
proposed fixes was wrong, and running it caught that. All 88 capstone tests that run without Streamlit pass
with the stronger assertions.

**Do the stronger tests catch what the old ones missed?** Two bugs were planted in a copy of `src/integration.py`
and both versions of the two agreed tests were run against them (2026-12-10):

| Planted bug | Old tests | Strengthened tests |
|---|---|---|
| Implied return over a 4-year horizon instead of 5 (`HORIZON_YEARS = 4`) | pass (the bug goes unnoticed) | `test_implied_return_rises_with_value` **fails** |
| Hand-off with the NVIDIA view and its history swapped, so VTI moves the wrong way | pass (the bug goes unnoticed) | `test_handoff_is_material_it_changes_the_portfolio` **fails** |

On the unplanted code both versions pass.

## 7. Limitations and what each does

| Limitation | Effect |
|---|---|
| Constant NVDA weight in VTI | Condition on the action; trigger "verified weight below about 1%" |
| Implied-return conversion is a convention | Three cases bracket it; all three give the same weights at the verified 6.36% |
| VTI/VXUS split was already unstable in Project 2 | The memo states the result as "less VTI" with a range, not a point |
| A 30% equity fall costs 10.50% at the held weights (35% equity), past the 10% loss limit; Project 2's 40% equity cap did not contain it (Project 2 feedback) | Memo §5 trigger and committee ask 3: at 30% equity (70 / 0 / 0 / 15 / 15) the fall costs 9.0%; return estimate 3.14% forward vs 2.85% held |
| Two risk-free rates | Test B failed; fixed in the integration layer (P1 cases rerun at DGS10). P1 as submitted still states 5.00%, reported by the test |
| AI drivers admitted for 18 of 22 desk stocks, but 12 of the 18 cite quotes that never discuss the margin they propose | Open claim #10; trigger in the memo; the action does not rest on them (VTI −2.03% with them, −2.24% without) |
| VXUS valued forward with a judged 3% growth rate, not a sourced one | No mix passes M5 at 3%; one passes only near 5.4% growth. Sourcing it is a condition for moving the system back to revise (memo Part 2) |
| Desk coverage (no banks, Visa) | 39.6% of VTI valued; the rest keeps its history |
| AI analyst and event lab not yet run live (GenAI Studio down, 2026-12-08) | Code results, guards and fallbacks shown; AI text appears once the service answers and is then cached |
| Event sizes (e.g. recession = growth −8 pp, margin −3 pp, ERP +1 pp) are judgments | Shown as an editable table; results are a stress view, not a forecast |
| Suggestions re-rank on prices only | Fundamentals are as last downloaded, not as of the chosen date; stated in the tab |
| Release-trigger reader (`ai_triggers`) not yet run on an earnings release | The two release triggers stay "not known"; the 8-K reader has run live on three real filings (2026-12-06) |

## 8. Cold run

> **Runs 1–2: automated cold runs by Claude Code, 2026-12-06, not by me.** A fresh `git clone` into an
> empty folder, a clean environment (`env -i`: no `.env`, no `GENAI_API_KEY`, no `SEC_USER_AGENT`), README
> commands only, Python 3.15.2 on macOS. My own cold run, by a person, is recorded below them.

| Field | Run 1 (`ba20be8`…`ac737cb` state, before the fix) | Run 2 (`141c2e5`) |
|---|---|---|
| Command | `git clone …; python3 -m venv .venv && source .venv/bin/activate; pip install -r requirements.txt; python src/integration.py; python -m pytest -q tests; streamlit run app.py` | same |
| First failure | No crash, but a **silent wrong result**: "AI drivers admitted for 0". The cache key includes the model name; with no `.env` the code defaulted to `llama3.1:latest`, while every cached answer was made with `llama3.3:70b`, so a stranger saw history-only values (look-through base −2.24% instead of −2.05%; TSLA's low case `nan`). Also found: the README's trailing `# comments` break the commands in an interactive zsh (I hit this with pytest) | none: output identical to the developer machine, line for line |
| Elapsed time | 52 s (clone to app serving) | 50 s |
| Where the result is | terminal output; app at localhost (HTTP 200) | same; 57 tests passed |
| Fix pushed, or clean | `141c2e5`: default model = `llama3.3:70b` (also in `.env.example`); README commands without inline comments; regression test `test_a_fresh_clone_finds_the_cached_ai_answers` | clean |

**My cold run (a person, not the AI):**

| Field | Entry |
|---|---|
| Command | 2026-12-06, my Mac (macOS, Python 3.15.2), new folder `~/Desktop/capstone-coldrun`, no `.env`: `git clone https://github.com/Jesstran12/Capstone.git`, `python3 -m venv .venv`, `pip install -r requirements.txt`, `python src/integration.py`, `python -m pytest -q tests`, `streamlit run app.py` |
| First failure | None. (A first attempt ran in a leftover folder from an earlier clone, so the clone was refused and old code ran: 65 tests, no `src/`. It was discarded; the folder was deleted and the run repeated from a fresh clone.) |
| Elapsed time | Not timed exactly: the app was up at 20:49:54, 3.5 minutes after the discarded attempt's app started (20:46:23), so the whole run took under 4 minutes; tests 17.17 s; packages came from pip's local cache |
| Where the result is | Terminal: the NVDA hand-off, both cross-component tests, the 25-stock desk and the look-through (base VTI 12.51% → −2.03%; 60 / 0 / 0 / 0 / 40 PASS in every case); `76 passed`; app at http://localhost:8501 |
| Fix pushed, or clean | Clean |

**Classmate's cold run (a second person, not the AI):**

| Field | Entry |
|---|---|
| Who and when | Alina Mato, a classmate in FIN 43900, 2026-12-10, on her own MacBook Air (Apple Silicon), macOS, Python 3.14.7 |
| Version run | `main` at `745d190`, the commit pushed that morning |
| Command | In a new, empty folder under `~/Documents`: `git clone https://github.com/Jesstran12/Capstone.git`, `cd Capstone`, `python3 -m venv .venv && source .venv/bin/activate`, `pip install -r requirements.txt`, `python src/integration.py`, `python -m pytest -q tests`, `streamlit run app.py` |
| First failure | None |
| Elapsed time | About 5 minutes from cloning to the app opening (her estimate) |
| Where the result is | Terminal and the app at localhost. She did not report the test count or the "Look-through Base" line; on the same commit the line reads `Look-through Base: 39.6% of VTI valued; VTI 12.51% -> -2.03%; 60 / 0 / 0 / 0 / 40 PASS` |
| Help used | None from me. She disclosed that ChatGPT organized the README's commands for her and suggested a separate test folder; the commands she ran are the README's own |
| Fix pushed, or clean | Clean |

## 9. Detail moved from the decision memo (2026-12-10)

The memo was cut to two pages on 2026-12-10. Nothing in its recommendation changed; the detail below moved here.

### Track record of the investment component (`python src/track_record.py`)

Scope: Project 2's search and mandate check only, replayed at every month-end from 2023-11 to 2026-09 using
prices to that month, then holding the chosen weights for the next 12 months. Project 1 and the desk cannot be
replayed point-in-time without each month's filings, so this does not test them.

| Measure | Result |
|---|---|
| Month-ends replayed | 35 |
| A mix passing every rule existed | 24 of 35 (69%); none in 2023-11 to 2024-07 or 2025-03 to 2025-04 |
| Holds with a full 12 months to score | 12 |
| Of those, 12-month loss beyond the 10% limit | 0; worst 12-month result +7.80% |
| Mean one-way turnover between consecutive passing months | 7.0% (largest 20.0%) |
| Last month (2026-09) | 65 / 0 / 0 / 20 / 15, Project 2's answer as submitted |

### Further triggers, and the full wording of the memo's

| Trigger | Now | Action |
|---|---|---|
| Verified NVDA weight in VTI below about 1% | 6.36% (VTI N-PORT, period 30 Jun 2026, filed 28 Aug 2026); the 30 Sep report shows 7.15% but was filed 27 Nov 2026, after the as-of date | Project 2's original 65 / 0 / 0 / 20 / 15 |
| Admitted AI drivers lift the desk's look-through VTI estimate to 10.5% or more (VTI re-enters at 10 points; at 12.5% the original weights return) | −2.03% (base), 18 of 22 admitted | Rerun the search |
| Risk-free rate the system uses for NVDA differs from DGS10 by more than 25 bp | 0 bp (Project 1 as submitted: 26 bp) | Re-align before any decision use |
| A 30% equity fall at the held 35% equity | Costs 10.50%; Project 2's 15% to 40% equity range did not contain it (at 40% it costs 12%) | At 70 / 0 / 0 / 15 / 15 it costs 9.0%; forward return 2.85% → 3.14%, past averages 6.54% → 6.10% |
| NVIDIA 8-K Item 5.02 naming its CEO or CFO | Clear at 2026-09-30 (the July 5.02 is an EVP). Fired after the as-of date: 2026-11-12 Huang resigned, Kress interim CEO; 2026-11-23 Huang reinstated (guarded AI readings, 2026-12-06) | Committee reruns Project 1's low case before the next decision; no automatic change |

### Further limits the memo summarises

- **The mechanism in full.** NVDA returned 52.26% a year over Project 2's 58-month window; at its 6.36% weight it
  supplied about 3.3 of VTI's 12.51 points. Replacing it with Project 1's view (−7.29%, −0.98%, +5.54%) cuts VTI
  to 8.72% to 9.54%, and the search drops VTI; volatility rises from 5.29% to 6.15%.
- **Calibration.** Prices imply a median equity risk premium of 1.61% against the desk's 4.42% (§5b, fix 2).
  JPM and BAC, valued with an excess-return model, are below their prices but not in the look-through; Visa is
  not valued.
- **Conventions.** The NVDA weight in VTI is held constant over 2021 to 2026, which overstates its historical
  contribution; the implied return assumes price converges to value over five years.
- **Leadership shocks.** Project 1's three cases differ only in growth, margin, operating expenses and cost of
  equity; no input models a change of chief executive. The system can only flag one through the 8-K trigger.
- **Events.** The event lab's presets: a 100 bp rate rise lifts the held forward return from 2.85% to 3.41% (BIL
  earns the higher rate); a recession lowers it to 2.27%; none reaches 6.5%. Event sizes are judgments.

