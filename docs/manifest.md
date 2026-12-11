# Submission manifest: Capstone

Every location is a GitHub link except the videos. The first table is the rows the capstone assignment requires, in the course template's order, plus the
launch-post draft and the AI-component pointer. Editions A and B are not submitted for the capstone.

**Submitted commit:** the head of `main` at the Brightspace submission on 2026-12-10; its hash is in the Brightspace submission comment ([commit list](https://github.com/Jesstran12/Capstone/commits/main)).

| # | Item | Location | Title, duration or as-of | Timestamp index |
|---:|---|---|---|---|
| 1 | Repository | <https://github.com/Jesstran12/Capstone> | Data as of 2026-09-30 | — |
| 2 | Visible executed output | [`output/integration-run.txt`](https://github.com/Jesstran12/Capstone/blob/main/output/integration-run.txt): inputs, as-of dates, the hand-off, both cross-component tests, the desk, the look-through and the forward valuation the decision rests on; summary in [`README.md` → The decision](https://github.com/Jesstran12/Capstone/blob/main/README.md#the-decision) | As of 2026-09-30 | — |
| 3 | Decision memo | [`docs/decision-memo.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/decision-memo.md) | 2026-12-10 | — |
| 4 | Validation and AI use, with the three Locked Changed-Input Records | [`docs/validation-and-ai-use.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/validation-and-ai-use.md) | — | — |
| 5 | Video 1, how I built it with AI (≤ 6:00) | <https://youtu.be/-seR0SEAZ4c> (unlisted) | "Capstone Video 1", 5:31 | [`docs/videos/timestamps.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/videos/timestamps.md) §1 |
| 6 | Transcript, Video 1 | [`docs/transcript-video-1.txt`](https://github.com/Jesstran12/Capstone/blob/main/docs/transcript-video-1.txt) | — | — |
| 7 | Video 2, codebase walkthrough (≤ 10:00) | <https://youtu.be/27BztdKDKpI> (unlisted) | "Capstone Video 2", 9:30 | [`docs/videos/timestamps.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/videos/timestamps.md) §2 |
| 8 | Transcript, Video 2 | [`docs/transcript-video-2.txt`](https://github.com/Jesstran12/Capstone/blob/main/docs/transcript-video-2.txt) | — | — |
| 9 | Video 3, committee presentation, opens with the system running live (≤ 8:00) | <https://youtu.be/O822jaDtPeM> (unlisted) | "Capstone Video 3", 7:47 | [`docs/videos/timestamps.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/videos/timestamps.md) §3 |
| 10 | Transcript, Video 3 | [`docs/transcript-video-3.txt`](https://github.com/Jesstran12/Capstone/blob/main/docs/transcript-video-3.txt) | — | — |
| 11 | Optional deployed output | None (runs locally from the README) | — | — |
| 12 | Launch-post draft | [`docs/launch-post.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/launch-post.md) | — | — |
| 13 | AI component, load-bearing (file and function), with its validation evidence | [`src/ai_desk.py`](https://github.com/Jesstran12/Capstone/blob/main/src/ai_desk.py) → `propose_drivers` (call), `guard_drivers` + [`src/stock_valuation.py`](https://github.com/Jesstran12/Capstone/blob/main/src/stock_valuation.py) `check_drivers` (output check), `stock_valuation.evaluate` (uses it); evidence: [`docs/validation-and-ai-use.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/validation-and-ai-use.md) §5 | — | — |

**Access confirmation:** The repository is public, so it is open to the instructional team. All three videos are Unlisted and play while logged out (checked 2026-12-10 in a browser not signed in to YouTube).

## Additional pointers

| Item | Location |
|---|---|
| Research evolution, my own record (not submitted: the capstone page says Editions A and B are yours to keep) | [`docs/research-evolution.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/research-evolution.md) |
| Other AI tasks | `ai_desk.investor_memo`, `ai_desk.committee_brief`; [`src/ai_triggers.py`](https://github.com/Jesstran12/Capstone/blob/main/src/ai_triggers.py) → `extract_trigger_facts` |
| AI analyst (tab 4): suggestions, earnings pulled from EDGAR, portfolio comparison, Add | [`src/ai_analyst.py`](https://github.com/Jesstran12/Capstone/blob/main/src/ai_analyst.py) → `candidates` + `suggestion_reason` (AI, guarded), `earnings_release` (code: EDGAR 8-K Item 2.02, EX-99.1) + `read_earnings` (AI call, guard: verbatim quotes, values in their quotes), `compare` (code: mandate search with the stock), `explain` (AI, guarded), `adopt` / `undo` / `reset`; tests [`tests/test_ai_analyst.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_ai_analyst.py) |
| Event lab (tab 5): market event → WACC, pro-forma, portfolio | [`src/event_lab.py`](https://github.com/Jesstran12/Capstone/blob/main/src/event_lab.py) → `interpret` (AI call; guard `check`: stated limits; code fallback `_code_match`), `nvda` (Project 1's engine: WACC components, five pro-forma years), `portfolio`, `exposure` (AI, verbatim MD&A quote), `explain` (AI, guarded); tests [`tests/test_event_lab.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_event_lab.py) |
| Projection (tab 6) | [`src/projection.py`](https://github.com/Jesstran12/Capstone/blob/main/src/projection.py) → `project`, `annual_costs`; tests [`tests/test_projection.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_projection.py) |
| Evaluate a stock not on the desk | [`src/new_stock.py`](https://github.com/Jesstran12/Capstone/blob/main/src/new_stock.py) → `evaluate_new`, `add`, `remove`; app: Stock desk → Evaluate another stock |
| Stock desk | [`src/desk_data.py`](https://github.com/Jesstran12/Capstone/blob/main/src/desk_data.py), [`src/stock_valuation.py`](https://github.com/Jesstran12/Capstone/blob/main/src/stock_valuation.py) → `desk`, `look_through`; cached data [`data/desk/`](https://github.com/Jesstran12/Capstone/tree/main/data/desk) |
| Integration (material input) | [`src/integration.py`](https://github.com/Jesstran12/Capstone/blob/main/src/integration.py) → `nvda_handoff` → `vti_with_nvda_view` → `run_integrated` |
| Cross-component test | [`src/integration.py`](https://github.com/Jesstran12/Capstone/blob/main/src/integration.py) → `contradiction_test`, `shared_rate_test`; [`tests/test_integration.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_integration.py) |
| Reused work disclosed | [`README.md` → What was reused](https://github.com/Jesstran12/Capstone/blob/main/README.md#what-was-reused-repaired-and-added) |
| Reuse from Projects 1 and 2 (sources) | [`docs/build-notes/reused-from-projects.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/build-notes/reused-from-projects.md) |
| Locked prediction commit | <https://github.com/Jesstran12/Capstone/commit/a992cd187abf3b94d6b0fc7d7e9da5a278878cf0> (2026-12-05 21:51 −0500) |
| Beyond the base: Morning Book plan and status | [`docs/build-notes/morning-book-plan.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/build-notes/morning-book-plan.md) |
| Morning Book code | [`src/market_data.py`](https://github.com/Jesstran12/Capstone/blob/main/src/market_data.py), [`src/morning_book.py`](https://github.com/Jesstran12/Capstone/blob/main/src/morning_book.py) → `build`, [`src/track_record.py`](https://github.com/Jesstran12/Capstone/blob/main/src/track_record.py) → `replay`, [`src/ai_filings.py`](https://github.com/Jesstran12/Capstone/blob/main/src/ai_filings.py) → `read_8k`, `guard_8k`; tests [`tests/test_morning_book.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_morning_book.py) |
| Locked prediction 2 commit (repair R1) | <https://github.com/Jesstran12/Capstone/commit/9fe62513515abe45ba40bd687812669daf82f82a> (2026-12-05 23:25 −0500) |
| Locked prediction 3 commit (VXUS growth 3% → 4%) | <https://github.com/Jesstran12/Capstone/commit/6e6d3f14cbdc342f70b3199e7b4012772fe65eea> (2026-12-10 04:32 −0500); result <https://github.com/Jesstran12/Capstone/commit/752aae36498c563acf4d7fd1f80e4f9f3221d868> |
| Analyst tools (What-if lab, forward fund returns, pass probability, trade ticket, implied risk premium) | [`src/scenario.py`](https://github.com/Jesstran12/Capstone/blob/main/src/scenario.py) → `run`, `implied_erp`; [`src/fund_forward.py`](https://github.com/Jesstran12/Capstone/blob/main/src/fund_forward.py) → `forward_return`; [`src/portfolio_tools.py`](https://github.com/Jesstran12/Capstone/blob/main/src/portfolio_tools.py) → `pass_probability`, `trade_ticket`; [`app.py`](https://github.com/Jesstran12/Capstone/blob/main/app.py) |
| Archived parts of Projects 1 and 2 | [`archive/`](https://github.com/Jesstran12/Capstone/tree/main/archive) |
| Data cards (each input checked against a second source) | [`docs/evidence/data-cards.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/evidence/data-cards.md); [`tests/test_data_checks.py`](https://github.com/Jesstran12/Capstone/blob/main/tests/test_data_checks.py) |
| Video scripts (rehearsal drafts written before recording; not the transcripts or the timestamp index) | [`docs/videos/video-1-script.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/videos/video-1-script.md), [`docs/videos/video-2-script.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/videos/video-2-script.md), [`docs/videos/video-3-script.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/videos/video-3-script.md) |
| Second AI system (Gemini) reviewing the AI-written tests | [`docs/evidence/second-ai-review-2026-12-10.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/evidence/second-ai-review-2026-12-10.md); record: [`docs/validation-and-ai-use.md`](https://github.com/Jesstran12/Capstone/blob/main/docs/validation-and-ai-use.md) §6c |

## Pre-submission checklist

- [x] The two statements open the README, memo, each video and the launch post (written; say them on camera)
- [x] Locked prediction written AI-off, committed and pushed before the run; result filled in
- [x] Live AI batch (`python src/ai_desk.py`) run and cached; at least one refused or corrected output recorded
- [x] One live AI run on real filings (NVIDIA 8-Ks, morning note), with the challenge recorded (§5)
- [x] NVDA weight in VTI verified (Vanguard's SEC N-PORT filings: 30 Jun for the decision, 30 Sep as cross-check)
- [x] Final two-part recommendation written in the memo
- [x] Cold run from a fresh clone recorded (two automated runs, my own run and a classmate's, §8)
- [x] Videos Unlisted or Public, face on camera, transcripts enabled
- [x] Repair R1 (one NVDA terminal assumption) done, with a second Locked prediction committed before its run; result written
- [x] Repair R2: Vanguard VTI holdings file committed in `data/market/`, `NVDA_IN_VTI` replaced
- [x] App opens on a Start here box with the tabs in story order (Decision first, Morning Book last); opens offline at 2026-09-30; every unskipped test passes
- [x] Track-record table in the memo, with its scope (investment component only) stated
- [x] Any piece still a skeleton is labelled as such in the README, or removed
- [x] Each video's real duration under its limit: 5:31, 9:30, 7:47 (limits 6:00, 10:00, 8:00)
- [x] `docs/videos/timestamps.md`: every FILL IN replaced with the time in the uploaded recording
- [x] `docs/transcript-video-1.txt`, `-2.txt`, `-3.txt` committed, corrected for tickers, names and numbers, and each opens from its manifest link
- [x] No FILL IN left in this manifest (submitted commit, video URLs, titles, durations, access confirmation)
- [ ] Same `.md` files attached on Brightspace
