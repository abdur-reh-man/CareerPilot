"""CareerPilot health check: tests every part for real and tells you how to fix failures.

Run:  python check_setup.py
"""
import asyncio
import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())

results = []


def check(name, fn, fix):
    start = time.time()
    try:
        detail = fn()
        results.append(True)
        print(f"  PASS  {name} ({time.time() - start:.0f}s) {detail or ''}")
    except Exception as e:
        results.append(False)
        print(f"  FAIL  {name}: {type(e).__name__}: {str(e)[:200]}\n        FIX: {fix}")


print("\nCareerPilot health check\n")


def t_env():
    from careerpilot import llm
    if not (os.path.exists(".env") or os.path.exists("settings.env")):
        raise FileNotFoundError("settings.env missing")
    return f"provider={llm.provider()} model={llm.model_name()}"


check("Settings file", t_env, "Run: cp .env.example settings.env")


def t_embed():
    from careerpilot.llm import get_embeddings
    v = get_embeddings().embed_query("data analyst with SQL")
    return f"vector size {len(v)}"


check("Embedding model (RAG)", t_embed,
      "Check your internet connection (first run downloads ~130 MB), then run again.")


def t_kb():
    from careerpilot import rag
    store = rag.get_knowledge_store()
    hits = rag.search_knowledge("machine learning course", k=1)
    return f"{store._collection.count()} chunks, top hit from {hits[0]['source']}"


check("Knowledge base (Chroma)", t_kb, "Make sure the knowledge/ folder has files.")


def t_llm():
    from careerpilot.llm import get_llm
    from careerpilot.schemas import JobAnalysis
    from careerpilot.structured import ask_structured
    job = open("samples/sample_job_good_fit.txt").read()
    out = ask_structured(get_llm(), JobAnalysis, "Extract the job requirements.", job)
    return f"-> '{out.title}', {len(out.must_have_skills)} must-have skills"


check("Language model + structured output", t_llm,
      "Ollama: open the Ollama app and run `ollama pull llama3.1`. "
      "simonbb: check OPENAI_API_KEY and OPENAI_BASE_URL in .env.")


def t_mcp():
    from pathlib import Path
    from langchain.mcp import MCPAdapter

    async def go():
        async with MCPAdapter(Path("mcp_server.py")) as a:
            tools = await a.list_tools()
            km = [t for t in tools if t.name == "keyword_match"][0]
            await km.ainvoke({"resume_text": "Python SQL", "job_text": "SQL Python Tableau"})
            return [t.name for t in tools]
    return ", ".join(asyncio.run(go()))


check("MCP server + tools", t_mcp, "Reinstall: pip install -r requirements.txt")


def t_web():
    from mcp_server import search_jobs
    r = search_jobs("data analyst", "New York", max_results=3)
    if r and "error" in r[0]:
        raise RuntimeError(r[0]["error"])
    return f"{len(r)} results"


check("Live web search", t_web,
      "Check your internet connection. The rest of the app still works without it.")


def t_workflow():
    from careerpilot.workflow import GRAPH
    state = {"resume_text": open("samples/sample_resume.txt").read(),
             "job_text": open("samples/sample_job_good_fit.txt").read(), "threshold": 60}
    path, final = [], {}
    for up in GRAPH.stream(state, stream_mode="updates"):
        for node, change in up.items():
            path.append(node)
            final.update(change or {})
    return f"score {final.get('score')} | path: {' -> '.join(path)}"


check("Full Job Match workflow (LangGraph)", t_workflow,
      "Usually caused by the language model check above; fix that first.")

passed = sum(results)
print(f"\n{passed}/{len(results)} checks passed.")
if passed == len(results):
    print("Everything works. Start the app with:  python -m streamlit run app.py\n")
else:
    print("Send a screenshot of this output if you need help.\n")
