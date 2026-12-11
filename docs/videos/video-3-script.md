# Video 3 script: committee presentation

> Rehearsal script, written before recording. Drafted with Claude Code from the repository; say it in your own words. Each timestamp is followed by what to show, any command to run (right under the timestamp), what to do, and then what to say. It is not the transcript: `transcript-video-3.txt` comes from the recording, and the real times go in [`timestamps.md`](timestamps.md).

*Limit 8:00 · target about 7:00 · opens with the system running live*

Set up as in [`video-2-script.md`](video-2-script.md) ("Set up before recording"), including the AI warm-up.

**The one question:** What should Riverbend do, why, and what would change it? Lead with the decision, not the build. Opens with the system running live.

Open beforehand: the app on tab 1 · Decision with the "Start here" box showing (AI warmed up), and the memo's [§4 Risks and triggers](https://github.com/Jesstran12/Capstone/blob/main/docs/decision-memo.md#4-risks-and-triggers) on GitHub.

## Script

### [0:00]  The two statements, over the running system

**Show:** The app running live, tab 1 · Decision, the "Start here" box

**Do:** Hold on the box.

This is my system running live. I used Claude Code to build it, Purdue GenAI Studio reads filings inside it, and Gemini reviewed the tests. My code checks every AI output. The analysis and the decision are mine. This is education, not investment advice: a course project on a hypothetical client.

### [0:20]  The two decisions and the recommendation

**Show:** Tab 1 · Decision, the headline numbers

**Do:** Point at Defer, 5.03%, 51% and the system rating.

I'm asking the committee for two decisions: what Riverbend should hold, and whether this system is fit to support that decision. On both, my recommendation is defer. Hold Project 2's weights: 65% Treasury bills, 20% VTI, 15% VXUS. No direct NVIDIA position. And ask whether the 6.5% objective is still achievable, because on forward estimates no mix of our five funds reaches it.

### [1:00]  Evidence: the stocks

**Show:** Tab 3 · Stock Desk (AI-Assisted), the stock table

**Do:** Scroll slowly down the table; point at UNH, the one stock above its price.

Here's why. The desk values 22 of the largest US companies in VTI, about 40% of the fund, from their filings. On their own filed history, every one is worth less than its price. With the growth and margins the AI proposed and the guard admitted, only ExxonMobil, Procter & Gamble, UnitedHealth and Netflix offer a positive expected return.

### [1:40]  Evidence: the portfolio

**Show:** Tab 3, the look-through table, then tab 1

**Do:** Point at VTI 12.51% → −2.03%. Click tab 1 and point at "Best mix, forward estimates 5.03%".

Feed those values into the portfolio and VTI's expected return falls from 12.51% to about minus 2%. The search then picks 60% bills and 40% VXUS, and it passes, but by 0.04 points, in only 51% of resampled histories, and only because VXUS was still valued on its past 10.75%. Valued the same way as VTI, VXUS returns 5.59%, and no mix passes. The best reaches 5.03%. I set that test before I saw the result, and I checked that it isn't fragile: at 4% growth for VXUS instead of 3%, still no mix passes.

### [2:45]  NVIDIA, and what the system caught

**Show:** Tab 2 · Integrated Analysis: NVDA → Riverbend

**Do:** Point at $111 vs $225.51, then at the 1.27% look-through.

NVIDIA is the reserve's largest single exposure through VTI. My Project 1 model, at the portfolio's Treasury rate, values it at $111 against $225.51. The call stands: don't initiate. Joining the projects caught three things. The reserve already held the stock my analysis says not to buy, 1.27% of it through VTI. My two projects used risk-free rates 26 basis points apart. And Project 1's terminal value implied a 118% return on new capital. All three are fixed, and none changes the call.

### [3:45]  Assumptions and scenarios

**Show:** Tab 6 · Projection, then tab 5 · What-If Lab & Event Lab

**Do:** In tab 5: "Or pick a preset" → Fed raises rates 100bp → click Run with these inputs. Point at 2.85% → 3.41%.

Over five years on forward estimates, the $5 million reserve ends near $4.67 million after its payouts, against $5.59 million on the objective path. A 100 basis-point rate rise lifts Riverbend's return from 2.85% to 3.41%, because most of it sits in bills. A recession takes it to 2.27%. No event I tested reaches 6.5%.

### [4:25]  Risks and triggers

**Show:** The memo on GitHub, §4 Risks and triggers

**Do:** Point at the "30% equity fall" row.

The main risk in holding these weights: a 30% fall in equities would cost the reserve 10.5%, just past our 10% loss limit. If the committee holds that limit as a hard line, I'd cut equity to 30%: 70% bills, 15% VTI, 15% VXUS. The same fall then costs 9%, and on forward estimates the return actually rises, from 2.85% to 3.14%, because VTI's forward estimate is negative. If the portfolio loses more than 10% over twelve months, we stop and move to bills.

### [5:10]  A trigger that has fired

**Show:** Tab 7 · Morning Book, the trigger board

**Do:** Point at the fired NVIDIA CEO trigger.

Since the as-of date one trigger has fired. NVIDIA's CEO resigned on November 12 and was reinstated on November 23. Code read that from SEC filings, and the action is a committee review of Project 1's low case before the next decision.

### [5:35]  What the system cannot establish

**Show:** Camera

What the system can't establish: what VXUS will earn, because its growth rate is a judgment; what the bond funds will earn, because they're still estimated from past returns; and the AI's judgment, because 12 of the 18 admitted proposals cite quotes that never discuss the margin they propose. The system moves back to revise once you answer the objective question, the bond funds are valued forward, and the VXUS growth rate is sourced.

### [6:15]  Committee ask

**Show:** Camera

So my ask. First, defer the action: hold Project 2's weights, and decide whether to lower the objective, widen the menu, or accept a target the forward estimates say is unlikely. Second, rule the system defer until those three conditions are met. Third, tell me whether 10% is a line never to be crossed. If it is, approve cutting equity to 30%. Thank you.

## Notes for this video

- If the AI is slow on camera, let the fallback banner show and say: "GenAI Studio is slow right now, so the system shows the code's results without the AI reading. That fallback is part of the design."
- Practise one answer without the script: "Why not just adopt 60/40?" (It passed by 0.04 points, in 51% of resampled histories, and only on VXUS's past.)

## Timestamp index targets (replace with the real times after upload)

- System running live, the two statements: 0:00
- The decision and recommendation, with the range: 0:20
- Evidence: 1:00
- Assumptions and scenarios: 3:45
- Risks and triggers: 4:25
- What the system cannot establish: 5:35
- Committee ask: 6:15
