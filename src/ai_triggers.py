"""The load-bearing generative-AI component: read an NVIDIA earnings release and extract the
figures Project 1's reversal triggers need. Free text in, structured numbers out: the release's
wording changes every quarter, so no fixed parser can do this reliably.

    extract_trigger_facts(text)  -> one call to Purdue GenAI Studio (OpenAI-compatible chat API)
    guard(facts, text)           -> rejects any output that is malformed or not supported by the source
    evaluate_triggers(facts)     -> the trigger decisions, computed by code, never by the model

The model only reads; the code decides. Every number the model returns must appear verbatim in the
release, or the whole extraction is refused. If the API is unavailable, run_manual() writes the
exact prompt to a file so the documented manual protocol can be followed (paste the output back,
the same guard runs on it).

Environment: GENAI_API_KEY (required for the live call), GENAI_MODEL (default below), GENAI_URL.
Education, not investment advice.
"""
import json
import os
import re
import urllib.request


def load_dotenv(path=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")):
    """Read KEY=value lines from .env (git-ignored) into the environment; never overrides a value already set."""
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_dotenv()
GENAI_URL = os.environ.get("GENAI_URL", "https://genai.rcac.purdue.edu/api/chat/completions")
GENAI_MODEL = os.environ.get("GENAI_MODEL", "llama3.3:70b")   # the model every cached answer was made with

FIELDS = {   # key: (description for the prompt, unit)
    "quarter": ("fiscal quarter the release reports, e.g. 'Q3 FY2027'", "text"),
    "data_center_revenue": ("Data Center revenue for the quarter reported", "USD millions"),
    "data_center_revenue_prior_quarter": ("Data Center revenue for the immediately preceding quarter", "USD millions"),
    "total_revenue": ("total revenue for the quarter reported", "USD millions"),
    "gaap_gross_margin": ("GAAP gross margin for the quarter reported", "percent"),
    "next_quarter_gross_margin_guidance": ("GAAP gross margin outlook for the next quarter (midpoint if a range)", "percent"),
    "next_quarter_revenue_guidance": ("revenue outlook for the next quarter (midpoint)", "USD millions"),
}

SYSTEM = ("You extract figures from a company's earnings release. Use only the text given. "
          "Copy each number exactly as it is written in the text. If a figure is not stated, return null. "
          "Never calculate, convert units or estimate. Answer with one JSON object and nothing else.")


def build_prompt(text):
    keys = "\n".join(f'- "{k}": {d} ({u}); also give "{k}_quote": the exact sentence or table cell it came from'
                     for k, (d, u) in FIELDS.items())
    return (f"Return a JSON object with these keys:\n{keys}\n"
            "For numbers, give the value as written in the text converted to the unit shown only when the "
            "text itself states it in that unit; otherwise give null.\n\nRELEASE TEXT:\n<<<\n" + text + "\n>>>")


def call_genai(prompt, api_key=None, model=GENAI_MODEL, url=GENAI_URL, timeout=120):
    """One chat-completion call. Returns the model's text. Raises on HTTP or network errors."""
    api_key = api_key or os.environ.get("GENAI_API_KEY", "")
    if not api_key:
        raise RuntimeError("GENAI_API_KEY is not set (see .env.example); use the manual protocol instead")
    body = json.dumps({"model": model, "temperature": 0, "stream": False,
                       "messages": [{"role": "system", "content": SYSTEM},
                                    {"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)["choices"][0]["message"]["content"]


def parse(raw):
    """The first JSON object in the model's text (models sometimes wrap it in prose or code fences)."""
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise ValueError("no JSON object in the model's output")
    return json.loads(m.group())


# ---------------------------------------------------------------- the guard
def _number_forms(x):
    """Ways a figure in USD millions or percent can be written in a release."""
    forms = {f"{x:,.0f}", f"{x:.0f}", f"{x:,.1f}", f"{x:.1f}", f"{x:.2f}"}
    if x >= 1000:   # $57.0 billion, 57.0 billion
        forms |= {f"{x / 1000:.1f} billion", f"{x / 1000:.2f} billion", f"{x / 1000:.0f} billion"}
    return forms


def _in_text(x, text):
    flat = re.sub(r"\s+", " ", text)
    return any(re.search(r"(?<![\d.])" + re.escape(f) + r"(?![\d])", flat) for f in _number_forms(x))


def guard(facts, text):
    """List of problems; an empty list means the extraction is admissible.
    Checks: every field present; numbers are numbers in a plausible range; every number appears in the
    source text; every quote appears in the source text and contains the number; DC <= total revenue."""
    problems = []
    flat = re.sub(r"\s+", " ", text)
    for k, (_, unit) in FIELDS.items():
        if k not in facts:
            problems.append(f"{k}: missing")
            continue
        v = facts[k]
        if v is None or unit == "text":
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            problems.append(f"{k}: not a number ({v!r})")
            continue
        if unit == "percent" and not 0 < v < 100:
            problems.append(f"{k}: {v} is not a percentage")
        if unit == "USD millions" and not 100 <= v <= 1_000_000:
            problems.append(f"{k}: {v} is not plausible in USD millions (unit converted?)")
        if not _in_text(v, text):
            problems.append(f"{k}: {v} does not appear in the release text")
        q = facts.get(f"{k}_quote")
        if not q or re.sub(r"\s+", " ", q).strip() not in flat:
            problems.append(f"{k}: quote not found verbatim in the release")
    dc, tot = facts.get("data_center_revenue"), facts.get("total_revenue")
    if isinstance(dc, (int, float)) and isinstance(tot, (int, float)) and dc > tot:
        problems.append("data_center_revenue exceeds total_revenue")
    return problems


# ---------------------------------------------------------------- the decision, made by code
GM_FLOOR = 72.0   # Project 1 trigger: gross-margin guidance below 72% and falling


def evaluate_triggers(facts):
    """Project 1's reversal triggers from admissible facts. None where a needed figure is missing."""
    dc, dc_prev = facts.get("data_center_revenue"), facts.get("data_center_revenue_prior_quarter")
    gm, gm_next = facts.get("gaap_gross_margin"), facts.get("next_quarter_gross_margin_guidance")
    out = []
    out.append({"trigger": "Data Center revenue falls quarter on quarter",
                "value": None if None in (dc, dc_prev) else f"{dc:,.0f} vs {dc_prev:,.0f} ({dc / dc_prev - 1:+.1%})",
                "fired": None if None in (dc, dc_prev) else dc < dc_prev,
                "effect": "withdraw the base case; rebuild as the low case (about $80)"})
    out.append({"trigger": f"Gross-margin guidance below {GM_FLOOR:.0f}% and falling",
                "value": None if None in (gm, gm_next) else f"guide {gm_next:.1f}% vs reported {gm:.1f}%",
                "fired": None if None in (gm, gm_next) else (gm_next < GM_FLOOR and gm_next < gm),
                "effect": "gross-margin path -3 pp (about -$12 a share)"})
    return out


def extract_trigger_facts(text, caller=call_genai):
    """Live route: prompt -> model -> parse -> guard. Returns a record of everything, admissible or not."""
    prompt = build_prompt(text)
    raw = caller(prompt)
    rec = {"route": "api", "model": GENAI_MODEL, "prompt": prompt, "raw": raw}
    try:
        facts = parse(raw)
    except (ValueError, json.JSONDecodeError) as err:
        return {**rec, "facts": None, "problems": [f"unparseable: {err}"], "admissible": False, "triggers": []}
    problems = guard(facts, text)
    return {**rec, "facts": facts, "problems": problems, "admissible": not problems,
            "triggers": evaluate_triggers(facts) if not problems else []}


def run_manual(text, pasted_output=None, prompt_path=None):
    """Manual protocol: write the exact prompt; when the pasted output is supplied, guard it the same way."""
    prompt = build_prompt(text)
    if prompt_path:
        with open(prompt_path, "w") as f:
            f.write("SYSTEM:\n" + SYSTEM + "\n\nUSER:\n" + prompt)
    if pasted_output is None:
        return {"route": "manual", "prompt": prompt, "raw": None, "facts": None, "problems": ["awaiting pasted output"],
                "admissible": False, "triggers": []}
    return {**extract_trigger_facts(text, caller=lambda _p: pasted_output), "route": "manual"}


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        raise SystemExit("usage: python src/ai_triggers.py RELEASE.txt [PASTED_OUTPUT.txt]")
    src = open(sys.argv[1], encoding="utf-8").read()
    if len(sys.argv) > 2:
        r = run_manual(src, open(sys.argv[2], encoding="utf-8").read())
    else:
        try:
            r = extract_trigger_facts(src)
        except Exception as err:   # network, HTTP, missing key: fall back to the manual protocol
            r = run_manual(src, prompt_path="ai_prompt.txt")
            print(f"API unavailable ({err}); prompt written to ai_prompt.txt for the manual protocol")
    print(json.dumps({k: r[k] for k in ("route", "admissible", "problems", "facts", "triggers")}, indent=2))
