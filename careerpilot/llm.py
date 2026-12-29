"""One place to choose the language model and the embedding model.

Set LLM_PROVIDER in the .env file:
  simonbb  -> the free class model on simonbb.com (needs OPENAI_API_KEY + OPENAI_BASE_URL)
  ollama   -> a local model on your own computer (free, needs the Ollama app)
  openai   -> a paid OpenAI model (needs OPENAI_API_KEY)
"""
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent
# settings.env (visible in Jupyter) takes priority; .env still works for local setups
for _f in (".env", "settings.env"):
    if (PROJECT_DIR / _f).exists():
        load_dotenv(PROJECT_DIR / _f, override=True)
if not os.getenv("OPENAI_BASE_URL"):  # an empty value would break the OpenAI client
    os.environ.pop("OPENAI_BASE_URL", None)
# The class server keeps the embedding model in a shared read-only cache. A terminal knows where it is,
# but an app started automatically after a server reboot may not, so point to it explicitly.
for _cache in ("/opt/models/huggingface/hub",):
    if not os.getenv("HF_HUB_CACHE") and Path(_cache).is_dir():
        os.environ["HF_HUB_CACHE"] = _cache


def provider() -> str:
    return os.getenv("LLM_PROVIDER", "ollama").strip().lower()


def model_name() -> str:
    p = provider()
    if p == "simonbb":
        return os.getenv("SIMONBB_MODEL", "simonbb")
    if p == "openai":
        return os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    return os.getenv("OLLAMA_MODEL", "llama3.1")


def get_llm(temperature: float = 0.2):
    """Return a LangChain chat model for the configured provider.

    The client is rebuilt every 20 minutes, so an app that runs for days never keeps a dead connection."""
    import time
    return _make_llm(temperature, int(time.time() // 1200))


def reset_llm() -> None:
    """Drop cached clients (used to retry after a connection error)."""
    _make_llm.cache_clear()


@lru_cache(maxsize=8)
def _make_llm(temperature: float, _period: int):
    p = provider()
    if p == "simonbb":
        from langchain_openai import ChatOpenAI
        # Same settings as the CIS438 class code
        return ChatOpenAI(
            model=model_name(), temperature=temperature, max_tokens=4096,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
    if p == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=model_name(), temperature=temperature, timeout=60, max_retries=3)
    from langchain_ollama import ChatOllama
    return ChatOllama(model=model_name(), temperature=temperature)


@lru_cache(maxsize=1)
def get_embeddings():
    """Embedding model used for RAG.

    EMBEDDINGS=huggingface (default) runs BAAI/bge-small-en-v1.5 locally, like the class RAG code.
    EMBEDDINGS=ollama uses `ollama pull nomic-embed-text`.
    EMBEDDINGS=openai uses OpenAI's text-embedding-3-small (needs OPENAI_API_KEY; used by the public demo).
    """
    kind = os.getenv("EMBEDDINGS", "huggingface").strip().lower()
    if kind == "fake":  # only for automated tests
        from langchain_core.embeddings import DeterministicFakeEmbedding
        return DeterministicFakeEmbedding(size=256)
    if kind == "openai":  # hosted embeddings: small, fast, no local model download (used for the public demo)
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(model=os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small"))
    if kind == "ollama":
        from langchain_ollama import OllamaEmbeddings
        return OllamaEmbeddings(model=os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"))
    from langchain_huggingface import HuggingFaceEmbeddings
    return HuggingFaceEmbeddings(
        model_name=os.getenv("HF_EMBED_MODEL", "BAAI/bge-small-en-v1.5"),
        # CPU by default: the shared class GPU is often full, which caused OutOfMemoryError
        model_kwargs={"device": os.getenv("EMBED_DEVICE", "cpu")},
        encode_kwargs={"normalize_embeddings": True},
    )


def embeddings_id() -> str:
    """Short id of the embedding model, so stores built with different models never mix."""
    kind = os.getenv("EMBEDDINGS", "huggingface").strip().lower()
    name = {"huggingface": os.getenv("HF_EMBED_MODEL", "BAAI/bge-small-en-v1.5"),
            "ollama": os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
            "openai": os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small")}.get(kind, kind)
    return "".join(c if c.isalnum() else "_" for c in f"{kind}_{name}")[:50]
