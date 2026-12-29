"""Ask the LLM for a Pydantic object, with a fallback for models without tool calling."""
import json
import re

from langchain_core.output_parsers import PydanticOutputParser


def _extract_json(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)  # reasoning models
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.S)
    if fenced:
        return fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    return text[start:end + 1] if start != -1 and end > start else text


def ask_structured(llm, schema, system: str, user: str):
    """Return an instance of `schema` produced by the LLM."""
    messages = [("system", system), ("human", user)]
    try:
        out = llm.with_structured_output(schema).invoke(messages)
        if isinstance(out, schema):
            return out
        if isinstance(out, dict):
            return schema.model_validate(out)
    except Exception:
        pass  # fall back to plain JSON below

    parser = PydanticOutputParser(pydantic_object=schema)
    prompt = user + "\n\nReturn ONLY valid JSON, no other text.\n" + parser.get_format_instructions()
    raw = llm.invoke([("system", system), ("human", prompt)]).content
    if isinstance(raw, list):  # some providers return content blocks
        raw = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in raw)
    return schema.model_validate(json.loads(_extract_json(raw)))
