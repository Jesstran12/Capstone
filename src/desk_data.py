"""Stock desk, data layer: point-in-time facts, prices and 10-K text for VTI's largest holdings.

Fetches once and caches under data/desk/ (committed), so the app and tests run offline:
  data/desk/facts/TICKER.json    annual 10-K lines from SEC XBRL companyfacts, filed on or before AS_OF
  data/desk/prices/TICKER.json   daily closes from Nasdaq (split-adjusted), to AS_OF
  data/desk/mdna/TICKER.txt      an excerpt of MD&A from the latest 10-K filed on or before AS_OF

Reuses the SEC approach of Project 2's Buffett skill (buffett.py) (10-K only, one-year
flows, latest filing wins) and the Nasdaq source of Project 1's beta.py (archive/project1-nvda/beta.py), with one change both lacked:
nothing filed or priced after AS_OF is kept.

Refresh: SEC_USER_AGENT="Name email" python src/desk_data.py [TICKER ...]
Standard library only. Education, not investment advice.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository root (this file is in src/)
DESK = os.path.join(ROOT, "data", "desk")
AS_OF = "2026-09-30"
PRICE_START = "2021-10-01"

# Candidate pool: the largest US companies, ranked by computed market cap in stock_valuation.py.
# Left out: Berkshire (two share classes priced 1,500x apart and an insurer's cash flows). ExxonMobil is valued
# from its predecessor registrant's filings (SUCCESSORS below).
POOL = ["NVDA", "AAPL", "MSFT", "GOOGL", "AMZN", "META", "AVGO", "TSLA", "LLY", "JPM", "V", "WMT",
        "ORCL", "MA", "NFLX", "COST", "JNJ", "HD", "PG", "ABBV", "UNH", "PLTR", "AMD", "BAC", "XOM"]
ADDED_FILE = os.path.join(ROOT, "data", "desk", "added.json")
FINANCIALS = {"JPM", "BAC"}   # an FCFF DCF does not fit a bank; valued as "method not applicable"

SEC_TICKERS = "https://www.sec.gov/files/company_tickers.json"
SEC_FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
SEC_SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
SEC_DOC = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"
NASDAQ = ("https://api.nasdaq.com/api/quote/{t}/historical?assetclass=stocks"
          "&fromdate={start}&todate={end}&limit=9999")
BROWSER = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36",
           "Accept": "application/json"}

# line: (kind, us-gaap tags in order of preference)
LINES = {
    "revenue": ("flow", ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
                         "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"]),
    "operating_income": ("flow", ["OperatingIncomeLoss"]),
    "pretax_income": ("flow", ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"]),
    "income_tax": ("flow", ["IncomeTaxExpenseBenefit"]),
    "net_income": ("flow", ["NetIncomeLoss"]),
    "da": ("flow", ["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
                    "DepreciationAndAmortization", "Depreciation"]),
    "capex": ("flow", ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
                       "PaymentsToAcquireOtherPropertyPlantAndEquipment"]),
    "interest_expense": ("flow", ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"]),
    "sbc": ("flow", ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"]),
    "ocf": ("flow", ["NetCashProvidedByUsedInOperatingActivities"]),
    "rnd": ("flow", ["ResearchAndDevelopmentExpense"]),
    "cash": ("instant", ["CashAndCashEquivalentsAtCarryingValue",
                         "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"]),
    "securities": ("instant", ["MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent",
                               "ShortTermInvestments"]),
    "debt_current": ("instant", ["LongTermDebtCurrent", "DebtCurrent"]),
    "debt_noncurrent": ("instant", ["LongTermDebtNoncurrent"]),
    "debt_total": ("instant", ["LongTermDebt"]),
    "equity": ("instant", ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]),
    "liabilities": ("instant", ["Liabilities"]),
}
YEARS = 5


def added():
    """Tickers added to the desk from the app or new_stock.py (data, not code): [{ticker, added, note}]."""
    if not os.path.exists(ADDED_FILE):
        return []
    with open(ADDED_FILE) as f:
        return json.load(f)


def desk_tickers():
    """The desk: POOL plus added tickers, each only if its data is cached."""
    names = POOL + [a["ticker"] for a in added() if a["ticker"] not in POOL]
    return [t for t in names if os.path.exists(os.path.join(DESK, "facts", f"{t}.json"))]


def is_financial(ticker, facts=None):
    """Banks, brokers and insurers (SEC SIC 6000-6499): an FCFF DCF does not fit. JPM and BAC are listed by hand;
    a newly evaluated stock is checked by the SIC code stored with its facts."""
    if ticker in FINANCIALS:
        return True
    sic = (facts or {}).get("sic")
    return bool(sic) and 6000 <= int(sic) <= 6499


def _get(url, headers, raw=False):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    return data if raw else json.loads(data)


def _sec_headers():
    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    if not ua:
        raise SystemExit("set SEC_USER_AGENT='Your Name your@email' (SEC requires a contact); see .env.example")
    return {"User-Agent": ua}


def _one_year(f):
    if "start" not in f:
        return False
    n = (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days
    return 350 <= n <= 380


def _by_end(gaap, tag, kind):
    """{period end: (value, filed, accession)}: 10-K only, filed on or before AS_OF, latest filing wins."""
    out = {}
    for f in gaap.get(tag, {}).get("units", {}).get("USD", []):
        if f.get("form") != "10-K" or f.get("filed", "9999") > AS_OF:
            continue
        if (kind == "flow") != _one_year(f):
            continue
        if f["end"] not in out or f["filed"] > out[f["end"]][1]:
            out[f["end"]] = (f["val"], f["filed"], f["accn"])
    return out


SHARE_TAGS = (("WeightedAverageNumberOfDilutedSharesOutstanding", "diluted weighted average"),
              ("WeightedAverageNumberOfShareOutstandingBasicAndDiluted", "diluted weighted average"),
              # fallback, only when a company files no diluted count within a year of AS_OF (ExxonMobil reports
              # basic only, its dilution being immaterial); labelled in the basis field
              ("WeightedAverageNumberOfSharesOutstandingBasic", "basic weighted average (no diluted count filed)"))


def latest_shares(gaap):
    """Weighted-average shares, latest quarter filed on or before AS_OF: diluted when filed within a year of
    AS_OF, else basic. companyfacts drops the per-class cover counts of multi-class companies (GOOGL, META, V,
    MA), so the cover count is not usable."""
    recent = (dt.date.fromisoformat(AS_OF) - dt.timedelta(days=365)).isoformat()
    for group in (SHARE_TAGS[:2], SHARE_TAGS[2:]):
        facts = [(f, tag, label) for tag, label in group for f in gaap.get(tag, {}).get("units", {}).get("shares", [])
                 if f.get("filed", "9999") <= AS_OF and f.get("form") in ("10-Q", "10-K") and "start" in f]
        if not facts or max(f["end"] for f, _, _ in facts) < recent:
            continue
        quarters = [x for x in facts
                    if 80 <= (dt.date.fromisoformat(x[0]["end"]) - dt.date.fromisoformat(x[0]["start"])).days <= 100]
        f, tag, label = max(quarters or facts, key=lambda x: (x[0]["end"], x[0]["filed"]))
        return {"shares": f["val"], "as_of": f["end"], "filed": f["filed"], "form": f["form"], "accn": f["accn"],
                "basis": f"{label}, latest quarter ({tag})"}
    return None


def extract_facts(company_facts):
    """The annual lines for the last YEARS fiscal years, plus the point-in-time share count."""
    gaap = company_facts.get("facts", {}).get("us-gaap", {})
    ends = set()
    for tag in LINES["revenue"][1] + LINES["operating_income"][1]:
        ends |= set(_by_end(gaap, tag, "flow"))
    ends = sorted(ends)[-YEARS:]
    years = []
    for end in ends:
        row = {"end": end}
        for line, (kind, tags) in LINES.items():
            row[line] = None
            for tag in tags:
                hit = _by_end(gaap, tag, kind).get(end)
                if hit:
                    row[line], row[line + "_tag"] = hit[0], tag
                    break
        years.append(row)
    # Diluted weighted-average shares, latest quarter filed on or before AS_OF. companyfacts drops the
    # per-class cover counts of multi-class companies (GOOGL, META, V, MA), so the cover count is not usable.
    share_count = latest_shares(gaap)
    latest_10k = max((f for tag in LINES["revenue"][1] for f in gaap.get(tag, {}).get("units", {}).get("USD", [])
                      if f.get("form") == "10-K" and f.get("filed", "9999") <= AS_OF), key=lambda f: f["filed"], default=None)
    return {"years": years, "shares": share_count, "latest_10k_accn": latest_10k["accn"] if latest_10k else None}


def fetch_facts(ticker, cik, name, shares_cik=None):
    """shares_cik: a successor registrant whose filings carry the latest share count (XOM after 2026-07-01)."""
    cf = _get(SEC_FACTS.format(cik=cik), _sec_headers())
    out = {"ticker": ticker, "company": name, "cik": cik, "as_of": AS_OF,
           "source": SEC_FACTS.format(cik=cik), "retrieved": dt.date.today().isoformat(), **extract_facts(cf)}
    if shares_cik:
        later = latest_shares(_get(SEC_FACTS.format(cik=shares_cik), _sec_headers())["facts"].get("us-gaap", {}))
        if later and (out["shares"] is None or later["as_of"] > out["shares"]["as_of"]):
            out["shares"] = {**later, "registrant_cik": shares_cik}
    _write(os.path.join(DESK, "facts", f"{ticker}.json"), out)
    return out


def fetch_prices(ticker):
    url = NASDAQ.format(t=ticker, start=PRICE_START, end=AS_OF)
    rows = _get(url, BROWSER)["data"]["tradesTable"]["rows"]
    closes = {}
    for r in rows:
        d = dt.datetime.strptime(r["date"], "%m/%d/%Y").date().isoformat()
        if d <= AS_OF:
            closes[d] = float(r["close"].strip("$").replace(",", ""))
    out = {"ticker": ticker, "source": url, "retrieved": dt.date.today().isoformat(),
           "note": "Nasdaq daily close, split-adjusted, not dividend-adjusted", "closes": dict(sorted(closes.items()))}
    _write(os.path.join(DESK, "prices", f"{ticker}.json"), out)
    return out


def _text(html_bytes):
    s = html_bytes.decode("utf-8", "replace")
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?s)<ix:header>.*?</ix:header>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def mdna_excerpt(text, chars=12000):
    """The MD&A overview: the last 'Management's Discussion and Analysis' heading that is followed by
    real text (the first hits are usually the table of contents), first `chars` characters."""
    hits = [m.start() for m in re.finditer(r"(?i)item\s*7\.?\s*management.{0,3}s discussion and analysis", text)]
    start = hits[-1] if hits else max(0, text.lower().find("management's discussion"))
    return text[start:start + chars]


def fetch_mdna(ticker, cik, fallback_accn=None):
    sub = _get(SEC_SUBMISSIONS.format(cik=cik), _sec_headers())["filings"]["recent"]
    idx = [i for i, (form, filed) in enumerate(zip(sub["form"], sub["filingDate"])) if form == "10-K" and filed <= AS_OF]
    if idx:
        i = idx[0]   # the list is newest first
        acc, doc, filed = sub["accessionNumber"][i], sub["primaryDocument"][i], sub["filingDate"][i]
    elif fallback_accn:   # frequent filers push the 10-K off the "recent" list; use the accession from the facts
        acc, filed = fallback_accn, "see accession"
        index = _get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/index.json", _sec_headers())
        docs = [x for x in index["directory"]["item"] if x["name"].endswith(".htm") and "ex" not in x["name"].lower()]
        doc = max(docs, key=lambda x: int(x.get("size") or 0))["name"]
    else:
        return None
    url = SEC_DOC.format(cik=cik, acc=acc.replace("-", ""), doc=doc)
    excerpt = mdna_excerpt(_text(_get(url, _sec_headers(), raw=True)))
    header = f"SOURCE: {url}\nFORM: 10-K filed {filed}, accession {acc}\n\n"
    with open(os.path.join(DESK, "mdna", f"{ticker}.txt"), "w", encoding="utf-8") as f:
        f.write(header + excerpt)
    return url


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1)


# Registrant reorganisations: ticker -> (CIK whose 10-K and history are used, successor CIK for later shares).
# ExxonMobil Holdings Corp became successor issuer to Exxon Mobil Corp on 2026-07-01 (8-K12B, accession
# 0001193125-26-291990); the XOM ticker moved with it. The FY2025 10-K (filed 2026-02-18) is Exxon Mobil
# Corp's; the Q2 2026 10-Q (filed 2026-08-03) was filed jointly. VTI's N-PORT for 2026-09-30 lists the
# holding company (CUSIP 30233Q108), so that is the company priced as XOM on the as-of date.
SUCCESSORS = {"XOM": (34088, 2115436, "Exxon Mobil Corp (CIK 34088), predecessor of ExxonMobil Holdings Corp "
                                      "(CIK 2115436, successor issuer from 2026-07-01)")}


def main(tickers):
    for sub in ("facts", "prices", "mdna"):
        os.makedirs(os.path.join(DESK, sub), exist_ok=True)
    ciks = {r["ticker"].upper(): (r["cik_str"], r["title"]) for r in _get(SEC_TICKERS, _sec_headers()).values()}
    for t in tickers:
        cik, name = ciks[t]
        later = None
        if t in SUCCESSORS:
            cik, later, name = SUCCESSORS[t]
        try:
            facts = fetch_facts(t, cik, name, shares_cik=later)
            time.sleep(0.2)                      # SEC fair-access: well under 10 requests a second
            if not fetch_mdna(t, cik, facts.get("latest_10k_accn")):
                print(f"{t:<6} no 10-K text found")
            time.sleep(0.2)
            fetch_prices(t)
            print(f"{t:<6} ok")
        except Exception as err:                 # one failed ticker must not stop the rest
            print(f"{t:<6} FAILED: {err}")


if __name__ == "__main__":
    main([a.upper() for a in sys.argv[1:]] or POOL)
