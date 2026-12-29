"""Job search with H-1B sponsorship detection.

Sources:
  * Company career pages: the official public job-board feeds (Greenhouse, Lever, Ashby) of ~80
    employers - fast and reliable, with real posting dates.
  * LinkedIn, Handshake, Indeed, Glassdoor, Built In, Wellfound and ZipRecruiter - individual job postings
    from the past month, found through public web-search results (titles, links, snippets).
The job sites themselves are not crawled.

Sponsorship signal for each listing:
  1. The posting text says "no sponsorship / citizens only"   -> no
  2. The posting text mentions H-1B / visa sponsorship         -> sponsor (mentioned)
  3. The employer appears in the official USCIS H-1B Employer Data Hub (FY2022-23 approvals) -> sponsor (history)
  4. Otherwise                                                 -> unknown
"""
from __future__ import annotations

import csv
import json
import re
import time
from functools import lru_cache
from typing import Dict, List, Optional
from urllib.parse import quote_plus

from careerpilot.llm import PROJECT_DIR

DATA_DIR = PROJECT_DIR / "data"
INDEX_FILE = DATA_DIR / "h1b_sponsors.json"
USCIS_URL = "https://www.uscis.gov/sites/default/files/document/data/h1b_datahubexport-{year}.csv"
YEARS = (2023, 2022)

SOURCES = [
    # (name, search filter, URL pattern a real single job posting must match)
    ("LinkedIn", "site:linkedin.com/jobs/view", re.compile(r"^https?://(www\.)?linkedin\.com/jobs/view/")),
    ("Handshake", "site:joinhandshake.com", re.compile(r"joinhandshake\.com/.*jobs/\d+")),
    ("Indeed", "site:indeed.com/viewjob", re.compile(r"indeed\.com/(viewjob|rc/clk|m/viewjob)")),
    ("Glassdoor", "site:glassdoor.com/job-listing", re.compile(r"glassdoor\.[a-z.]+/job-listing/")),
    ("Built In", "site:builtin.com/job", re.compile(r"builtin\.com/job/")),
    ("Wellfound", "site:wellfound.com/jobs", re.compile(r"wellfound\.com/jobs/\d+")),
    ("ZipRecruiter", "site:ziprecruiter.com/c", re.compile(r"ziprecruiter\.com/c/.+/[Jj]ob/")),
]
SOURCE_RANK = {name: i for i, (name, _, _) in enumerate(SOURCES)}
CAREERS = "Company careers"

# Official public job-board feeds (no key needed): (platform, board id, employer name)
BOARDS = [("gh", b, n) for b, n in [
    ("datadog", "Datadog"), ("airbnb", "Airbnb"), ("stripe", "Stripe"), ("robinhood", "Robinhood"),
    ("doordashusa", "DoorDash"), ("figma", "Figma"), ("databricks", "Databricks"), ("coinbase", "Coinbase"),
    ("dropbox", "Dropbox"), ("pinterest", "Pinterest"), ("lyft", "Lyft"), ("instacart", "Instacart"),
    ("reddit", "Reddit"), ("discord", "Discord"), ("duolingo", "Duolingo"), ("peloton", "Peloton"),
    ("squarespace", "Squarespace"), ("affirm", "Affirm"), ("chime", "Chime"), ("brex", "Brex"),
    ("gusto", "Gusto"), ("asana", "Asana"), ("twilio", "Twilio"), ("roblox", "Roblox"), ("oscar", "Oscar Health"),
    ("betterment", "Betterment"), ("mongodb", "MongoDB"), ("okta", "Okta"), ("cloudflare", "Cloudflare"),
    ("elastic", "Elastic"), ("gitlab", "GitLab"), ("samsara", "Samsara"), ("zocdoc", "Zocdoc"),
    ("block", "Block"), ("janestreet", "Jane Street"), ("point72", "Point72"), ("ziprecruiter", "ZipRecruiter"),
    ("flatironhealth", "Flatiron Health"), ("anthropic", "Anthropic"), ("scaleai", "Scale AI")]] + \
    [("gh", b, n) for b, n in [
    ("braze", "Braze"), ("fivetran", "Fivetran"), ("sofi", "SoFi"), ("payoneer", "Payoneer"), ("flexport", "Flexport"),
    ("toast", "Toast"), ("justworks", "Justworks"), ("pubmatic", "PubMatic"), ("thetradedesk", "The Trade Desk"),
    ("clear", "CLEAR"), ("seatgeek", "SeatGeek"), ("attentive", "Attentive"), ("taboola", "Taboola"),
    ("carta", "Carta"), ("kalshi", "Kalshi"), ("talkspace", "Talkspace"), ("hubspotjobs", "HubSpot"),
    ("betterhelp", "BetterHelp"), ("sigmacomputing", "Sigma Computing"), ("newrelic", "New Relic"),
    ("yext", "Yext"), ("tripadvisor", "Tripadvisor"), ("mixpanel", "Mixpanel"), ("axios", "Axios"),
    ("nextdoor", "Nextdoor")]] + \
    [("lv", "palantir", "Palantir"), ("lv", "spotify", "Spotify"), ("lv", "zoox", "Zoox"),
     ("ab", "ramp", "Ramp"), ("ab", "notion", "Notion"), ("ab", "openai", "OpenAI"), ("ab", "linear", "Linear"),
     ("ab", "harvey", "Harvey"), ("ab", "plaid", "Plaid"), ("ab", "perplexity", "Perplexity"), ("ab", "modal", "Modal"),
     ("ab", "sierra", "Sierra"), ("ab", "vanta", "Vanta"), ("ab", "hex", "Hex")]
_BOARD_CACHE: Dict[str, tuple] = {}

POSITIVE = re.compile(
    r"\bh-?1b (?:visa )?sponsor|visa sponsorship (?:is )?(?:available|provided|offered)|"
    r"(?:will|can|able to|willing to) sponsor|sponsorship (?:is )?available|offers? (?:visa |h-?1b )?sponsorship|"
    r"sponsor(?:s|ing)? (?:h-?1b|visas?|work visas?)", re.I)
NEGATIVE = re.compile(
    r"(?:no|not|without|unable to|cannot|can't|won't|will not|does not|do not)\s+(?:\w+\s+){0,3}sponsor|"
    r"sponsorship (?:is )?not (?:available|provided|offered)|u\.?s\.? citizens? only|citizenship (?:is )?required|"
    r"security clearance|must be (?:legally )?authorized to work .{0,40}without", re.I)

SUFFIXES = {"INC", "INCORPORATED", "LLC", "L L C", "LTD", "LIMITED", "CORP", "CORPORATION", "CO", "COMPANY", "LP",
            "LLP", "PLC", "PC", "PLLC", "NA", "THE", "&", "AND", "GROUP", "HOLDINGS", "USA", "US", "AMERICA", "NORTH"}


def classify(text: str) -> str:
    """What the posting's own text says about sponsorship."""
    if NEGATIVE.search(text or ""):
        return "no"
    if POSITIVE.search(text or ""):
        return "sponsor"
    return "unknown"


def norm(name: str) -> str:
    s = re.sub(r"\bD/?B/?A\b.*", "", (name or "").upper())
    s = re.sub(r"[^A-Z0-9& ]+", " ", s.replace(".", " "))
    s = re.sub(r"\b([A-Z]) (?=[A-Z]\b)", r"\1", s)          # "U S BANK" -> "US BANK"
    words = s.split()
    while words and words[-1] in SUFFIXES:
        words.pop()
    while words and words[0] == "THE":
        words.pop(0)
    return " ".join(words)


def build_index() -> Dict[str, int]:
    """Download the USCIS H-1B Employer Data Hub files and sum approvals per employer."""
    import urllib.request
    DATA_DIR.mkdir(exist_ok=True)
    counts: Dict[str, int] = {}
    for year in YEARS:
        path = DATA_DIR / f"h1b_{year}.csv"
        if not path.exists():
            req = urllib.request.Request(USCIS_URL.format(year=year), headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                path.write_bytes(r.read())
        with open(path, newline="", encoding="utf-8", errors="ignore") as f:
            for row in csv.DictReader(f):
                key = norm(row.get("Employer", ""))
                if not key:
                    continue
                n = sum(int(row.get(c) or 0) for c in ("Initial Approval", "Continuing Approval"))
                counts[key] = counts.get(key, 0) + n
    INDEX_FILE.write_text(json.dumps(counts))
    return counts


@lru_cache(maxsize=1)
def sponsor_index() -> Dict[str, int]:
    if INDEX_FILE.exists():
        return json.loads(INDEX_FILE.read_text())
    try:
        return build_index()
    except Exception:
        return {}


@lru_cache(maxsize=2048)
def h1b_approvals(company: str) -> Optional[int]:
    """H-1B approvals (FY2022-23) for an employer, or None if not found."""
    key = norm(company)
    idx = sponsor_index()
    if not key or not idx:
        return None
    if key in idx:
        return idx[key]
    if len(key) >= 5:  # whole-word prefix match, e.g. "PAYCHEX" -> "PAYCHEX NORTH AMERICA"
        hits = [v for k, v in idx.items() if k.startswith(key + " ")]
        if hits:
            return sum(hits)
    return None


SITE_SUFFIX = re.compile(r"\s*[|\-–]\s*(LinkedIn Jobs|LinkedIn|Handshake|Indeed\.com|Indeed|Glassdoor|Built In[\w ]*|"
                         r"Wellfound|ZipRecruiter)\s*$", re.I)


def _parse(title: str, source: str):
    """Split a search-result title into (role, company, location)."""
    t = SITE_SUFFIX.sub("", title or "").replace("...", "").replace("…", "").strip(" .|-")
    for pat, order in (
        (r"(.+?) hiring (.+?) (?:[Jj]ob )?in (.+)$", "cr l"),          # "Acme hiring Data Analyst in NY" / Glassdoor "... Job in ..."
        (r"(.+?) at (.+?)\s+[—–•|]\s+(.+)$", "rc l"),                  # "Role at Company — City"
        (r"(.+?) [Jj]ob in (.+?) at (.+)$", "rlc"),                      # Glassdoor "Role job in City at Company"
        (r"(.+?) at (.+)$", "rc"),                                       # "Role at Company"
        (r"(.+?) \| (.+?)(?: \| (.+))?$", "rc l"),                      # Handshake "Role | Company"
        (r"(.+?) [-–] (.+?)(?: [-–] (.+))?$", "rc l"),                    # "Role - Company - City"
    ):
        m = re.match(pat, t)
        if m:
            g = [x.strip() if x else "" for x in m.groups()] + ["", ""]
            if order == "cr l":
                return g[1], g[0], g[2]
            if order == "rlc":
                return g[0], g[2], g[1]
            return g[0], g[1], g[2]
    return t, "", ""


MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def posted_days_ago(body: str) -> Optional[int]:
    """Search snippets often start with the posting date: '3 days ago · ...' or 'Nov 12, 2026 · ...'."""
    import datetime as dt
    head = (body or "")[:60].lower()
    m = re.search(r"(\d+)\s+(minute|hour|day|week|month)s?\s+ago", head)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        return {"minute": 0, "hour": 0, "day": n, "week": 7 * n, "month": 30 * n}[unit]
    if "today" in head or "just posted" in head:
        return 0
    if "yesterday" in head:
        return 1
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2}), (\d{4})", head)
    if m:
        try:
            d = dt.date(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2)))
            return max(0, (dt.date.today() - d).days)
        except ValueError:
            return None
    return None


def h1b_history_url(company: str) -> str:
    return f"https://h1bdata.info/index.php?em={quote_plus(company)}" if company else ""


def _web(query: str, n: int, timelimit: Optional[str] = "m") -> List[Dict]:
    from ddgs import DDGS
    # Bing and Yahoo answer fastest from the class server; DuckDuckGo ("auto") is the last resort
    for attempt, backend in enumerate(("bing", "yahoo", "auto")):
        if attempt:
            time.sleep(0.5)
        try:
            res = DDGS(timeout=8).text(query, max_results=n, backend=backend, timelimit=timelimit)
            if res:
                return res
        except Exception:
            pass
    return []


def _label(r: Dict, source: str, location: str) -> Dict:
    title, company, loc = _parse(r.get("title", ""), source)
    body = r.get("body", "")
    text_signal = classify(f"{r.get('title', '')} {body}")
    approvals = h1b_approvals(company) if company else None
    if text_signal == "no":
        status, why = "no", "Posting says no sponsorship"
    elif text_signal == "sponsor":
        status, why = "sponsor", "Posting mentions visa sponsorship"
    elif approvals and approvals >= 2:
        status, why = "sponsor", f"{approvals:,} H-1B approvals (USCIS FY22–23)"
    else:
        status, why = "unknown", ("1 H-1B approval on record" if approvals == 1 else
                                  "No H-1B record found" if company else "Employer not identified")
    return {"title": title, "company": company, "location": loc or location, "url": r.get("href", ""),
            "source": source, "snippet": re.sub(r"^[^·]{0,30}·\s*", "", body), "sponsorship": status, "reason": why,
            "approvals": approvals or 0, "h1b_history": h1b_history_url(company), "days_ago": posted_days_ago(body)}


STOPWORDS = {"and", "the", "for", "with", "intern", "internship", "senior", "junior", "entry", "level", "remote"}


def _relevant(title: str, role: str) -> bool:
    """Keep postings whose title shares a meaningful word with the searched role."""
    words = [w for w in re.findall(r"[a-z]+", role.lower()) if len(w) > 2 and w not in STOPWORDS]
    t = (title or "").lower()
    return not words or any(w in t for w in words)


def _days_since(value) -> Optional[int]:
    import datetime as dt
    try:
        if isinstance(value, (int, float)):
            d = dt.datetime.fromtimestamp(value / 1000, dt.timezone.utc)
        else:
            d = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return max(0, (dt.datetime.now(dt.timezone.utc) - d).days)
    except Exception:
        return None


def _fetch_board(kind: str, board: str) -> List[Dict]:
    """One employer's open roles from its official job-board feed, cached for an hour."""
    import requests
    hit = _BOARD_CACHE.get(board)
    if hit and time.time() - hit[0] < 3600:
        return hit[1]
    url = {"gh": f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs",
           "lv": f"https://api.lever.co/v0/postings/{board}?mode=json",
           "ab": f"https://api.ashbyhq.com/posting-api/job-board/{board}"}[kind]
    data = requests.get(url, timeout=8, headers={"User-Agent": "CareerPilot (student project)"}).json()
    out = []
    if kind == "gh":
        for j in data.get("jobs", []):
            out.append({"title": j.get("title", ""), "loc": (j.get("location") or {}).get("name", ""),
                        "url": j.get("absolute_url", ""), "days": _days_since(j.get("first_published") or j.get("updated_at"))})
    elif kind == "lv":
        for j in data if isinstance(data, list) else []:
            c = j.get("categories") or {}
            locs = [c.get("location") or ""] + list(c.get("allLocations") or [])
            out.append({"title": j.get("text", ""), "loc": " / ".join(dict.fromkeys(x for x in locs if x)),
                        "url": j.get("hostedUrl", ""), "days": _days_since(j.get("createdAt"))})
    else:
        for j in data.get("jobs", []):
            locs = [j.get("location") or ""] + [x.get("location", "") for x in (j.get("secondaryLocations") or [])]
            if j.get("isRemote"):
                locs.append("Remote")
            out.append({"title": j.get("title", ""), "loc": " / ".join(dict.fromkeys(x for x in locs if x)),
                        "url": j.get("jobUrl", ""), "days": _days_since(j.get("publishedAt"))})
    _BOARD_CACHE[board] = (time.time(), out)
    return out


US_WORDS = ("united states", "usa", "u.s.", " us", "us-", "north america", "americas")


def _where_ok(job_loc: str, location: str) -> bool:
    loc = (job_loc or "").lower()
    city = location.split(",")[0].strip().lower()
    if not city:
        return True  # no place given: anywhere
    if city in loc:
        return True
    if city in ("new york", "nyc") and ("nyc" in loc or "new york" in loc):
        return True
    remote_us = "remote" in loc and (any(w in loc for w in US_WORDS) or loc.strip() == "remote")
    return remote_us or (not city and any(w in loc for w in US_WORDS))


def career_pages(role: str, location: str = "", per_company: int = 6, budget: float = 15,
                 want: int = 40) -> List[Dict]:
    """Matching roles from employers' own career pages (official Greenhouse / Lever / Ashby feeds).
    First every word of the role must appear in the title (as a stem: "analyst" also matches "analytics").
    If that finds fewer than `want`, it widens to the role's core word, e.g. any "Analyst" role."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    words = [w[:5] for w in re.findall(r"[a-z]+", role.lower()) if len(w) > 2 and w not in STOPWORDS]
    boards = []  # (employer, its open roles in the searched place)
    pool = ThreadPoolExecutor(max_workers=16)
    futures = {pool.submit(_fetch_board, kind, board): name for kind, board, name in BOARDS}
    try:
        for fut in as_completed(futures, timeout=budget):
            try:
                rows = fut.result()
            except Exception:
                continue
            boards.append((futures[fut], [r for r in rows if r["url"] and _where_ok(r["loc"], location)]))
    except Exception:
        pass  # time budget reached: keep what arrived
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    def pick(match) -> List[Dict]:
        out = []
        for name, rows in boards:
            hits = sorted((r for r in rows if match(r["title"].lower())),
                          key=lambda r: r["days"] if r["days"] is not None else 999)[:per_company]
            approvals = (h1b_approvals(name) or 0) if hits else 0
            for r in hits:
                sponsor = approvals >= 2
                out.append({"title": r["title"], "company": name, "location": r["loc"] or location, "url": r["url"],
                            "source": CAREERS, "snippet": f"Open role on {name}'s official careers page.",
                            "sponsorship": "sponsor" if sponsor else "unknown",
                            "reason": f"{approvals:,} H-1B approvals (USCIS FY22–23)" if sponsor else
                                      ("1 H-1B approval on record" if approvals == 1 else "No H-1B record found"),
                            "approvals": approvals, "h1b_history": h1b_history_url(name), "days_ago": r["days"]})
        return out

    found = pick(lambda t: all(w in t for w in words))
    if len(found) < want and len(words) > 1:
        core = words[-1]  # "data analyst" -> "analy", "software engineer" -> "engin"
        seen = {j["url"] for j in found}
        found += [j for j in pick(lambda t: core in t) if j["url"] not in seen]
    return found


def search(role: str, location: str = "", limit: int = 120, budget: float = 45) -> List[Dict]:
    """Recent postings from LinkedIn, Handshake, Indeed, Glassdoor, Built In, Wellfound and ZipRecruiter.
    Many query variations run in parallel; results are filtered for relevance, de-duplicated and sorted
    newest first. A second, wider pass (past year) runs only if the past month returns too few."""
    from concurrent.futures import ThreadPoolExecutor
    role, location = role.strip(), location.strip()
    variants = [f'"{role}" {location}', f"{role} {location}"]
    if "intern" not in role.lower():
        variants += [f"{role} entry level {location}", f"{role} intern {location}",
                     f"junior {role} {location}", f"{role} new grad {location}"]

    found, seen = [], set()
    try:
        for job in career_pages(role, location):
            key = job["url"].rstrip("/").lower()
            if key not in seen:
                seen.add(key)
                found.append(job)
    except Exception:
        pass
    # the official feeds are reliable; give web search less time when they already found plenty
    deadline = time.time() + (budget * 0.5 if len(found) >= 40 else budget)

    def collect(variant_list, timelimit):
        from concurrent.futures import as_completed
        tasks = [(name, pattern, f"{site} {v}".strip()) for name, site, pattern in SOURCES for v in variant_list]

        def run(task):
            name, pattern, q = task
            if time.time() > deadline:
                return []
            return [(name, h) for h in _web(q, 25, timelimit) if pattern.search(h.get("href", ""))]

        pool = ThreadPoolExecutor(max_workers=12)
        futures = [pool.submit(run, t) for t in tasks]
        try:
            for fut in as_completed(futures, timeout=max(1, deadline - time.time())):
                for name, r in fut.result():
                    key = re.sub(r"[?#].*$", "", r.get("href", "")).rstrip("/").lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    job = _label(r, name, location)
                    if _relevant(job["title"], role):
                        found.append(job)
        except Exception:
            pass  # time budget reached: keep what we have
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    collect(variants, "m")                                   # past month first
    if len(found) < 60 and time.time() < deadline - 5:
        collect(variants[:3], "y")                           # widen to the past year if needed
    found.sort(key=lambda j: (j["days_ago"] if j["days_ago"] is not None else 999, SOURCE_RANK.get(j["source"], 99)))
    return found[:limit]


def search_split(role: str, location: str = "", limit: int = 120) -> Dict[str, List[Dict]]:
    """{'h1b': likely sponsors (newest first), 'other': unknown / no sponsorship}."""
    jobs = search(role, location, limit)
    return {"h1b": [j for j in jobs if j["sponsorship"] == "sponsor"],
            "other": [j for j in jobs if j["sponsorship"] != "sponsor"]}
