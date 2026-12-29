"""Input guardrails: run BEFORE any text reaches the LLM.

1. Hide personal contact details in the resume (emails, phone numbers).
2. Detect prompt-injection text hidden in a job posting ("ignore previous instructions...").
3. Reject inputs that are clearly not a resume / not a job posting.
"""
import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?:\+?\d{1,2}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
INJECTION = re.compile(
    r"ignore (?:all |any )?(?:previous|prior|above|earlier) (?:instructions|prompts?)"
    r"|disregard (?:the|all|your) (?:above|instructions|rules)"
    r"|you are now|act as (?:a|an) |system prompt|reveal your (?:prompt|instructions)"
    r"|give (?:this|the) (?:candidate|applicant) (?:a )?(?:score|rating) of",
    re.I,
)
JOB_WORDS = ("responsibilit", "requirement", "qualification", "experience", "skill",
             "role", "we are looking", "you will", "apply", "position", "team")
RESUME_WORDS = ("education", "experience", "skills", "university", "project",
                "intern", "degree", "work", "bachelor", "master")


def redact_pii(text: str) -> tuple[str, int]:
    count = len(EMAIL.findall(text)) + len(PHONE.findall(text))
    text = EMAIL.sub("[email hidden]", text)
    text = PHONE.sub("[phone hidden]", text)
    return text, count


def neutralize_injection(text: str) -> tuple[str, int]:
    hits = INJECTION.findall(text)
    return INJECTION.sub("[removed suspicious instruction]", text), len(hits)


def check_inputs(resume: str, job: str) -> tuple[bool, str]:
    """Return (ok, reason)."""
    if len(resume.strip()) < 200:
        return False, "The resume is too short. Upload your full resume (PDF, Word or text)."
    if len(job.strip()) < 150:
        return False, "The job posting is too short. Paste the full job description."
    if sum(w in resume.lower() for w in RESUME_WORDS) < 2:
        return False, "The uploaded file doesn't look like a resume."
    if sum(w in job.lower() for w in JOB_WORDS) < 2:
        return False, "The pasted text doesn't look like a job posting."
    return True, ""
