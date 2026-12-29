# 🧭 CareerPilot: an agentic AI job-search assistant

CIS438 Agentic AI Applications, capstone project, by Abdur Rehman Ahmed.

CareerPilot reads your resume and a job posting, scores your fit, and then either
**writes a tailored, fact-checked application** (good fit) or **builds a skill-gap plan** (not a fit yet).
A **Career Coach** agent can also search live jobs, research companies and prepare you for interviews.

## Features
- **Job Match workflow (LangGraph):** guardrails → job analysis → resume matching (RAG) → router
  - good fit → resume bullets + cover letter → **critic** fact-checks every claim against the resume → rewrites if needed (reflection loop, max 2 drafts)
  - not a fit → skill-gap plan with learning resources and related courses from the knowledge base (RAG)
- **Guardrails:** hides emails and phone numbers before any text reaches the AI; removes prompt-injection text hidden in job postings; rejects inputs that are not a resume or a job posting.
- **Career Coach (ReAct agent):** uses tools from CareerPilot's own **MCP server** (FastMCP): `search_jobs`, `company_snapshot`, `interview_prep`, `keyword_match`, plus a RAG tool over your resume.
- **Jobs page (H-1B):** live postings from LinkedIn, then Handshake, then a few individual Indeed postings as a fallback (found via public web search, not crawled). Each listing is checked against the official **USCIS H-1B Employer Data Hub** (FY2022–23 approvals; downloaded automatically into `data/`) and the posting's own wording, then split into *H-1B sponsors* and *Other jobs*. Save jobs to a tracker (Saved → Applied → Interview → Offer) and export it as CSV.
- **Light / dark mode**, downloadable Markdown report, and a contact section.
- **Structured output** with Pydantic at every step; transparent "agent path" and tool-call traces in the UI.

## Project structure
```
setup.sh                one-time setup + health check
check_setup.py          tests every component for real
app.py                  Streamlit app (Job Match, Career Coach, How it works)
mcp_server.py           FastMCP server with the coach's tools
careerpilot/
  llm.py                choose the model: ollama / simonbb (class model) / openai
  schemas.py            Pydantic structured outputs
  structured.py         structured-output helper with JSON fallback
  rag.py                loading, chunking, embeddings, Chroma vector stores
  guardrails.py         PII hiding, prompt-injection removal, input checks
  workflow.py           LangGraph workflow (nodes, conditional edges, reflection loop)
  coach.py              ReAct agent using MCP tools via langchain.mcp.MCPAdapter
knowledge/              documents for the knowledge base (add course descriptions, guides...)
samples/                sample resume and two sample job postings
```

## Run it
Easiest: `bash setup.sh` (creates the venv, installs everything, pulls the model and runs a health check).

Manual:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example settings.env   # then set LLM_PROVIDER and your key
ollama pull llama3.1        # if using Ollama
python -m streamlit run app.py
```
The first run downloads the embedding model (about 130 MB) and builds the knowledge base.

To add knowledge, drop `.txt`, `.md`, `.pdf`, `.docx` or `.html` files into `knowledge/` and click **Rebuild knowledge base** (How it works tab → Admin).

## Live app
https://careerpilot-abdur.streamlit.app/  (model: OpenAI gpt-4.1-mini; embeddings: OpenAI text-embedding-3-small)

The original class-server copy runs on the University of Rochester network (embeddings: BAAI/bge-large-en-v1.5).

## Public demo (Streamlit Community Cloud)
The public copy uses hosted OpenAI models, so it runs anywhere with no local model download.
1. Fork or clone this repo, then create an app at https://share.streamlit.io (main file: `app.py`).
2. In **Advanced settings > Secrets**, paste the contents of `.streamlit/secrets.toml.example` and put your own API key in it.
   The example also sets a usage cap per visitor session and per day, so a public demo can't run up your bill.
3. Locally, `requirements-local.txt` adds the free on-device embedding model used on the class server.

## Deploy on simonbb.com
1. Copy the folder to your Jupyter home and create `settings.env` from `.env.example`
   (`LLM_PROVIDER=openai` + `OPENAI_API_KEY`, or `LLM_PROVIDER=simonbb` + the class key and base URL).
   Jupyter hides dot-files, which is why the visible name `settings.env` is used; `.env` also works.
2. Create an app on the App page to get a host and port.
3. `bash start_server.sh <your port>` (or `keepalive.sh`, which restarts the app automatically if it stops).

Never submit or share `settings.env` / `.env`: they contain your API key.

## Credits
Architecture ideas inspired by open-source agentic RAG projects (router → RAG/MCP tools → guardrails) and the CIS438 class examples (LangGraph job-application workflow, MCP weather server).
