# Data cards: Capstone

One card for each material input to the decision. The capstone also reuses Project 2's cards
(`investment/docs/data-cards.md`: fund prices, DGS10, the inflation assumption), which still apply. Each card
here ends with **Check against the source**: how the values were compared with a second source, and where
that check runs. Every input is a dated snapshot committed to the repository, so the app and tests run offline
and give the same numbers each time. Education, not investment advice. No personal data, keys or credentials.

## 1. ETF monthly adjusted closes: `investment/prices.csv`

| Field | Entry |
|---|---|
| Source and link | Yahoo Finance, Historical Data → Monthly, Adj Close (<https://finance.yahoo.com/quote/VTI/history/>, and the same page for BIL, IEF, LQD, VXUS). Copied by hand on 2026-10-22 for Project 2 |
| What it measures | Month-end adjusted close per share; Adj Close adds back distributions, so the ratio of two values is a total return |
| Units | US dollars per share, adjusted; one row per month, labelled with the first day of the month |
| As-of boundary | 2026-09-30; the 2026-10 row is a partial month and is excluded |
| Revisions | Yahoo restates past Adj Close after each distribution, so a fresh download differs in level but not in returns |
| Used for | Every fund's history estimate (Project 2's search); the total-return half of each equity fund's dividend yield (`fund_forward.dividend_yield`) |
| Check against the source | Compared by code with a second vendor, Nasdaq's daily closes (card 2), in `tests/test_data_checks.py::test_hand_copied_etf_prices_match_nasdaq`. On 2026-09-30 the hand-copied values equal Nasdaq's closes exactly (VTI 374.24, VXUS 84.96). Over 24 month-to-month returns, the two agree to within 0.05 points in every month without a distribution; in the 8 quarterly distribution months Yahoo's return is higher by the distribution (VTI 0.25 to 0.33 points, VXUS 0.10 to 1.85), as Adj Close should be. BIL, IEF and LQD have no second source in the repository and stay checked only as Project 2 records |
| Licensing | Personal, non-commercial use under Yahoo's terms; course project |

## 2. ETF daily closes: `data/market/etf_close_VTI.json`, `etf_close_VXUS.json`

| Field | Entry |
|---|---|
| Source and link | Nasdaq historical quotes API, fetched by `market_data.py` (the URL is stored in each file's `source` field) |
| What it measures | Daily closing price, not adjusted for distributions |
| Units | US dollars per share; 2024-09-03 to 2026-09-30 |
| As-of boundary | 2026-09-30 |
| Used for | The price-return half of each equity fund's trailing dividend yield: VXUS 2.59%, so VXUS's forward return 2.59% + 3% growth = 5.59% |
| Check against the source | The same test as card 1, in the other direction. Not yet checked: the derived 2.59% yield against Vanguard's published trailing 12-month yield for VXUS. A higher published yield would raise VXUS's forward return one for one, so this check bears directly on whether a mix passes M5 |
| Licensing | Personal, educational use under Nasdaq's terms |

## 3. NVIDIA's financial statements (Project 1): `corporate/nvda_proforma.py`, `corporate/engine.py`

| Field | Entry |
|---|---|
| Source and link | NVIDIA Forms 10-K FY2024 to FY2026 and 10-Q Q1 to Q2 FY2027, SEC EDGAR (<https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001045810>); typed by hand in Project 1 |
| Units | US$ millions; fiscal year ending late January |
| As-of boundary | Filed to 2026-08-26 |
| Used for | Project 1's pro-forma and DCF, NVIDIA's three cases, the NVDA hand-off |
| Check against the source | Compared by code with SEC's XBRL data (card 4), which the desk downloads independently: FY2026 revenue 215,938, operating income 130,387, net income 120,067, D&A 2,843 and capital spending 6,042 agree exactly (`tests/test_data_checks.py::test_nvda_xbrl_facts_match_project1_hand_entry`). Project 1's own checks also tie its opening balance sheet to the filed totals (`corporate/engine.py`) |

## 4. Desk company facts: `data/desk/facts/<TICKER>.json`

| Field | Entry |
|---|---|
| Source and link | SEC XBRL companyfacts API (<https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json>), fetched by `desk_data.py`; the URL and retrieval date are in each file |
| What it measures | Annual 10-K lines (revenue, operating income, taxes, net income, D&A, capital spending, SBC, cash flow) and diluted weighted-average shares, with the XBRL tag used for each |
| Units | US dollars; shares |
| As-of boundary | Only facts filed by 2026-09-30 are kept (`test_no_price_or_share_count_after_the_as_of_date`) |
| Exclusions | Visa: no total share count (classes only), not valued. ExxonMobil: predecessor registrant's FY2025 10-K and the joint Q2 2026 10-Q (basic shares; no diluted count filed) |
| Check against the source | NVIDIA's lines against Project 1's hand entry (card 3). Other companies: the desk's known-answer test by hand (`test_engine_known_answer_by_hand`) checks the engine, not the facts; no second source for the other 23 companies' facts is in the repository |

## 5. VTI holdings: `data/market/vti_holdings_2026-06-30.csv`

| Field | Entry |
|---|---|
| Source and link | SEC Form NPORT-P, Vanguard Total Stock Market Index Fund (series S000002848), period 2026-06-30, filed 2026-08-28, accession 0000036405-26-000480: <https://www.sec.gov/Archives/edgar/data/36405/000003640526000480/primary_doc.xml> |
| What it measures | Every holding's value and percent of net assets |
| As-of boundary | The latest report filed on or before 2026-09-30. The 2026-09-30 report (filed 2026-11-27) is a cross-check only |
| Used for | NVIDIA's weight in VTI (6.36%) and each desk stock's weight |
| Check against the source | The file's 3,546 holdings sum to 100.47% of net assets (equity holdings 99.78%), consistent with a complete report (percentages are of net assets, after liabilities, so they can add to slightly more than 100%). NVIDIA's weight is cross-checked against the later September report (7.15%), used for nothing else |

## 6. 10-year Treasury yield: `investment/data/dgs10.csv`

Project 2's card (`investment/docs/data-cards.md` §2) applies unchanged: FRED DGS10, one-day publication lag,
value known at the September close 5.26% (2026-09-29), checked against the ALFRED vintage (0 of 1,268 values
revised) and against three readings of the FRED CSV. The capstone uses it as the single risk-free rate for
Project 1's NVIDIA cases (`shared_rate_test`).

## 7. Judgments that act as inputs

| Input | Value | Source | Sensitivity |
|---|---|---|---|
| VXUS long-run dividend growth | 3% a year | The desk's terminal growth rate, a judgment, not a sourced figure | A mix passes M5 only with growth near 5.4% (memo §3) |
| Return objective | 6.5% a year | Project 2's mandate: 4.0% payout plus a 2.5% inflation assumption | The committee question in memo §1 |
| Event sizes in the event lab | e.g. recession: growth −8 pp, margin −3 pp, ERP +1 pp | Judgments, shown in an editable table | A stress view, not a forecast |
