"""Fake LLM handler for the knowledge assistant: extractive, so no API key is needed."""

import re

from app.ai_gateway.public import register_fake

DOC_RE = re.compile(r'<doc id="(c\d+)"[^>]*>(.*?)</doc>', re.DOTALL)
USED_CHUNKS = 2  # the fake "reads" the two best passages


# Answer by quoting the best passages; with real data the numbers are therefore always grounded.
def fake_answer(variables: dict) -> dict:
    """Return the first passages as the answer, citing their ids."""
    docs = DOC_RE.findall(str(variables.get("chunks", "")))
    if not docs:
        return {"answer": "", "used_ids": [], "answerable": False}
    used = docs[:USED_CHUNKS]
    answer = " ".join(" ".join(text.split()) for _, text in used)
    return {"answer": answer, "used_ids": [doc_id for doc_id, _ in used], "answerable": True}


register_fake("knowledge/answer", fake_answer)
