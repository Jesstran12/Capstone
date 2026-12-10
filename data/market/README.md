# data/market: Morning Book caches

Filled by `market_data.py` as each piece is built (see `docs/build-notes/morning-book-plan.md`). Every file is committed so
the app and tests run offline at the as-of date.

| File | Source | Written by |
|---|---|---|
| `fred_<SERIES>.csv` | FRED (DTB3, DGS10, T10Y2Y, BAMLC0A0CM) | `market_data.fetch_fred` |
| `sec_<TICKER>.json` | SEC EDGAR submissions API | `market_data.fetch_submissions` |
| `text/<accession>.txt` | SEC EDGAR filing documents | `market_data.filing_text` |
| `vti_holdings_2026-06-30.csv` | **Used by the decision.** SEC Form NPORT-P, same fund and series, period 2026-06-30: the latest report filed on or before the as-of date; accession and filing date written in the file's first line by `find_nport` | `python market_data.py` (needs `SEC_USER_AGENT`) |
| `vti_holdings_2026-09-30.csv` | **Cross-check only: filed after the as-of date.** SEC Form NPORT-P, Vanguard Total Stock Market Index Fund (series S000002848, VTI is one class), period 2026-09-30, filed 2026-11-27, accession 0000036405-26-000663: <https://www.sec.gov/Archives/edgar/data/36405/000003640526000663/primary_doc.xml>. 3,534 holdings, % of net assets; tickers filled for the desk's companies by CUSIP | `market_data.fetch_nport` |
| `calendar.csv` (header only: no events entered yet) | federalreserve.gov, bls.gov, company IR pages (one source link per row) | by hand |
