# I valued the top of the stock market one company at a time. None of them cleared their price.

> **AI announcement.** I built this with Claude Code (Anthropic), which wrote most of the code and drafted this post with me. Inside the system, Purdue GenAI Studio reads company filings and proposes inputs, and my code checks everything it says before using it. The analysis and the decision are mine.
>
> **Education, not investment advice.** This is a course project on a hypothetical client, not a recommendation to buy or sell anything.

_Draft, about 800 words. Rewrite in your own voice before publishing._

This semester I built two models that never spoke to each other. One valued a single company, NVIDIA,
in depth. The other managed a hypothetical $5 million scholarship reserve: five ETFs, a written mandate
with seven rules, and a search for the lowest-risk mix that passes all of them. For my capstone I made
them talk, and the conversation went somewhere I didn't expect.

## One stock, then twenty-two

My NVIDIA model said the stock was worth about $111 against a price of $225. The reserve held 20% in VTI,
the total US stock market fund, where NVIDIA is the largest holding. So the reserve already owned the
stock my other model said not to buy. Worse, the portfolio estimated each fund's return from its past five
years, when NVIDIA returned about 52% a year and supplied about 3.3 of VTI's 12.5 points of estimated
return. Was NVIDIA special, or was the whole top of the index like this? I built a stock desk to find out.

## The desk

The desk runs my NVIDIA method (free-cash-flow DCF, low, base and high cases, an implied return) on the
largest US companies I could source cleanly, point-in-time: only filings, prices and Treasury yields known
on September 30, 2026. On their own filed history, every one of the 22 stocks it could value, about 40% of
VTI, was worth less than its price. With the AI drivers the guard admitted, only ExxonMobil, Procter &
Gamble, UnitedHealth and Netflix offered a positive expected return.

Fed back into the portfolio, those values cut VTI's estimated return from 12.5% to about −2%. The
optimizer moved the reserve's equity to international stocks, 60% Treasury bills and 40% VXUS, and still
passed every rule, but only because VXUS was still valued on its past. Valued forward the same way, a
2.59% dividend yield plus 3% growth, VXUS returns 5.59%, and no mix of the five funds reaches the 6.5%
objective.

## Where AI does real work

For each company, a model on Purdue's GenAI Studio reads the latest 10-K and proposes a growth path and a
margin; an admitted proposal moves the value, the expected return and the portfolio. Later the AI learned
to fetch for itself: it pulls a company's latest earnings release from SEC EDGAR and reads it, and it
turns a question like "what if the Fed raises rates 1%?" into model inputs that run through NVIDIA's WACC
and pro-forma. The model never gets the last word. Every quote must appear word for word in the filing,
every number must come from its source, and every input must sit inside stated limits, or code refuses it.

Guards check numbers, not conclusions. A 5 December morning note passed the guard with only printed
numbers, yet called M3 "close to wrong" with 56 points of room, and missed both M5, 0.04 points from
failing, and a fired CEO trigger. I rejected it, and a code check now refuses any note that skips a fired
trigger or the rule with the least room.

## Mistakes worth sharing

The desk's first version said Amazon was worth $12 a share, because it treated 2025's AI spending as a
permanent share of revenue. Reinvestment now follows growth, and Amazon came out near $46. The first share
counts made Mastercard a $68 billion company until I switched to diluted shares. Each correction is
logged, because a system that hides its corrections can't be trusted with a decision.

## What it can't tell you

It can't tell you what VXUS or the bond funds will earn; both rest on judgments I've labelled. It can't
see past each company's filings, and its event sizes, such as what a recession does to margins, are
judgments shown for anyone to change.

My recommendation to the committee: defer. Hold Project 2's weights, BIL 65 / IEF 0 / LQD 0 / VTI 20 / VXUS 15,
and ask the committee whether the 6.5% objective is still achievable. The system's earlier answer, BIL 60 / VXUS
40, passed M5 by only 0.04 points, in only 51% of 300 resampled histories, and only because VXUS was valued on its
past 10.75%. Valued forward like VTI, no mix of the five funds passes. The system: defer. I set this condition
before the test, and the system did what it should: it gathered the data, ran the analysis and showed that the
earlier answer rested on one fund's past returns. The decision stays with me and the committee.

The lesson I'll keep: the most useful thing a model did all semester was disagree with another model,
and the most useful thing I did was build something that made the disagreement visible.

_Code and documents: github.com/Jesstran12/Capstone_
