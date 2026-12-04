# The stock I said not to buy was already in the portfolio

> **AI announcement.** I used Claude Code (Anthropic) to write most of the code and to draft this post.
> Inside the system, Purdue GenAI Studio reads NVIDIA's earnings releases, and code checks every number
> it returns. The analysis and the decision are mine.
>
> **Education, not investment advice.** This is a course project on a hypothetical client.

_Draft, about 800 words. Rewrite in your own voice before publishing._

This semester I built two financial models that never spoke to each other. For my capstone I joined
them, and the first thing they did together was disagree.

## Two projects, two answers

The first was a corporate-finance model of NVIDIA. I built a five-year pro-forma from the 10-Ks and
10-Qs: revenue, margins, working capital and a balance sheet that has to balance every year, or the
model refuses to give an answer. A free-cash-flow DCF on top of it gave about $124 a share in the base
case and $80 to $187 across a low and a high case. NVIDIA closed at $225.51 on the valuation date. The
price sat above my most optimistic case. A reverse DCF said the market was paying for about 24 points
a year more revenue growth than the filings support. My call: do not initiate; keep it on watch.

The second was an investment-management app for a hypothetical scholarship reserve: $5 million, a 4%
payout, a written mandate with seven rules, and five ETFs. The app searches thousands of mixes for the
lowest-risk one that passes every rule, then stress-tests the answer. It landed on 65% Treasury bills,
20% US stocks (VTI) and 15% international stocks (VXUS). Because the answer moved a lot when I changed
the estimation window, I recommended a twelve-month pilot rather than adoption.

Each project was internally consistent. Each had tests. Neither knew the other existed.

## The contradiction

VTI holds the whole US stock market, and NVIDIA is one of its largest holdings. At about 6.5% of the fund,
the reserve's 20% in VTI meant it already held about 1.3% of its money in the stock my other model said
not to buy.

On its own that is small. If NVIDIA fell to my low-case value, the reserve would lose under 1%, well
inside its 10% loss limit. The real problem was not the position. It was the return estimate.

My portfolio app estimated each fund's return from five years of its own history. Over those 58 months
NVIDIA returned about 52% a year. At a 6.5% weight, that one stock supplied roughly 3.4 of VTI's 12.5
points of estimated return. The optimizer was being told, in effect, that NVIDIA would keep compounding
at 52% a year forever, while my valuation model said the price had already run past the best case.

## Joining them

The integration is one function. It takes my DCF value for NVIDIA under each case, turns it into an
expected annual return (the cost of equity, plus the price drifting to my value over five years), and
swaps that in for NVIDIA's history inside VTI's estimate. Then the portfolio search runs again.

Under every case, low, base or high, VTI's estimate drops to about 9%, and the lowest-risk mix that still
passes the mandate moves all of its equity from VTI to VXUS. It still passes all seven rules. Volatility
rises a little, from 5.3% to 6.2%.

That is a real change to a real decision, and it came from neither project alone.

## The other test that failed

I also checked whether the two models agreed on their shared inputs. They didn't. My valuation used a
5.00% risk-free rate, a course convention. My portfolio app had the actual 10-year Treasury yield from
FRED, as known at the end of September: 5.26%. At the correct rate, NVIDIA's value drops from $124 to
$120. My call doesn't change, but a system that uses two different risk-free rates is not ready to be
trusted, and the test says so.

## Where AI fits

I used AI heavily to write the code, and I've recorded every material use. Inside the system there is
one AI call: it reads NVIDIA's quarterly earnings release and pulls out the numbers my reversal triggers
need, such as Data Center revenue against the prior quarter and next quarter's gross-margin guidance.
Release wording changes every quarter, which is why a fixed parser struggles here.

The model never decides anything. A guard rejects its answer if any number doesn't appear in the
release, if a quote isn't verbatim, or if a unit looks converted. Only then does ordinary code compare
the numbers and decide whether a trigger fires. _(Add your documented case where the model got something
wrong and the guard, or you, caught it.)_

## What it can't tell you

It can't tell you that international stocks will beat US stocks. The move to VXUS comes from removing one
stock's extraordinary past from an average, not from any view about the rest of the world. The result
also depends on NVIDIA's weight inside VTI, which I held constant. At 3% the system keeps some VTI.

My recommendation to the committee: _(your final two-part call: the action with its conditions, and
approve / revise / defer / reject for the system)_.

The lesson I'll keep: two correct models can still add up to a wrong decision if nobody checks what
they assume about each other.

_Code and documents: github.com/Jesstran12/Capstone_
