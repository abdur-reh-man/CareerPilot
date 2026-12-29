"""RAG: load documents, split into chunks, embed, store in Chroma, retrieve.

Two vector stores:
  * resume store    - built fresh from the uploaded resume (in memory)
  * knowledge store - course descriptions / career guides in the knowledge/ folder (saved to disk)
"""
import html
import io
import re
import uuid
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from careerpilot.llm import PROJECT_DIR, embeddings_id, get_embeddings

KNOWLEDGE_DIR = PROJECT_DIR / "knowledge"
CHROMA_DIR = PROJECT_DIR / "chroma_db"
SPLITTER = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=60)


# ---------- Loading ----------
def _html_to_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    return re.sub(r"[ \t]+", " ", html.unescape(raw))


def read_text(data: bytes, filename: str) -> str:
    """Turn an uploaded file (PDF, Word, HTML or text) into plain text."""
    name = filename.lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if name.endswith(".docx"):
        import docx2txt
        return docx2txt.process(io.BytesIO(data))
    text = data.decode("utf-8", errors="ignore")
    if name.endswith((".html", ".htm")):
        text = _html_to_text(text)
    return text


# ---------- Resume store ----------
def build_resume_store(resume_text: str) -> Chroma:
    chunks = SPLITTER.split_text(resume_text)
    docs = [Document(page_content=c, metadata={"source": "resume", "chunk": i}) for i, c in enumerate(chunks)]
    return Chroma.from_documents(docs, get_embeddings(), collection_name=f"resume_{uuid.uuid4().hex[:10]}")


def search(store: Chroma, query: str, k: int = 3) -> list[str]:
    return [d.page_content.strip() for d in store.similarity_search(query, k=k)]


# ---------- Knowledge store ----------
def _knowledge_documents() -> list[Document]:
    docs = []
    for path in sorted(KNOWLEDGE_DIR.glob("*")):
        if path.suffix.lower() not in {".txt", ".md", ".pdf", ".docx", ".html", ".htm"}:
            continue
        text = read_text(path.read_bytes(), path.name)
        for i, chunk in enumerate(SPLITTER.split_text(text)):
            docs.append(Document(page_content=chunk, metadata={"source": path.name, "chunk": i}))
    return docs


def get_knowledge_store(rebuild: bool = False) -> Chroma:
    """Open (or build on first use) the knowledge base stored in chroma_db/."""
    import chromadb
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    name = f"knowledge_{embeddings_id()}"
    if rebuild:
        try:
            client.delete_collection(name)
        except Exception:
            pass
    store = Chroma(client=client, collection_name=name, embedding_function=get_embeddings())
    if store._collection.count() == 0:
        docs = _knowledge_documents()
        if docs:
            store.add_documents(docs)
    return store


def knowledge_sources() -> list[str]:
    return [p.name for p in sorted(KNOWLEDGE_DIR.glob("*")) if p.is_file()]


def search_knowledge(query: str, k: int = 3) -> list[dict]:
    store = get_knowledge_store()
    return [{"source": d.metadata.get("source", ""), "text": d.page_content.strip()}
            for d in store.similarity_search(query, k=k)]
