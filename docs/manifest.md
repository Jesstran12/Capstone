# Submission manifest: Capstone

Every location is a GitHub link except the videos. Repository: <https://github.com/Jesstran12/Capstone>
_(create the repository and push before submitting; grant the instructional team access if private)._

| Item | Location |
|---|---|
| Repository | https://github.com/Jesstran12/Capstone |
| AI component, load-bearing (file and function) | [`src/ai_desk.py`](https://github.com/Jesstran12/Capstone/blob/main/src/ai_desk.py) → `propose_drivers` (call), `guard_drivers` + [`src/stock_valuation.py`](https://github.com/Jesstran12/Capstone/blob/main/src/stock_valuation.py) `check_drivers` (output check), `stock_valuation.evaluate` (uses it) |
| Other AI tasks | `ai_desk.investor_memo`, `ai_desk.committee_brief`; [`src/ai_triggers.py`](https://github.com/Jesstran12/Capstone/blob/main/src/ai_triggers.py) → `extract_trigger_facts` |
| AI analyst (tab 4): suggestions, earnings pulled from EDGAR, portfolio comparison, Add | [`src/ai_analyst.py`](https://github.com/Jesstran12/Capstone/blob/main/src/ai_analyst.py) → `candidates` + `suggestion_reason` (AI, guarded), `earnings_release` (code: EDGAR 8-K Item 2.02, EX-99.1) + `read_earnings` (AI call, guard: verbatim quotes, values in their quotes), `compare` (code: mandate search with the stock), `explain` (AI, guarded), `adopt` / `undo` / `reset`; tests [`tests/test_ai_analyst.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_ai_analyst.py) |
| Event lab (tab 5): market event → WACC, pro-forma, portfolio | [`src/event_lab.py`](https://github.com/Jesstran12/Capstone/blob/main/src/event_lab.py) → `interpret` (AI call; guard `check`: stated limits; code fallback `_code_match`), `nvda` (Project 1's engine: WACC components, five pro-forma years), `portfolio`, `exposure` (AI, verbatim MD&A quote), `explain` (AI, guarded); tests [`tests/test_event_lab.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_event_lab.py) |
| Projection (tab 6) | [`src/projection.py`](https://github.com/Jesstran12/Capstone/blob/main/src/projection.py) → `project`, `annual_costs`; tests [`tests/test_projection.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_projection.py) |
| Evaluate a stock not on the desk | [`src/new_stock.py`](https://github.com/Jesstran12/Capstone/blob/main/src/new_stock.py) → `evaluate_new`, `add`, `remove`; app: Stock desk → Evaluate another stock |
| Stock desk | [`src/desk_data.py`](https://github.com/Jesstran12/Capstone/blob/main/src/desk_data.py), [`src/stock_valuation.py`](https://github.com/Jesstran12/Capstone/blob/main/src/stock_valuation.py) → `desk`, `look_through`; cached data [`data/desk/`](https://github.com/Jesstran12/Capstone/tree/main/data/desk) |
| Integration (material input) | [`src/integration.py`](https://github.com/Jesstran12/Capstone/blob/main/src/integration.py) → `nvda_handoff` → `vti_with_nvda_view` → `run_integrated` |
| Cross-component test | [`src/integration.py`](https://github.com/Jesstran12/Capstone/blob/main/src/integration.py) → `contradiction_test`, `shared_rate_test`; [`tests/test_integration.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_integration.py) |
| Reused work disclosed | [`README.md` → What was reused](https://github.com/Jesstran12/Capstone/blob/main/README.md#what-was-reused-repaired-and-added) |
| Decision memo | [`docs/decision-memo.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/decision-memo.md) |
| Validation and AI use, with the Locked Changed-Input Record | [`docs/validation-and-ai-use.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/validation-and-ai-use.md) |
| Reuse from Projects 1 and 2 (sources) | [`docs/reused-from-projects.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/reused-from-projects.md) |
| Locked prediction commit | <https://github.com/Jesstran12/Capstone/commit/a992cd187abf3b94d6b0fc7d7e9da5a278878cf0> (2026-12-05 21:51 −0500) |
| Beyond the base: Morning Book plan and status | [`docs/morning-book-plan.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/morning-book-plan.md) |
| Morning Book code | [`src/market_data.py`](https://github.com/Jesstran12/Capstone/blob/main/src/market_data.py), [`src/morning_book.py`](https://github.com/Jesstran12/Capstone/blob/main/src/morning_book.py) → `build`, [`src/track_record.py`](https://github.com/Jesstran12/Capstone/blob/main/src/track_record.py) → `replay`, [`src/ai_filings.py`](https://github.com/Jesstran12/Capstone/blob/main/src/ai_filings.py) → `read_8k`, `guard_8k`; tests [`tests/test_morning_book.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_morning_book.py) |
| Locked prediction 2 commit (repair R1) | <https://github.com/Jesstran12/Capstone/commit/9fe62513515abe45ba40bd687812669daf82f82a> (2026-12-05 23:25 −0500) |
| Analyst tools (What-if lab, forward fund returns, pass probability, trade ticket, implied risk premium) | [`src/scenario.py`](https://github.com/Jesstran12/Capstone/blob/main/src/scenario.py) → `run`, `implied_erp`; [`src/fund_forward.py`](https://github.com/Jesstran12/Capstone/blob/main/src/fund_forward.py) → `forward_return`; [`src/portfolio_tools.py`](https://github.com/Jesstran12/Capstone/blob/main/src/portfolio_tools.py) → `pass_probability`, `trade_ticket`; [`app.py`](https://github.com/Jesstran12/Capstone/blob/main/app.py) |
| Archived parts of Projects 1 and 2 | [`archive/`](https://github.com/Jesstran12/Capstone/tree/main/archive) |
| Launch-post draft | [`docs/launch-post.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/launch-post.md) |
| Video 1, how I built it with AI (≤ 6:00) | _(YouTube URL, title, duration)_ |
| Video 2, technical overview (≤ 10:00) | _(YouTube URL, title, duration)_ |
| Video 3, committee presentation, opens with the system running live (≤ 8:00) | _(YouTube URL, title, duration)_ |
| Video scripts and timestamp indexes | [`docs/video-scripts.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/video-scripts.md) |
| Transcripts | _(docs/transcript-video-1.txt, -2.txt, -3.txt links)_ |

## Pre-submission checklist

- [x] The two statements open the README, memo, each video and the launch post (written; say them on camera)
- [x] Locked prediction written AI-off, committed and pushed before the run; result filled in
- [x] Live AI batch (`python src/ai_desk.py`) run and cached; at least one refused or corrected output recorded
- [x] One live AI run on real filings (NVIDIA 8-Ks, morning note), with the challenge recorded (§5)
- [x] NVDA weight in VTI verified (Vanguard's SEC N-PORT filings: 30 Jun for the decision, 30 Sep as cross-check)
- [x] Final two-part recommendation written in the memo
- [x] Cold run from a fresh clone recorded (two automated runs and the student's own run, §8)
- [ ] Videos Unlisted or Public, face on camera, transcripts enabled
- [x] Repair R1 (one NVDA terminal assumption) done, with a second Locked prediction committed before its run; result written
- [x] Repair R2: Vanguard VTI holdings file committed in `data/market/`, `NVDA_IN_VTI` replaced
- [x] App opens on a Start here box with the tabs in story order (Decision first, Morning Book last); opens offline at 2026-09-30; every unskipped test passes
- [x] Track-record table in the memo, with its scope (investment component only) stated
- [x] Any piece still a skeleton is labelled as such in the README, or removed
- [ ] Same `.md` files attached on Brightspace
