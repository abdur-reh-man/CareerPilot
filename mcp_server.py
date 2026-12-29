"""CareerPilot MCP server (built with FastMCP, like the class weather server).

Tools exposed over the Model Context Protocol:
  search_jobs        - live job postings (LinkedIn > Handshake > Indeed) with H-1B sponsorship labels
  h1b_sponsor_check  - a company's official USCIS H-1B approvals
  company_snapshot   - Wikipedia summary + recent news about a company
  interview_prep     - web results with interview questions for a role
  keyword_match      - how many of a job's keywords appear in a resume (no AI, pure Python)

Run on its own:   python mcp_server.py          (stdio, used by the Career Coach)
"""
import re
from typing import Dict, List

from fastmcp import FastMCP

mcp = FastMCP("careerpilot-tools")


def _ddgs():
    from ddgs import DDGS
    return DDGS()


def _web(kind: str, query: str, max_results: int):
    """Web search with fallbacks: if one engine is rate-limited, try the next."""
    import time
    last = None
    for attempt, backend in enumerate(("auto", "google", "bing", "yahoo", "auto", "google")):
        if attempt:
            time.sleep(0.8)  # search engines rate-limit bursts; a short pause helps
        try:
            fn = _ddgs().text if kind == "text" else _ddgs().news
            res = fn(query, max_results=max_results, backend=backend)
            if res:
                return res
        except Exception as e:
            last = e
    if last:
        raise last
    return []


@mcp.tool(description="Search current job postings (LinkedIn first, then Handshake, then a few Indeed postings). "
                      "Give a role and optionally a location. Each result says whether the employer is likely to "
                      "sponsor an H-1B visa. Set h1b_only=true to return only likely sponsors.")
def search_jobs(role: str, location: str = "", h1b_only: bool = False, max_results: int = 8) -> List[Dict]:
    try:
        from careerpilot.jobs import search_split
        res = search_split(role, location)
    except Exception as e:
        return [{"error": f"Search failed: {e}"}]
    jobs = res["h1b"] if h1b_only else res["h1b"] + res["other"]
    return [{"title": j["title"], "company": j["company"], "location": j["location"], "url": j["url"],
             "source": j["source"], "h1b": j["sponsorship"], "why": j["reason"]}
            for j in jobs[:max(1, min(max_results, 15))]] or [{"note": "No postings found. Try a broader role."}]


@mcp.tool(description="Check whether a company has sponsored H-1B visas, using official USCIS H-1B Employer "
                      "Data Hub approvals for FY2022-2023.")
def h1b_sponsor_check(company: str) -> Dict:
    from careerpilot.jobs import h1b_approvals, h1b_history_url
    n = h1b_approvals(company)
    return {"company": company, "h1b_approvals_fy22_23": n or 0,
            "verdict": ("Active H-1B sponsor" if n and n >= 10 else "Has sponsored H-1B" if n and n >= 2
                        else "Little or no H-1B sponsorship on record"),
            "details": h1b_history_url(company)}


@mcp.tool(description="Get a quick snapshot of a company: Wikipedia summary plus recent news headlines.")
def company_snapshot(company: str) -> Dict:
    out: Dict = {"company": company}
    try:
        import wikipedia
        wikipedia.set_lang("en")
        out["summary"] = wikipedia.summary(company, sentences=4, auto_suggest=True)
    except Exception as e:
        out["summary"] = f"No Wikipedia summary found ({type(e).__name__})."
    try:
        news = _web("news", company, 5)
        out["news"] = [{"title": n.get("title", ""), "date": n.get("date", ""), "url": n.get("url", "")}
                       for n in news]
    except Exception as e:
        out["news"] = [{"error": f"News search failed: {e}"}]
    return out


@mcp.tool(description="Find common interview questions and tips for a role (optionally at a company).")
def interview_prep(role: str, company: str = "") -> List[Dict]:
    query = f"{company} {role} interview questions".strip()
    try:
        results = _web("text", query, 6)
    except Exception as e:
        return [{"error": f"Search failed: {e}"}]
    return [{"title": r.get("title", ""), "url": r.get("href", ""), "snippet": r.get("body", "")}
            for r in results]


STOP = set("""a an and are as at be by for from has have in into is it its of on or our the their this to
we will with you your they who what when where which while able must should can may per also any all
about more than other such such as etc using use work working team role job position candidate
need needs required requirements preferred plus strong ability abilities knowledge skills skill including
looking years year experience excellent good great new help join company opportunity""".split())


def _terms(text: str) -> set:
    words = re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{1,}", text.lower())
    singles = {w.strip(".-") for w in words if w not in STOP and len(w) > 2}
    pairs = {f"{a} {b}" for a, b in zip(words, words[1:]) if a not in STOP and b not in STOP}
    return singles | pairs


@mcp.tool(description="Compare a resume and a job description by keywords (deterministic, no AI). "
                      "Returns coverage %, keywords found in both, and important job keywords missing from the resume.")
def keyword_match(resume_text: str, job_text: str, top_n: int = 25) -> Dict:
    job_words = re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{1,}", job_text.lower())
    freq: Dict[str, int] = {}
    for w in job_words:
        w = w.strip(".-")
        if w not in STOP and len(w) > 2:
            freq[w] = freq.get(w, 0) + 1
    important = [w for w, _ in sorted(freq.items(), key=lambda kv: -kv[1])][:top_n]
    resume_terms = _terms(resume_text)
    found = [w for w in important if w in resume_terms]
    missing = [w for w in important if w not in resume_terms]
    coverage = round(100 * len(found) / len(important)) if important else 0
    return {"coverage_percent": coverage, "found": found, "missing": missing}


if __name__ == "__main__":
    mcp.run(show_banner=False)
