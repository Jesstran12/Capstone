# Video 1 script: how I built it with AI

**Limit 6:00 (graders stop there). Target about 5:15, about 650 spoken words at 140 a minute.**

> Rehearsal script, written **before** recording. Drafted with Claude Code from my record, my commits and my
> decisions; say it in your own words. It is **not** the transcript: `transcript-video-1.txt` is made from the
> recording after upload, and the real times go in [`timestamps.md`](timestamps.md) §1.

**Before recording:** face on camera; browser tabs open on the GitHub commit history,
[`validation-and-ai-use.md`](../validation-and-ai-use.md) §5, §6 and §6c, `src/ai_desk.py`, and the app's Morning
Book tab.

---

**[0:00 · camera]** *The two statements*

"I used Claude Code, from Anthropic, to write most of this system's code and tests and to draft the documents.
Inside the system, Purdue GenAI Studio reads company filings, and my code checks everything it returns. Google
Gemini reviewed the AI-written tests as a second check. The analysis and the decision are mine. This is education,
not investment advice: a course project on a hypothetical client."

**[0:25 · README top]** *What I set out to build*

"My capstone joins two projects that never talked to each other. Project 1 valued NVIDIA with a full
three-statement model and said don't buy it at $225. Project 2 managed a hypothetical scholarship reserve,
Riverbend, against seven mandate rules, and it held VTI, where NVIDIA is the biggest stock. So the reserve
already owned what my analysis said not to buy."

**[1:00 · GitHub commit history]** *How I worked with the AI*

"I worked with Claude Code, an AI coding agent. I gave it both projects and the capstone requirements and asked
what was missing. Then I set one rule for everything we built: AI can read and propose, but code decides, and I
check before anything counts. Every step is a commit, so the history shows what changed and when."

**[1:30 · `validation-and-ai-use.md` §6, AI-use rows]** *Mistakes I caught*

"Working with AI meant checking it constantly. Its first valuation engine said Amazon was worth twelve dollars,
because it treated 2025's AI spending as permanent. I pushed back, and reinvestment now follows growth. Its first
share counts made Mastercard a 68-billion-dollar company, so we switched to diluted shares, as in Project 1. It
proposed a 6.5% weight for NVIDIA inside VTI; Vanguard's own filing says 6.36%, so the system uses the filing.
And a fresh clone once silently used none of the cached AI answers, because a model name didn't match. I only
found that by running it the way a stranger would. A test now guards it."

**[2:35 · `src/ai_desk.py`, `propose_drivers` and `guard_drivers`]** *The AI inside the system*

"Inside the system, GenAI Studio reads each company's 10-K and proposes growth and margins. That's work my code
can't do: the wording changes every year. But its quotes must appear word for word in the filing, and every
number must come from the filing, or the proposal is refused. In the live batch the guard refused a 40% margin
for Costco against a filed 3.3 to 3.8%, and an investor memo with a number nobody had printed."

**[3:15 · Morning Book tab; `validation-and-ai-use.md` §5]** *The output I challenged*

"My documented case is one the guard did not catch. The December 5 morning note passed, because every number in
it was on the page. I read it line by line against that page. It called rule M3 close to breaking when M3 had 56
points of room. It missed M5, the one only 0.04 points from failing. And it left out the fired NVIDIA CEO
trigger. I rejected it, and the code now refuses any note that skips a fired trigger or the rule with the least
room."

**[4:00 · §6c, Gemini review]** *A second AI checking the first*

"Claude wrote most of the tests, so I had Gemini review them. The two agreed on two weak tests. One of Gemini's
fixes would have failed on correct code, which I only knew because I ran it. I strengthened the tests and planted
a bug to prove the old ones missed it."

**[4:30 · camera]** *How my thinking changed*

"The biggest change in my thinking came from a test I set myself. The system first said: move the reserve to 60%
bills and 40% international stocks. It passed by 0.04 points, but only because VXUS was valued on its past while
VTI was valued forward. So I wrote down, before testing: if VXUS is valued the same way and nothing passes, defer.
AI built the forward valuation, and nothing passed. So I deferred. What I learned: AI let me build far more than I
could alone, but every result I trust came from refusing an output until I could check it. The guard checks
numbers, not conclusions. That part stays my job."

---

**Required elements, for the timestamp index:** statements · how I built it with AI · AI mistakes caught · the
load-bearing AI call and its guard · the AI output I challenged and its disposition · how my thinking changed.
