# I valued the top of the stock market one company at a time. None of them cleared their price.

> **AI announcement.** I used Claude Code (Anthropic) to write most of the code and to draft this post.
> Inside the system, Purdue GenAI Studio reads each company's 10-K and proposes valuation drivers, writes
> investor-style memos and reads earnings releases; code checks every output and makes every decision.
> The analysis and the decision are mine.
>
> **Education, not investment advice.** This is a course project on a hypothetical client.

_Draft, about 800 words. Rewrite in your own voice before publishing._

This semester I built two models that never spoke to each other. One valued a single company, NVIDIA,
in depth. The other managed a hypothetical $5 million scholarship reserve: five ETFs, a written mandate
with seven rules, and a search for the lowest-risk mix that passes all of them. For my capstone I made
them talk, and the conversation went somewhere I didn't expect.

## One stock, then twenty-one

My NVIDIA model said the stock was worth about $124 against a price of $225. My portfolio model held
20% of the reserve in VTI, the total US stock market fund, where NVIDIA is the largest holding. So the
reserve already owned the stock my other model said not to buy.

The bigger problem was the return estimate. The portfolio app estimated each fund's return from its
own past five years. Over that window NVIDIA returned about 52% a year, and at roughly 6.4% of VTI it
supplied about 3.3 of VTI's 12.5 points of estimated return. The optimizer was being told that one
company would keep compounding at 52% a year.

That raised an obvious question: is NVIDIA a special case, or is the whole top of the index like this?
So I built a stock desk.

## The desk

The desk takes the method from my NVIDIA project (free-cash-flow DCF, low, base and high cases, a
reverse DCF, an implied return) and runs it on the 24 largest US companies I could source cleanly. Every
input is point-in-time: only SEC filings submitted by September 30, 2026, prices to that date, and the
10-year Treasury yield as it was known that day. Banks don't fit a cash-flow DCF, and Visa's filings
don't give a total share count, so the desk says so and leaves them out rather than guessing.

The result surprised me. On their own filed history, every one of the 22 stocks it could value, about
40% of VTI, was worth less than its price on its own filed history. With the AI drivers the guard admitted,
only ExxonMobil, Procter & Gamble, UnitedHealth and Netflix still offered a positive expected return.

When I fed those valuations back into the portfolio in place of past returns, VTI's estimated return
fell from 12.5% to about −2%. The optimizer moved all of the reserve's equity to international stocks:
60% Treasury bills, 40% VXUS. It still passed every mandate rule, but only because VXUS was still valued on
its past returns. Valued forward the same way, a 2.59% dividend yield plus 3% growth, VXUS returns 5.59%, and
no mix of the five funds reaches the 6.5% objective.

## Where AI does real work

A DCF built on history alone is harsh on companies whose prices depend on what comes next. That's where
the AI comes in. For each company, a model on Purdue's GenAI Studio reads the management discussion in
the latest 10-K and proposes a five-year growth path and a margin. If its proposal is admitted, it
replaces the history-only default, and that moves the value, the expected return and the portfolio.

The model never gets the last word. Before anything is used, code checks it:

- every quote it cites must appear word for word in the filing;
- every number in its reasoning must appear in the filing or the filed figures;
- growth and margins must stay inside bounds tied to the company's own history.

The same rule covers the other AI tasks. The desk revives the Warren Buffett, Michael Burry and Cathie
Wood memos I wrote in earlier labs, but code computes each investor's checks and decision; the model only
writes the prose, and any number it didn't get from code gets the memo rejected.

The 5 December morning note passed with only printed numbers while missing the fired CEO trigger and M5.
Two conclusions are false, and the fact a committee member most needs is missing. It calls M2 and M3 "close
to wrong." M3 has the most room of any rule: the reserve is 60.00% against a 4.0% minimum, so 56.00 points.
The rule that actually is close to wrong is M5: the return estimate is 6.54% against the 6.5% objective, 0.04
points of room. The guard admitted it. Every number in the note (0.00, 60.00, the FOMC dates) appears on the
printed page, and it has no buy/sell wording. The guard checks numbers, not conclusions. A code check added
on 6 December now refuses it, but other judgment gaps may remain.

## Mistakes worth sharing

The desk's first version said Amazon was worth $12 a share. It had treated 2025's enormous AI capital
spending as a permanent share of revenue, even as growth faded. I rebuilt reinvestment to follow growth,
as standard valuation practice does, and Amazon came out at about $46. It was still well below its
price, but no longer absurd.

The first share counts were wrong too. SEC data reports some companies' share classes separately, which
made Mastercard look like a $68 billion company. Switching to diluted share counts fixed it. Each of these
is logged, because a system that hides its corrections can't be trusted with a decision.

## What it can't tell you

It can't tell you international stocks will beat US stocks. The move to VXUS happens partly because I
valued VTI's biggest holdings while still taking VXUS's past as its future. It can't see beyond each
company's filings until the AI proposals have run and passed the guard. And the result leans on
judgments I've labelled as judgments, such as how much of VTI each company makes up.

My recommendation to the committee: defer. Hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15,
and ask the committee whether the 6.5% objective is still achievable. The system's earlier answer, BIL 60 / VXUS
40, passed M5 by only 0.04 points, in only 51% of 300 resampled histories, and only because VXUS was valued on its
past 10.75%. Valued forward like VTI, no mix of the five funds passes. The system: defer. I set this condition
before the test, and the system did what it should: it gathered the data, ran the analysis and showed that the
earlier answer rested on one fund's past returns. The decision stays with me and the committee.

The lesson I'll keep: the most useful thing a model did all semester was disagree with another model,
and the most useful thing I did was build something that made the disagreement visible.

_Code and documents: github.com/Jesstran12/Capstone_
