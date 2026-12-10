"""Morning Book, data layer: rates from FRED, filing lists from SEC EDGAR, VTI holdings from Vanguard.

Built 2026-12-05. Acceptance tests: tests/test_morning_book.py. Plan: docs/build-notes/morning-book-plan.md.
VTI's holdings come from Vanguard's Form NPORT-P (repair R2). The decision uses the latest report FILED on or
before the as-of date (period 2026-06-30); the 2026-09-30 report, filed 2026-11-27, is a cross-check only. Until
the decision file is committed, vti_holdings() raises FileNotFoundError and the system keeps the labelled
judgment integration.NVDA_IN_VTI_JUDGMENT.

Rules, the same as desk_data.py:
  * code fetches every number; no model ever supplies a yield, a date or an item code
  * fetch once, cache under data/market/ (committed), so the app and tests run offline
  * nothing published or filed after the as-of date is returned
  * standard library only

Refresh: SEC_USER_AGENT="Name email" python src/market_data.py
Education, not investment advice.
"""
import csv
import datetime as dt
import json
import os
import re

import desk_data as dd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository root (this file is in src/)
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

# VTI's holdings: Vanguard Index Funds' Form NPORT-P for Vanguard Total Stock Market Index Fund (series
# S000002848; VTI is one share class, and every class holds the same portfolio). N-PORT reports are made public
# about 60 days after the quarter, so the report for 2026-09-30 was filed 2026-11-27, AFTER the as-of date: a
# committee meeting on 2026-09-30 could not have read it. The decision therefore uses the latest report filed on
# or before the as-of date, period 2026-06-30 (my decision, 2026-12-05); the September report stays as a
# cross-check of how far NVDA's weight moved over the quarter.
NPORT_CIK = 36405
NPORT_SERIES = "S000002848"
DECISION_PERIOD = "2026-06-30"        # latest N-PORT filed on or before AS_OF
CROSSCHECK_PERIOD = "2026-09-30"      # filed after AS_OF: cross-check only, never used by the decision
NPORT_FILINGS = {
    "2026-09-30": {"cik": NPORT_CIK, "accession": "0000036405-26-000663", "series": NPORT_SERIES,
                   "period": "2026-09-30", "filed": "2026-11-27",
                   "url": "https://www.sec.gov/Archives/edgar/data/36405/000003640526000663/primary_doc.xml"},
    # 2026-06-30: accession found on EDGAR by find_nport() and recorded in the holdings file's first line.
}
NPORT = NPORT_FILINGS[CROSSCHECK_PERIOD]   # kept for the September cross-check


def holdings_file(period):
    return os.path.join(MARKET, f"vti_holdings_{period}.csv")


VTI_HOLDINGS_FILE = holdings_file(DECISION_PERIOD)
VTI_HOLDINGS_CROSSCHECK = holdings_file(CROSSCHECK_PERIOD)
# N-PORT identifies holdings by CUSIP, not ticker. CUSIPs for the desk's companies, each read from this filing
# and checked against the holding's title (Alphabet's class A is GOOGL, class C GOOG).
CUSIP_TICKER = {"67066G104": "NVDA", "037833100": "AAPL", "594918104": "MSFT", "02079K305": "GOOGL",
                "02079K107": "GOOG", "023135106": "AMZN", "30303M102": "META", "11135F101": "AVGO",
                "88160R101": "TSLA", "532457108": "LLY", "46625H100": "JPM", "92826C839": "V",
                "931142103": "WMT", "68389X105": "ORCL", "57636Q104": "MA", "64110L106": "NFLX",
                "22160K105": "COST", "478160104": "JNJ", "437076102": "HD", "742718109": "PG",
                "00287Y109": "ABBV", "91324P102": "UNH", "69608A108": "PLTR", "007903107": "AMD",
                "060505104": "BAC", "30233Q108": "XOM",
                "30231G102": "XOM"}   # Exxon Mobil Corp, before the 2026-07-01 succession (the June file)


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
def find_nport(period, filed_by=None):
    """The fund's NPORT-P for `period` on EDGAR: {cik, accession, series, period, filed, url}. Lists the
    registrant's filings, keeps NPORT-P with that report date (filed on or before `filed_by`, if given), and
    opens each until one names the fund's series. Raises LookupError if none does."""
    sub = _get_json(dd.SEC_SUBMISSIONS.format(cik=NPORT_CIK))["filings"]["recent"]
    for form, filed, acc, rep_date, doc in zip(sub["form"], sub["filingDate"], sub["accessionNumber"],
                                               sub["reportDate"], sub["primaryDocument"]):
        if form != "NPORT-P" or rep_date != period or (filed_by and filed > filed_by):
            continue
        url = dd.SEC_DOC.format(cik=NPORT_CIK, acc=acc.replace("-", ""), doc=doc.split("/")[-1])
        head = dd._get(url, dd._sec_headers(), raw=True)[:20000].decode("utf-8", "replace")
        if NPORT_SERIES in head:
            return {"cik": NPORT_CIK, "accession": acc, "series": NPORT_SERIES, "period": period,
                    "filed": filed, "url": url}
    raise LookupError(f"no NPORT-P for series {NPORT_SERIES}, period {period}"
                      + (f", filed by {filed_by}" if filed_by else "") + " in EDGAR's recent filings")


def _get_json(url):
    return dd._get(url, dd._sec_headers())


def fetch_nport(refresh=False, period=DECISION_PERIOD):
    """Parse one N-PORT filing into data/market/vti_holdings_<period>.csv: one row per holding with its CUSIP,
    title, asset category, value and percent of net assets; `ticker` filled for the desk's companies only.
    The decision period must have been filed on or before AS_OF."""
    import html
    import re
    path = holdings_file(period)
    if refresh:
        filed_by = AS_OF if period == DECISION_PERIOD else None
        NPORT = NPORT_FILINGS.get(period) or find_nport(period, filed_by)  # noqa: N806
        if filed_by:
            assert NPORT["filed"] <= filed_by, f"{period} N-PORT filed {NPORT['filed']}, after the as-of date"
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


def vti_holdings(path=None):
    """{key: weight as a decimal} from the committed holdings file; key is the ticker for the desk's companies,
    else the CUSIP (or title). Weights are percent of net assets and sum to about 1."""
    path = path or VTI_HOLDINGS_FILE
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


_SUFFIX = re.compile(r"\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|HOLDINGS?|GROUP|THE|"
                     r"CLASS [A-C]|CL [A-C]|NV|N V|SA|AG|LP|L P|/[A-Z]{2}/?)\b")


def name_key(name):
    """Company name reduced for matching SEC's names to N-PORT's ('Micron Technology, Inc.' ~ 'Micron Technology Inc')."""
    n = re.sub(r"&AMP;|&", " AND ", (name or "").upper())
    n = re.sub(r"\(.*?\)|/[A-Z]+/?", " ", n)
    n = re.sub(r"[^A-Z0-9 ]", " ", n)
    return " ".join(_SUFFIX.sub(" ", n).split())


def weight_by_name(company, path=None):
    """VTI weight (decimal) of the holding whose N-PORT name matches `company`, summing share classes; None when
    no single company matches. Used for stocks outside the CUSIP map (newly evaluated tickers)."""
    path = path or VTI_HOLDINGS_FILE
    if not os.path.exists(path):
        return None
    key = name_key(company)
    if not key:
        return None
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    hits = [r for r in rows if r.get("asset_cat") == "EC" and name_key(r["name"]) == key and r["% of net assets"]]
    return sum(float(r["% of net assets"]) for r in hits) / 100 if hits else None


def nvda_weight_in_vti(path=None):
    """NVDA's weight in VTI from the holdings file. Replaces the JUDGMENT integration.NVDA_IN_VTI = 0.065
    (repair R2). The decision memo's first reversal trigger fires below about 1%."""
    return vti_holdings(path)["NVDA"]


def holdings_source(path=None):
    """{period, filed, accession} read from the holdings file's first line (written by fetch_nport)."""
    import re
    with open(path or VTI_HOLDINGS_FILE, encoding="utf-8-sig") as f:
        first = f.readline()
    get = lambda pat: (re.search(pat, first) or [None, None])[1]  # noqa: E731
    return {"period": get(r"period (\d{4}-\d{2}-\d{2})"), "filed": get(r"filed (\d{4}-\d{2}-\d{2})"),
            "accession": get(r"accession ([\d-]+)")}


def nvda_weight_or_judgment():
    """(weight, source): the decision holdings file (filed on or before AS_OF) when committed, else the
    labelled judgment. The September file is never used here: it was filed after the as-of date."""
    try:
        w = nvda_weight_in_vti()
        src = holdings_source()
        return w, f"VTI N-PORT, period {src['period']}, filed {src['filed']}"
    except FileNotFoundError:
        import integration as ig
        return ig.NVDA_IN_VTI_JUDGMENT, f"judgment ({DECISION_PERIOD} holdings file not yet fetched)"


FILING_TICKERS = ("NVDA", "AAPL", "MSFT", "GOOGL", "AMZN", "META")


def main():
    """Refresh every cache: the FRED series, submissions for the Morning Book's tickers, 8-K texts."""
    for period in (DECISION_PERIOD, CROSSCHECK_PERIOD):
        print("VTI holdings", period, fetch_nport(refresh=True, period=period))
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
