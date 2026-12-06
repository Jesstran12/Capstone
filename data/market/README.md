# data/market: Morning Book caches

Filled by `market_data.py` as each piece is built (see `docs/morning-book-plan.md`). Every file is committed so
the app and tests run offline at the as-of date.

| File | Source | Written by |
|---|---|---|
| `fred_<SERIES>.csv` | FRED (DTB3, DGS10, T10Y2Y, BAMLC0A0CM) | `market_data.fetch_fred` |
| `sec_<TICKER>.json` | SEC EDGAR submissions API | `market_data.fetch_submissions` |
| `text/<accession>.txt` | SEC EDGAR filing documents | `market_data.filing_text` |
| `vti_holdings_2026-09-30.csv` | Vanguard VTI holdings download, saved by hand (add the link and download date here) | by hand |
| `calendar.csv` (header only: no events entered yet) | federalreserve.gov, bls.gov, company IR pages (one source link per row) | by hand |
