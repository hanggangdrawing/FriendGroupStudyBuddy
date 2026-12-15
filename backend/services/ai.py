"""Study-buddy generation.

Calls any OpenAI-compatible chat API when AI_API_KEY is set. Without a key it
falls back to local extraction from the user's own notes, so nothing the
screen shows is invented: every card and answer comes from text the user
provided.
"""
import json
import logging
import os
import re
import urllib.request

log = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"
TIMEOUT = 30

_STOP = set("""
about above after again against because been before being below between both
could does doing down during each from further have having here into itself
just more most other over same should some such than that their them then
there these they this those through under until very were what when where
which while will with would your yours
""".split())
_DEFINITION = re.compile(r"^(.{2,60}?)\s*[—–:-]\s+(.{10,})$")
_WORD = re.compile(r"[A-Za-z]{4,}")


def _settings():
    return (
        os.getenv("AI_API_KEY", "").strip(),
        os.getenv("AI_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
        os.getenv("AI_MODEL", DEFAULT_MODEL),
    )


def configured() -> bool:
    return bool(_settings()[0])


def _chat(system: str, user: str) -> str:
    key, base_url, model = _settings()
    body = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.4,
    }).encode()
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        data = json.loads(response.read())
    return data["choices"][0]["message"]["content"].strip()


def generate_cards(text: str, count: int) -> tuple[list[dict], str]:
    if configured():
        try:
            return _ai_cards(text, count), "ai"
        except Exception:
            # A provider outage must not break the screen; local cards still work.
            log.warning("AI card generation failed, falling back to local", exc_info=True)
    return _local_cards(text, count), "local"


def answer_question(question: str, context: str) -> tuple[str, str]:
    if configured():
        try:
            return _ai_answer(question, context), "ai"
        except Exception:
            log.warning("AI answer failed, falling back to local", exc_info=True)
    return _local_answer(question, context), "local"


def _ai_cards(text: str, count: int) -> list[dict]:
    system = (
        "You write study flashcards. Reply with a JSON array only, no prose and no "
        'code fences. Each item is {"q": question, "a": answer}. Every answer must '
        "be supported by the user's text."
    )
    raw = _chat(system, f"Create {count} flashcards from this material:\n\n{text}")
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    cards = [{"q": str(c["q"]), "a": str(c["a"])} for c in json.loads(raw)][:count]
    if not cards:
        raise ValueError("no cards returned")
    return cards


def _ai_answer(question: str, context: str) -> str:
    system = (
        "You are a concise study tutor for a Filipino Civil Service Exam reviewee. "
        "Answer in two to four short sentences. Use the notes when they are "
        "relevant and say when they are not."
    )
    prompt = f"Notes:\n{context}\n\nQuestion: {question}" if context else question
    return _chat(system, prompt)


def _local_cards(text: str, count: int) -> list[dict]:
    cards, seen = [], set()

    def add(question: str, answer: str) -> None:
        if answer and answer.lower() not in seen:
            seen.add(answer.lower())
            cards.append({"q": question, "a": answer})

    for line in text.splitlines():
        match = _DEFINITION.match(line.strip())
        if match:
            add(f"What is {match.group(1).strip()}?", match.group(2).strip())

    # One strong card per sentence first; add a second only if the count needs it.
    for sentence in _sentences(text):
        if len(cards) >= count:
            return cards
        terms = _terms(sentence)
        if terms:
            add(f"Fill in the blank: {_blank(sentence, terms[0])}", terms[0])

    for sentence in _sentences(text):
        for term in _terms(sentence)[1:]:
            if len(cards) >= count:
                return cards
            add(f"Fill in the blank: {_blank(sentence, term)}", term)

    if not cards:
        raise ValueError(
            "Paste a few full sentences of notes — the local generator needs them "
            "to make cards without an AI key."
        )
    return cards[:count]


def _local_answer(question: str, context: str) -> str:
    keywords = {w.lower() for w in _WORD.findall(question)} - _STOP
    if not context.strip():
        return (
            "AI isn't configured yet. Paste a few sentences of notes in the Make "
            "tab, then ask me about them — or set AI_API_KEY on the backend for a "
            "real tutor."
        )

    scored = []
    for sentence in _sentences(context):
        overlap = keywords & {w.lower() for w in _WORD.findall(sentence)} - _STOP
        if overlap:
            scored.append((len(overlap), sentence))
    scored.sort(reverse=True)

    if scored:
        quotes = "\n".join(f"• {sentence}" for _, sentence in scored[:3])
        return (
            "AI isn't configured yet, so here is the closest part of your notes:\n\n"
            f"{quotes}"
        )
    return (
        "AI isn't configured yet and I couldn't find that in your notes. Add a "
        "line about it, or set AI_API_KEY on the backend for real answers."
    )


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip(" •\t-") for p in parts if len(p.split()) >= 5]


def _terms(sentence: str) -> list[str]:
    words = {w.strip(".,;:!?()[]{}\"'") for w in sentence.split()}
    ranked = sorted(
        (w for w in words if len(w) >= 5 and w.lower() not in _STOP),
        key=lambda w: (w[0].isupper(), len(w)),
        reverse=True,
    )
    # Prefer words that occur once, so the blank has exactly one right answer.
    return [w for w in ranked if sentence.count(w) == 1] or ranked


def _blank(sentence: str, term: str) -> str:
    return sentence.replace(term, "____", 1)
