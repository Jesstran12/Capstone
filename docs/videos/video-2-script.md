# Video 2 script: codebase walkthrough

> Rehearsal script, written before recording. Drafted with Claude Code from the repository; say it in your own words. Each timestamp is followed by what to show, any command to run (right under the timestamp), what to do, and then what to say. It is not the transcript: `transcript-video-2.txt` comes from the recording, and the real times go in [`timestamps.md`](timestamps.md).

*Limit 10:00 · target about 9:00 · graders stop at the limit*

## Set up before recording (Videos 2 and 3)

Run these once in a terminal with a large font, then leave the app running:

```
cd ~/Capstone
source .venv/bin/activate
git status          # should say: nothing to commit, working tree clean
streamlit run app.py   # leave running; the app opens at http://localhost:8501
```

Open a second terminal tab for the commands in the videos:

```
cd ~/Capstone
source .venv/bin/activate
python3 --version   # must be 3.12 or later
clear
```

Then prepare so nothing is slow on camera:

1. Warm up the AI in the second terminal and wait for OK (about 10 seconds when warm):

```
python -c "import sys; sys.path.insert(0,'src'); import ai_triggers as ai; print(ai.call_genai('Reply with the single word OK.', timeout=180))"
```

2. In the app, click through tabs 1 to 7 once, so every tab opens instantly.

3. Set the browser zoom so a whole table fits on screen (about 110%).

In VS Code, `code -g src/integration.py:98` jumps to a line. Type commands by hand.

**The one question:** How does my code turn filings and prices into the decision, and which test aims at the riskiest claim? Stay in the code and the terminal; showing only the app or reading the README does not count.

Open beforehand: the README on GitHub (diagram), output/integration-run.txt, the validation record at §4, VS Code with src/integration.py, src/market_data.py, data/market/vti_holdings_2026-06-30.csv, src/stock_valuation.py, src/fund_forward.py, src/ai_desk.py, tests/test_data_checks.py, tests/test_integration.py, and the second terminal (cleared).

## Script

### [0:00]  The two statements

**Show:** README on GitHub, the AI announcement block at the top

**Do:** Hold on the block.

I used Claude Code, from Anthropic, to write most of this system's code and tests and to draft the documents. Inside the system, Purdue GenAI Studio reads filings, and my code checks everything it returns. Google Gemini reviewed the AI-written tests as a second check. The analysis and the decision are mine. Education, not investment advice.

### [0:20]  Architecture

**Show:** README, the diagram under "How the two components are joined"

**Do:** Trace the arrows with the cursor, left to right.

Three layers, one folder each. corporate is Project 1's NVIDIA engine: a three-statement pro-forma and an FCFF DCF. investment is Project 2's mandate engine: seven rules and the constrained search for the lowest-risk mix that passes them. src is the capstone: the integration layer, a stock desk, the Morning Book and the analyst tools. The data flows one way. Filings and prices become values, values become expected returns, and expected returns go into the mandate search.

### [0:55]  How to reproduce it

**Show:** Terminal, then output/integration-run.txt on GitHub

```
python src/integration.py
```

**Do:** Takes about 1 second. The last lines read: Look-through Base: 39.6% of VTI valued; VTI 12.51% -> -2.03%; 60 / 0 / 0 / 0 / 40 PASS. Then switch to the GitHub tab.

A stranger follows the README: check Python is 3.12 or later, make an environment, install the pinned packages, run one command, python src/integration.py. Everything is cached, so it runs offline and point-in-time: nothing filed or priced after September 30, 2026. You don't even have to run it. The output is committed in output/integration-run.txt, and a test fails if that file goes stale.

### [1:35]  The hand-off

**Show:** VS Code, src/integration.py

```
code -g src/integration.py:98
```

**Do:** Line 98 nvda_handoff, then scroll to line 68 implied_return and line 226 shared_rate_test.

The material input is NVIDIA's value, turned into an expected return: the cost of equity, plus the price closing the gap to value over five years. Two repairs make it consistent. The risk-free rate is the 10-year Treasury the portfolio already holds, 5.26%, not Project 1's 5% convention. The cross-component test caught that 26 basis-point gap. And the terminal value uses the desk's rule: reinvestment equals growth over return on new capital. The base value is now $110.85, against a $225.51 price.

### [2:30]  Point-in-time data

**Show:** VS Code, src/market_data.py, then data/market/vti_holdings_2026-06-30.csv

```
code -g src/market_data.py:59
```

**Do:** Point at NPORT_FILINGS (line 59). Then open the CSV, press Cmd+F, type NVDA, and point at 6.36.

NVIDIA's weight inside VTI comes from data: Vanguard's June 30 holdings report, the latest filed before the as-of date, puts it at 6.36%. The September report was filed in November, after the as-of date, so it's only a cross-check.

### [2:55]  The desk

**Show:** VS Code, src/stock_valuation.py

```
code -g src/stock_valuation.py:255
```

**Do:** Line 255 evaluate, then scroll to line 369 look_through.

The desk values 22 of VTI's largest companies, about 40% of the fund, from SEC filings made by September 30. Free cash flow is revenue times margin after tax, less stock compensation, less the capital needed to grow at each company's own sales-to-capital ratio. Then CAPM, three cases and a reverse DCF. look_through swaps each stock's past return inside VTI for its implied return, weighted by its VTI weight, and reruns Project 2's search. VTI's estimate goes from 12.51% to about minus 2%.

### [3:45]  The decision code

**Show:** VS Code, src/fund_forward.py, then output/integration-run.txt on GitHub

```
code -g src/fund_forward.py:35
```

**Do:** Point at yield + growth. Then on GitHub scroll to "Forward valuation of both equity funds" and point at "no mix passes" and 5.03%.

This is the code the decision rests on. VXUS gets the same forward treatment as VTI: a dividend yield from the data, 2.59%, plus 3% growth, so 5.59%. With both equity funds forward, the search finds no mix that passes the 6.5% objective. The best under the 70% equity cap is 5.03%. That's why the recommendation is defer.

### [4:25]  The load-bearing AI call

**Show:** VS Code, src/ai_desk.py

```
code -g src/ai_desk.py:193
```

**Do:** Line 193 propose_drivers, then scroll up to line 173 guard_drivers.

The AI component: GenAI Studio reads each 10-K's management discussion and proposes growth and a margin. Code checks that every quote appears word for word, that every number is in the filing, and that the values sit inside bounds tied to the filed history. Only an admitted proposal replaces the default. 18 of 22 were admitted.

### [5:05]  Validation

**Show:** VS Code, tests/test_data_checks.py (lines 24 and 47), then the terminal

```
python -m pytest -q tests
```

**Do:** About 20 seconds; keep talking. You should see: 89 passed.

Validation. 89 capstone tests, plus Project 1's 17 and Project 2's 37. They include a valuation worked by hand, point-in-time checks and guards fed invented quotes. Two new ones check the inputs against a second source. My hand-copied Yahoo prices match Nasdaq exactly on September 30. Project 1's hand-typed NVIDIA figures match SEC's data to the dollar.

### [5:40]  A second AI checking the tests

**Show:** VS Code, tests/test_integration.py, then the validation record §6c (planted-bug table)

```
code -g tests/test_integration.py:52
```

**Do:** Point at the pinned values (−7.29, −0.98, 5.54), then at the "4-year horizon" row on GitHub.

Claude wrote most of these tests, so I had Gemini review them too. They agreed on two weak ones. This one only checked that the low case was below the high case. I pinned the values and planted a bug, a four-year horizon instead of five. The old test passed it and the new one fails.

### [6:15]  The changed-input test on the highest-risk claim

**Show:** Terminal, then docs/vxus-growth-prediction.txt on GitHub

```
git log -1 --format='%h %ad %s' 6e6d3f1
python scripts/vxus_growth_run.py
python scripts/vxus_growth_run.py 0.04
```

**Do:** Run them one at a time. The first shows the prediction committed at 04:32, before the result (04:36). Before: VXUS 5.59%, no mix passes, best 5.03%. After: VXUS 6.59%, no mix passes, best 5.73%.

The highest-risk claim is that no mix passes on forward estimates, because it rests on a judged 3% growth for VXUS. So that's where I put a Locked Changed-Input Record. I wrote the prediction with AI off and committed and pushed it before running anything: VXUS growth from 3% to 4%. I predicted VXUS would go to about 6.59%, the best mix to about 5.73%, the held mix to about 3%, and still no mix would pass. All four matched, and the decision held. VXUS alone clears 6.5%, but the 70% equity cap stops any mix from getting there, so the defer does not rest on the 3%.

### [7:20]  The earlier Locked records

**Show:** The validation record §4 on GitHub, records 1 and 2

**Do:** Scroll through the two "Actual output" rows.

Two earlier records tested the valuation. Cutting return on new capital from 20% to 10% lowered NVIDIA's desk value 10.9%, as I predicted, but VTI moved for a different reason than I gave. That gap became repair R1, with its own Locked prediction: value fell 8%, and VTI moved only 0.09 points, because NVIDIA is 6.36% of the fund.

### [8:05]  One failure mode

**Show:** Camera

The main failure mode: the guards check facts, not judgment. 12 of the 18 admitted proposals cite quotes that never discuss the margin they propose, and the guard admitted a morning note that misread the page. The app flags both, but an analyst still has to judge them.

## Notes for this video

- You must be able to explain look_through and forward_return without the script. Rehearse those two most.
- If pytest shows 88 passed and 1 error, Streamlit is missing from the environment; run pip install -r requirements.txt before recording.

## Timestamp index targets (replace with the real times after upload)

- The two statements: 0:00
- Architecture and data flow: 0:20
- How to reproduce: 0:55
- Key files and functions, financial logic: 1:35 to 4:25
- Tests: 5:05
- The changed-input test on the highest-risk claim: 6:15
- One failure mode: 8:05
