"""Career Coach: a ReAct agent whose tools come from the CareerPilot MCP server,
plus one local RAG tool that searches the user's resume.

Uses the same pattern as the class code (mcp/mcp_test.py):
    async with MCPAdapter(...) as adapter:
        tools = await adapter.list_tools()
        agent = create_agent(llm, tools=tools, system_prompt=...)
"""
import asyncio
import warnings
from pathlib import Path

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool

from careerpilot import rag
from careerpilot.llm import PROJECT_DIR, get_llm

warnings.filterwarnings("ignore", message=".*langchain.mcp.*is in beta.*")
from langchain.mcp import MCPAdapter  # noqa: E402  (pip install "langchain[mcp]")

MCP_SERVER = PROJECT_DIR / "mcp_server.py"

SYSTEM_PROMPT = (
    "You are CareerPilot, a friendly and honest career coach for a business-school student. "
    "Use your tools: search_my_resume to check what the student has actually done, search_jobs for live "
    "openings (it labels H-1B sponsorship; use h1b_only=true when the student needs visa sponsorship), "
    "h1b_sponsor_check to see a company's official H-1B record, company_snapshot to research employers, interview_prep for interview questions, and "
    "keyword_match to compare a resume with a job description. Never invent facts about the student. "
    "Cite links when you use web results. Keep answers short and practical: a direct answer, then bullet points."
)


def _resume_tool(resume_text: str):
    store = rag.build_resume_store(resume_text) if resume_text else None

    @tool
    def search_my_resume(query: str) -> str:
        """Search the student's own resume for experience, skills, projects or education related to the query."""
        if store is None:
            return "No resume uploaded yet. Ask the student to upload one in the sidebar."
        return "\n---\n".join(rag.search(store, query, k=3))

    return search_my_resume


async def _ask(question: str, history: list, resume_text: str):
    async with MCPAdapter(Path(MCP_SERVER)) as adapter:
        tools = await adapter.list_tools()
        tools.append(_resume_tool(resume_text))
        agent = create_agent(get_llm(temperature=0.3), tools=tools, system_prompt=SYSTEM_PROMPT)
        messages = [(m["role"], m["content"]) for m in history[-6:]] + [("user", question)]
        result = await agent.ainvoke({"messages": messages}, {"recursion_limit": 16})
    return result["messages"]


def ask_coach(question: str, history: list, resume_text: str):
    """Run the agent. Returns (answer, steps) where steps = [(tool, args, result), ...]."""
    messages = asyncio.run(_ask(question, history, resume_text))
    results = {m.tool_call_id: m.content for m in messages if isinstance(m, ToolMessage)}
    steps = []
    for m in messages:
        if isinstance(m, AIMessage):
            for call in m.tool_calls:
                out = results.get(call["id"], "")
                if isinstance(out, list):
                    out = "\n".join(b.get("text", str(b)) if isinstance(b, dict) else str(b) for b in out)
                steps.append((call["name"], call["args"], str(out)[:1500]))
    answer = messages[-1].content if messages else ""
    if isinstance(answer, list):
        answer = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in answer)
    return answer, steps
