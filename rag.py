"""
rag.py - Simple keyword-based RAG over a plain text knowledge base.
No vector DB needed for POC — lightweight and fast.
"""

import re
from pathlib import Path

KB_PATH = Path(__file__).parent / "knowledge_base.txt"

# ── Load KB once ──────────────────────────────────────────────────────────────

def _load_chunks() -> list[dict]:
    """
    Parse knowledge_base.txt into Q&A chunks.
    Each chunk: {"question": str, "answer": str, "text": str}
    """
    text = KB_PATH.read_text(encoding="utf-8")
    chunks = []
    current_q = None
    current_a_lines = []

    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Q:"):
            if current_q and current_a_lines:
                answer = " ".join(current_a_lines).strip()
                chunks.append({
                    "question": current_q,
                    "answer": answer,
                    "text": f"{current_q} {answer}".lower()
                })
            current_q = line[2:].strip()
            current_a_lines = []
        elif line.startswith("A:") and current_q:
            current_a_lines = [line[2:].strip()]
        elif line and current_a_lines:
            current_a_lines.append(line)

    # Last chunk
    if current_q and current_a_lines:
        answer = " ".join(current_a_lines).strip()
        chunks.append({
            "question": current_q,
            "answer": answer,
            "text": f"{current_q} {answer}".lower()
        })

    return chunks


_chunks = _load_chunks()


# ── Retrieval ─────────────────────────────────────────────────────────────────

def _score(query_words: list[str], chunk: dict) -> int:
    """Simple word-overlap score."""
    return sum(1 for w in query_words if w in chunk["text"])


def retrieve(query: str, top_k: int = 3) -> str:
    """
    Return the top-k most relevant Q&A pairs as a context string.
    """
    # Tokenise query — remove short stop words
    stop = {"i", "me", "my", "is", "the", "a", "an", "do", "does",
            "can", "how", "what", "when", "where", "why", "will", "are"}
    words = [w for w in re.sub(r"[^\w\s]", "", query.lower()).split()
             if w not in stop and len(w) > 2]

    scored = sorted(_chunks, key=lambda c: _score(words, c), reverse=True)
    top = scored[:top_k]

    if not top or _score(words, top[0]) == 0:
        return "No relevant information found in the knowledge base."

    context_parts = [f"Q: {c['question']}\nA: {c['answer']}" for c in top]
    return "\n\n".join(context_parts)
