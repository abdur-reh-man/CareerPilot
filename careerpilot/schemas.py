"""Structured outputs (Pydantic) that the LLM must return at each step."""
from typing import List, Optional

from pydantic import BaseModel, Field


class JobAnalysis(BaseModel):
    """What the job posting asks for."""
    title: str = Field(description="Job title")
    company: str = Field(default="Unknown", description="Company name, or 'Unknown'")
    seniority: str = Field(default="", description="e.g. intern, entry level, mid, senior")
    must_have_skills: List[str] = Field(description="Required skills/qualifications, short phrases (max 10)")
    nice_to_have_skills: List[str] = Field(default_factory=list, description="Preferred skills (max 6)")
    min_years_experience: Optional[int] = Field(default=None, description="Minimum years of experience, if stated")
    keywords: List[str] = Field(default_factory=list, description="Important ATS keywords (max 12)")
    summary: str = Field(description="Two-sentence summary of the role")


class SkillMatch(BaseModel):
    skill: str = Field(description="A skill the job asks for")
    evidence: str = Field(description="Short quote or paraphrase from the resume that proves it")


class FitResult(BaseModel):
    """How well the resume fits the job."""
    score: int = Field(ge=0, le=100, description="Overall fit from 0 to 100")
    matched: List[SkillMatch] = Field(default_factory=list, description="Job skills the resume clearly shows")
    missing: List[str] = Field(default_factory=list, description="Job skills the resume does not show")
    verdict: str = Field(description="Two-sentence honest assessment")


class Application(BaseModel):
    """Tailored application material."""
    resume_bullets: List[str] = Field(description="4-6 rewritten resume bullets tailored to the job")
    cover_letter: str = Field(description="Cover letter of 180-250 words")


class Critique(BaseModel):
    """Reflection step: is the application truthful?"""
    grounded: bool = Field(description="True only if every claim is supported by the resume")
    issues: List[str] = Field(default_factory=list, description="Each unsupported or exaggerated claim")


class GapItem(BaseModel):
    skill: str = Field(description="A missing skill")
    why_it_matters: str = Field(description="Why this job needs it, one sentence")
    how_to_learn: str = Field(description="Concrete way to build it in the next 1-3 months")
    related_course: str = Field(default="", description="A course from the knowledge base that teaches it, or empty")


class GapPlan(BaseModel):
    """Plan for a job that is not a good fit yet."""
    items: List[GapItem] = Field(description="One item per important missing skill")
    next_steps: List[str] = Field(description="3-5 concrete next steps")
