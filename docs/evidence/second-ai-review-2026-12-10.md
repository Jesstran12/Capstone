# Second AI system: review of the AI-written tests (2026-12-10)

Raw record for `docs/validation-and-ai-use.md` §6c. The same task went to two independent systems. Claude's
answer was written and saved before Gemini's was read.

**Task (same prompt to both):** "You are reviewing Python tests written by another AI for a finance project.
Below is tests/test_integration.py. List the three weakest tests: ones that could still pass if the code they
test were wrong. For each, give (a) the test name, (b) one concrete bug in the code that the test would miss,
and (c) the assertion that would catch it. Be specific and keep it under 300 words." followed by the file as of
commit `4f0c3cd`.

## System 1: Claude Code (Anthropic, Claude Opus 5.5), written first

1. `test_implied_return_rises_with_value`: only checks low < base < high. A wrong formula that still rises with
   value (wrong horizon, or no ke term) passes. Fix: pin each case's implied return (−7.29%, −0.98%, +5.54%).
2. `test_handoff_is_material_it_changes_the_portfolio`: passes if any run's weights differ from any other, so a
   hand-off that moves VTI the wrong way, or by the wrong amount, still passes. Fix: assert the Project 1 case
   runs are exactly 60 / 0 / 0 / 0 / 40.
3. `test_contradiction_is_detected_and_measured`: only signs and "inside the limit". A look-through of 12.7%
   instead of 1.27%, or a shock on the wrong weight, passes. Fix: pin 1.27% and −0.87%.
Also weak: `test_nvda_history_uses_project2_months_and_no_later_data` checks only the last date, not the
window's start or its 58 months.

## System 2: Google Gemini (gemini.google.com, signed out, "Auto" mode; the model version is not shown)

Verbatim output:

1. test_implied_return_rises_with_value
(a) Test name: test_implied_return_rises_with_value
(b) Concrete bug missed: implied_return uses the wrong horizon exponent (e.g., 1/n years instead of 1/5 years) or omits ke (cost of equity), yet still increases monotonically across the three valuation cases (r[0] < r[1] < r[2]).
(c) Catching assertion: Compare c["implied_return"] against the exact formula using H["price"] and the horizon N (e.g., assert abs(H["cases"][1]["implied_return"] - (ke + (H["cases"][1]["value"] / H["price"]) ** (1 / N) - 1)) < 1e-12).

2. test_nvda_history_uses_project2_months_and_no_later_data
(a) Test name: test_nvda_history_uses_project2_months_and_no_later_data
(b) Concrete bug missed: nvda_historical_return ignores est["months"] and returns a hardcoded or truncated series ending on "2026-06-30", or drops/misaligns months within est["months"].
(c) Catching assertion: Assert exact alignment with the input window and return series, such as assert last == est["months"][-1] and verify the returned series length/values match est["months"].

3. test_handoff_is_material_it_changes_the_portfolio
(a) Test name: test_handoff_is_material_it_changes_the_portfolio
(b) Concrete bug missed: The hand-off applies the P1 view with the wrong sign (increasing VTI weight when NVDA's view is negative, or moving an unrelated asset class) so weights change (len(weights) > 1) but in the wrong direction.
(c) Catching assertion: Assert the specific direction/delta on the relevant run—for example, when the P1 view lowers NVDA/VTI return expectations, assert that the updated VTI weight decreases relative to base["weights"].
