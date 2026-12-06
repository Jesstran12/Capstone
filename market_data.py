"""Morning Book, data layer: rates from FRED, filing lists from SEC EDGAR, VTI holdings from Vanguard.

Built 2026-12-05. Acceptance tests: tests/test_morning_book.py. Plan: docs/morning-book-plan.md.
The Vanguard holdings file is saved by hand (repair R2); until it is committed, vti_holdings() raises
FileNotFoundError and the system keeps the labelled judgment integration.NVDA_IN_VTI.

Rules, the same as desk_data.py:
  * code fetches every number; no model ever supplies a yield, a date or an item code
  * fetch once, cache under data/market/ (committed), so the app and tests run offline
  * nothing published or filed after the as-of date is returned
  * standard library only

Refresh: SEC_USER_AGENT="Name email" python market_data.py
Education, not investment advice.
"""
import csv
import datetime as dt
import json
import os

import desk_data as dd

ROOT = os.path.dirname(os.path.abspath(__file__))
MARKET = os.path.join(ROOT, "data", "market")
AS_OF = dd.AS_OF                      # "2026-09-30", the system's as-of boundary
PUBLICATION_LAG_DAYS = 1              # FRED daily series: the value for day t is known on day t + 1 (as in P2)

FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
FRED_SERIES = {
    "DTB3": "3-month Treasury bill, secondary market rate (%)",
    "DGS10": "10-year Treasury constant maturity (%)",
    "T10Y2Y": "10-year minus 2-year Treasury (pp)",
    "BAMLC0A0CM": "ICE BofA US Corporate (investment grade) option-adjusted spread (pp)",
}

# 8-K item codes the Morning Book flags. The code reads them from EDGAR's `items` field; the AI never does.
WATCH_ITEMS = {
    "1.05": "Material cybersecurity incident",
    "2.02": "Results of operations (earnings release)",
    "2.06": "Material impairment",
    "4.02": "Non-reliance on previously issued financial statements",
    "5.02": "Departure or appointment of directors or officers",
}
FORMS = ("8-K", "10-Q", "10-K")

VTI_HOLDINGS_FILE = os.path.join(MARKET, "vti_holdings_2026-09-30.csv")   # parsed from the N-PORT filing below

# VTI's holdings at the as-of date: Vanguard Index Funds' Form NPORT-P for Vanguard Total Stock Market Index Fund
# (series S000002848; VTI is one share class, and every class holds the same portfolio), period 2026-09-30,
# filed 2026-11-27. Point-in-time: the fund's own report of what it held on the as-of date.
NPORT = {"cik": 36405, "accession": "0000036405-26-000663", "series": "S000002848",
         "period": "2026-09-30", "filed": "2026-11-27",
         "url": "https://www.sec.gov/Archives/edgar/data/36405/000003640526000663/primary_doc.xml"}
# N-PORT identifies holdings by CUSIP, not ticker. CUSIPs for the desk's companies, each read from this filing
# and checked against the holding's title (Alphabet's class A is GOOGL, class C GOOG).
CUSIP_TICKER = {"67066G104": "NVDA", "037833100": "AAPL", "594918104": "MSFT", "02079K305": "GOOGL",
                "02079K107": "GOOG", "023135106": "AMZN", "30303M102": "META", "11135F101": "AVGO",
                "88160R101": "TSLA", "532457108": "LLY", "46625H100": "JPM", "92826C839": "V",
                "931142103": "WMT", "68389X105": "ORCL", "57636Q104": "MA", "64110L106": "NFLX",
                "22160K105": "COST", "478160104": "JNJ", "437076102": "HD", "742718109": "PG",
                "00287Y109": "ABBV", "91324P102": "UNH", "69608A108": "PLTR", "007903107": "AMD",
                "060505104": "BAC", "30233Q108": "XOM"}


# ---------------------------------------------------------------- FRED
def _fred_path(series):
    return os.path.join(MARKET, f"fred_{series}.csv")


def fetch_fred(series, refresh=False):
    """[(date 'YYYY-MM-DD', value float)] for one FRED series, from data/market/fred_<series>.csv.

    refresh=True downloads FRED_CSV and rewrites the cache; FRED's '.' (no value) rows are dropped.
    Raises KeyError for a series not in FRED_SERIES.
    """
    if series not in FRED_SERIES:
        raise KeyError(series)
    path = _fred_path(series)
    if refresh:
        raw = dd._get(FRED_CSV.format(series=series), {"User-Agent": "curl/8.4.0", "Accept": "*/*"}, raw=True)
        os.makedirs(MARKET, exist_ok=True)
        with open(path, "wb") as f:
            f.write(raw)
    out = []
    with open(path, newline="") as f:
        for row in list(csv.reader(f))[1:]:
            if len(row) >= 2 and row[1].strip() not in ("", "."):
                out.append((row[0].strip(), float(row[1])))
    return out


def value_known_at(series, as_of=AS_OF, lag_days=PUBLICATION_LAG_DAYS):
    """(observation date, value) of the latest observation published on or before as_of.

    An observation dated d counts as published on d + lag_days. Agrees with integration.dgs10_known_at
    for DGS10 at 2026-09-30 (5.26%, observed 2026-09-29). None if nothing was published yet.
    """
    cutoff = (dt.date.fromisoformat(as_of) - dt.timedelta(days=lag_days)).isoformat()
    known = [o for o in fetch_fred(series) if o[0] <= cutoff]
    return known[-1] if known else None


# ---------------------------------------------------------------- SEC EDGAR
def _sec_path(ticker):
    return os.path.join(MARKET, f"sec_{ticker}.json")


def _cik(ticker):
    """CIK from the desk's cached facts (desk_data already resolved it), else SEC's ticker list."""
    facts = os.path.join(dd.DESK, "facts", f"{ticker}.json")
    if os.path.exists(facts):
        with open(facts) as f:
            cik = json.load(f).get("cik")
        if cik:
            return int(cik)
    for row in dd._get(dd.SEC_TICKERS, dd._sec_headers()).values():
        if row["ticker"] == ticker:
            return int(row["cik_str"])
    raise KeyError(f"{ticker}: not in SEC's ticker list")


def fetch_submissions(ticker, refresh=False):
    """EDGAR submissions JSON for one ticker (dd.SEC_SUBMISSIONS), cached in data/market/sec_<ticker>.json.
    Only the fields the Morning Book reads are kept. Needs SEC_USER_AGENT only when refresh=True."""
    path = _sec_path(ticker)
    if refresh:
        cik = _cik(ticker)
        sub = dd._get(dd.SEC_SUBMISSIONS.format(cik=cik), dd._sec_headers())
        r = sub["filings"]["recent"]
        keep = ("accessionNumber", "filingDate", "form", "items", "primaryDocument")
        os.makedirs(MARKET, exist_ok=True)
        with open(path, "w") as f:
            json.dump({"ticker": ticker, "cik": cik, "name": sub.get("name"),
                       "fetched": dt.date.today().isoformat(), "recent": {k: r[k] for k in keep}}, f, indent=0)
    with open(path) as f:
        return json.load(f)


def filings_between(ticker, start, end=AS_OF, forms=FORMS):
    """Filings with start < filingDate <= end, newest first, as dicts:
    {ticker, form, filed, accession, items: ['5.02', '9.01'], watched: ['5.02'], url}.
    Never returns a filing dated after `end`."""
    sub = fetch_submissions(ticker)
    r, cik = sub["recent"], sub["cik"]
    out = []
    for acc, filed, form, items, doc in zip(r["accessionNumber"], r["filingDate"], r["form"], r["items"],
                                            r["primaryDocument"]):
        if form not in forms or not (start < filed <= end):
            continue
        codes = [x.strip() for x in (items or "").split(",") if x.strip()]
        out.append({"ticker": ticker, "form": form, "filed": filed, "accession": acc, "items": codes,
                    "watched": [c for c in codes if c in WATCH_ITEMS], "cik": cik, "document": doc,
                    "url": dd.SEC_DOC.format(cik=cik, acc=acc.replace("-", ""), doc=doc)})
    return sorted(out, key=lambda f: f["filed"], reverse=True)


def filing_text(filing, chars=20000, refresh=False):
    """Plain text of a filing's primary document (dd._text), cached in data/market/text/<accession>.txt.
    Without a cache entry it downloads only when refresh=True; otherwise returns None."""
    path = os.path.join(MARKET, "text", f"{filing['accession']}.txt")
    if not os.path.exists(path):
        if not refresh:
            return None
        text = dd._text(dd._get(filing["url"], dd._sec_headers(), raw=True))[:chars]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    with open(path, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- Vanguard (SEC Form N-PORT)
def fetch_nport(refresh=False, path=VTI_HOLDINGS_FILE):
    """Parse the N-PORT filing into the committed holdings file: one row per holding with its CUSIP, title,
    asset category, value and percent of net assets; `ticker` filled for the desk's companies only."""
    import html
    import re
    if refresh:
        raw = dd._get(NPORT["url"], dd._sec_headers(), raw=True).decode("utf-8", "replace")
        head = raw[:raw.find("<invstOrSecs>")]
        assert NPORT["series"] in head and NPORT["period"] in head, "not the expected fund or period"
        rows = []
        for blk in re.findall(r"<invstOrSec>(.*?)</invstOrSec>", raw, re.S):
            g = lambda t: html.unescape((re.search(rf"<{t}>(.*?)</{t}>", blk) or [None, ""])[1]).strip()  # noqa: E731
            isin = re.search(r'<isin value="([^"]+)"', blk)
            rows.append({"ticker": CUSIP_TICKER.get(g("cusip"), ""), "cusip": g("cusip"),
                         "isin": isin.group(1) if isin else "", "name": g("name"), "title": g("title"),
                         "asset_cat": g("assetCat"), "value_usd": g("valUSD"), "% of net assets": g("pctVal")})
        os.makedirs(MARKET, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            f.write(f"# Source: {NPORT['url']} (Form NPORT-P, accession {NPORT['accession']}, series "
                    f"{NPORT['series']}, period {NPORT['period']}, filed {NPORT['filed']})\n")
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return path


def vti_holdings(path=VTI_HOLDINGS_FILE):
    """{key: weight as a decimal} from the committed holdings file; key is the ticker for the desk's companies,
    else the CUSIP (or title). Weights are percent of net assets and sum to about 1."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path}: run market_data.fetch_nport(refresh=True) (repair R2)")
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    out = {}
    for r in rows:
        k = r["ticker"] or (r["cusip"] if r["cusip"] not in ("", "N/A") else r["title"])
        if r["% of net assets"]:
            out[k] = out.get(k, 0.0) + float(r["% of net assets"]) / 100
    return out


def nvda_weight_in_vti(path=VTI_HOLDINGS_FILE):
    """NVDA's weight in VTI from the holdings file. Replaces the JUDGMENT integration.NVDA_IN_VTI = 0.065
    (repair R2). The decision memo's first reversal trigger fires below about 1%."""
    return vti_holdings(path)["NVDA"]


def nvda_weight_or_judgment():
    """(weight, source): the Vanguard file when committed, else the labelled judgment."""
    try:
        return nvda_weight_in_vti(), f"VTI N-PORT, {NPORT['period']}"
    except FileNotFoundError:
        import integration as ig
        return ig.NVDA_IN_VTI, "judgment (holdings file not yet committed)"


FILING_TICKERS = ("NVDA", "AAPL", "MSFT", "GOOGL", "AMZN", "META")


def main():
    """Refresh every cache: the FRED series, submissions for the Morning Book's tickers, 8-K texts."""
    fetch_nport(refresh=True)
    for s in FRED_SERIES:
        print(s, fetch_fred(s, refresh=True)[-1])
    for t in FILING_TICKERS:
        fetch_submissions(t, refresh=True)
        fs = [f for f in filings_between(t, "2026-06-30", dt.date.today().isoformat()) if f["form"] == "8-K" and f["watched"]]
        for f in fs:
            filing_text(f, refresh=True)
        print(t, len(fs), "watched 8-Ks since 2026-06-30")


if __name__ == "__main__":
    main()
