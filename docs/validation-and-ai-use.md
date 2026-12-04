# Validation and AI use: Capstone

> **AI announcement.** I used Claude Code (Anthropic) to write most of the code, the tests and the first
> drafts of these documents. Inside the system, Purdue GenAI Studio reads NVIDIA's earnings releases
> (`ai_triggers.py`, `extract_trigger_facts`). The analysis and the decision are mine.
>
> **Education, not investment advice.** A FIN 43900 capstone on a hypothetical client.

Written for a reader who wants to challenge the system. Reproduce with `python integration.py` and
`python -m pytest -q tests` from the repository root.

## 1. Claims most likely to reverse the decision

| # | Claim | Test | Result | Action |
|---|---|---|---|---|
| 1 | The hand-off is material | `test_handoff_is_material_it_changes_the_portfolio` | Passes: VTI 20 → 0 under every P1 case | The action changes |
| 2 | The move depends on the NVDA weight in VTI | Weight sensitivity: 0%, 3%, 6.5%, 10% | 0% no change; 3% → 60/0/0/15/25; 6.5% and 10% → 60/0/0/0/40 | Condition on the action: verify the weight |
| 3 | The integrated base reproduces Project 2 | `test_history_run_reproduces_project2_as_submitted` | 65/0/0/20/15, PASS | The hand-off adds, it does not alter P2 |
| 4 | Project 1's numbers cross unchanged | `test_handoff_carries_project1_numbers_unchanged` | $80.31 / $123.93 / $186.63 at $225.51 | |
| 5 | No data after the as-of date | `test_nvda_history_uses_project2_months_and_no_later_data`; `test_shared_rate_is_point_in_time_and_flags_the_gap` | Last NVDA close 2026-09-23; DGS10 value 2026-09-29 | |
| 6 | The AI's numbers are in the source | Guard tests (5) | Rejects invented numbers, invented quotes, unit conversions, unparseable output | Triggers only from admissible output |

## 2. Known answers and reused suites

| Check | Expected | Got |
|---|---|---|
| Project 1 suite (`project1-nvda/tests`) | 17 pass | 17 pass |
| Project 2 suite (`project2-portfolio/tests`) | 37 pass | 37 pass |
| Capstone suite (`tests/`) | 15 pass | 15 pass |
| Implied return at value = price | ke exactly | ke |
| Implied return at value = half the price, 5 years | ke + 0.5^(1/5) − 1 | match |
| VTI swap, w = 10%, view 0%, history 50% | VTI − 5.00 points, other funds unchanged | match |
| VTI′ at the low case, by hand: 12.51 + 0.065 × (−5.66 − 52.26) | 8.74% | 8.74% |

## 3. Cross-component tests

**Test A, contradiction.** Project 1: "Do not initiate at this price; keep on watch." Project 2's
portfolio holds VTI 20% × 6.5% = 1.30% of the reserve in NVDA. If NVDA fell to the low-case value
($80.31, −64.4%), the reserve would lose 0.84%. With the low case as VTI's NVDA view, the mandate
verdict is PASS at 60/0/0/0/40. Result: contradiction found; it moves the allocation, not the
mandate verdict.

**Test B, failure of a shared input.** Project 1 discounts at a 5.00% risk-free rate (course
convention). Project 2 holds DGS10; the value known at the September close is 5.26% (2026-09-29, the
one-day-lag rule from Project 2's signal). Gap 26 bp against a 25 bp tolerance: **fails**. Moving P1's
cost of equity by the gap lowers NVDA's base value from $123.93 to $120.43; the NVDA action does not
change. Fix planned: P1 reads its risk-free rate from P2's DGS10 file.

## 4. Locked Changed-Input Record

> **Note from the build session, not part of the record.** The prediction must be written by the student
> with AI off, committed and pushed before the run. No AI session has run the changed value. Suggested
> inputs (pick one): `NVDA_IN_VTI` in `integration.py` (6.5% → a new value with no published output, e.g. 2%),
> or `HORIZON_YEARS` (5 → 10). Values already published above: weights 0%, 3%, 6.5%, 10%.

| Field | Entry |
|---|---|
| Input changed | _(student)_ |
| Old value (units) | _(student)_ |
| New value (units) | _(student)_ |
| Expected direction of the output (AI off) | _(student)_ |
| Expected decision effect (AI off) | _(student)_ |
| Prediction commit (link and time) | _(commit and push this table before running anything)_ |
| Actual output, before → after | _(paste `python integration.py` output, both runs)_ |
| Decision changes? | _(student)_ |
| Why it matched, or not | _(student)_ |

## 5. The AI component

| | |
|---|---|
| File and function | `ai_triggers.py` → `extract_trigger_facts` (the call), `guard` (the check), `evaluate_triggers` (the decision, in code) |
| Route | Purdue GenAI Studio, OpenAI-compatible `chat/completions`, model `llama3.1:latest`, temperature 0 |
| Work code cannot do | Read a free-text earnings release whose wording and layout change each quarter and locate Data Center revenue, the prior quarter, gross margin and next-quarter guidance |
| Guard | Every field present; numbers in a plausible range; every number written in the release; every quote verbatim in the release; Data Center ≤ total revenue. Any failure refuses the whole extraction |
| What the model never does | Decide a trigger. `evaluate_triggers` compares the admitted numbers |
| Fallback | Manual protocol: `run_manual` writes the exact prompt; the pasted output goes through the same guard |

### Documented challenge or correction

_(student: from a live run on a real release. Record the exact prompt, the raw output, which guard
check failed or which number you corrected by reading the release yourself, and what changed.)_

| Field | Entry |
|---|---|
| Date, model, route (API or manual) | |
| Release used (source link) | |
| Raw output (or file) | |
| What was wrong or challenged | |
| How it was found (guard message or your own check) | |
| Correction and resulting trigger status | |

## 6. Named AI uses in building the system

| Tool and model | Date | Task | Disposition | Independent check |
|---|---|---|---|---|
| Claude Code, Claude Opus 5.5 | 2026-12-03 | Wrote `integration.py`, `ai_triggers.py`, `app.py`, the capstone tests and drafts of these documents | Accepted after the checks; recommendation and system rating left to the student | Both reused suites pass unchanged; known answers in §2; app renders in a headless test |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | Proposed a constant 6.5% NVDA weight in VTI | **Qualified:** kept as a labelled judgment; the sensitivity shows the action depends on it | Weight sweep in §1; to be verified against Vanguard's holdings file |
| Claude Code, Claude Opus 5.5 | 2026-12-03 | Moved the hardcoded SEC contact email to `SEC_USER_AGENT` and rewrote git history | Accepted | `git grep` over all commits finds no email |
| Claude Code, Claude Fable 5.1 and 5.2 | 2026-09 to 2026-11 | Project 1 and Project 2 | As recorded in each project's own `docs/validation-and-ai-use.md` | Same |

## 7. Limitations and what each does

| Limitation | Effect |
|---|---|
| Constant NVDA weight in VTI | Condition on the action; trigger "verified weight below about 1%" |
| Implied-return conversion is a convention | Three cases bracket it; all three give the same weights at 6.5% |
| VTI/VXUS split was already unstable in Project 2 | The memo states the result as "less VTI" with a range, not a point |
| Two risk-free rates | Test B fails; system rated "revise" until one source is used |
| AI component not yet run live on a real release | System rated "revise"; triggers "not known" until then |

## 8. Cold run

_(student or partner: fresh clone, README commands only. Record command, first failure, elapsed time, where the result is, fix.)_

| Field | Entry |
|---|---|
| Command | |
| First failure | |
| Elapsed time | |
| Where the result is | |
| Fix pushed, or clean | |
