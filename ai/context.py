"""Explicit chat turns, unsaved note selections and model-free excerpts."""
import math
import re
from collections import Counter

from engine import MAX_QUERY, chunk_text, lexical_scores, words


def chat_turns(history):
    """Accept four complete pairs. Never accept roles or settings from a client."""
    if not isinstance(history, list) or len(history) > 4:
        raise ValueError("Supply up to four previous chat turns")
    messages = []
    for pair in history:
        if not isinstance(pair, dict) or set(pair) != {"question", "answer"}:
            raise ValueError("Expected a question and answer")
        for field, role, limit in (("question", "user", MAX_QUERY), ("answer", "assistant", 4000)):
            text = pair[field]
            if not isinstance(text, str) or not text.strip() or len(text) > limit:
                raise ValueError("Invalid chat history")
            messages.append({"role": role, "content": text})
    return messages


def note_sources(note):
    if not isinstance(note, dict):
        raise ValueError("Expected an attached note")
    name, text = note.get("name"), note.get("text")
    if (not isinstance(name, str) or not name.strip() or len(name) > 240
            or not isinstance(text, str) or not text.strip() or len(text) > 12000):
        raise ValueError("Select 1–12,000 characters of note text")
    return [{"name": name, "id": f"S{i}", "chunk": i, "text": part}
            for i, part in enumerate(chunk_text(text, 2000, 0), 1)]


def _preview(sentence, terms, limit=500):
    """Keep a matching token visible without changing the source spelling."""
    if len(sentence) <= limit:
        return sentence
    start = 0
    if terms and not terms.intersection(words(sentence[:limit])):
        for match in re.finditer(r"\S+", sentence):
            if terms.intersection(words(match[0])):
                start = min(max(0, match.start() - limit // 3), len(sentence) - limit)
                break
    end = start + limit
    return ("…" if start else "") + sentence[start:end] + ("…" if end < len(sentence) else "")


def excerpts(question, sources):
    """Pick up to three verbatim sentences, keeping each original source ID."""
    candidates = []
    seen = set()
    for source in sources:
        for sentence in re.split(r"(?<=[.!?])\s+|(?<=[。！？।॥])(?=[^。！？।॥])|[\r\n]+", source["text"]):
            sentence = sentence.strip()
            key = " ".join(sentence.casefold().split())
            if key and key not in seen:
                seen.add(key)
                candidates.append((sentence, source["id"]))
    if not candidates:
        return ""
    texts = [text for text, _ in candidates]
    scores = lexical_scores(question, texts)
    # For broad requests such as "summarise this", choose central sentences
    # by repeated vocabulary. Never synthesize unsupported words or claims.
    counts = Counter(w for text in texts for w in words(text) if len(w) > 3)
    def salience(i):
        tokens = set(words(texts[i]))
        return sum(math.log1p(counts[w]) for w in tokens) / math.sqrt(max(1, len(tokens)))
    ranking = sorted(range(len(texts)), key=lambda i: (scores[i], salience(i)), reverse=True)
    if scores[ranking[0]]:
        ranking = [i for i in ranking if scores[i]]
    terms = set(words(question))
    lines = []
    for i in sorted(ranking[:3]):
        sentence, sid = candidates[i]
        lines.append("• " + _preview(sentence, terms) + f" [{sid}]")
    return "\n".join(lines)


def check_citations(answer, sources, question):
    """Check label membership only. A matching label cannot prove a claim."""
    valid = {s["id"] for s in sources}
    labels = set(re.findall(r"\[(S\d+)\]", answer))
    cleaned = re.sub(r"\[(S\d+)\]", lambda m: m[0] if m[1] in valid else "[unverified citation]", answer)
    if labels & valid:
        return {"answer": cleaned}
    # Smaller models sometimes ignore citation instructions entirely. Keep the
    # API answer available while giving desktop clients a source-first display.
    return {"answer": cleaned, "evidence_preview": excerpts(question, sources)}
