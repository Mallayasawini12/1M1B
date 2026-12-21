import json
import random
import re
import unicodedata
from collections import Counter
from typing import Any, Optional

from app.config import settings

_STOP = {
    "the", "and", "for", "that", "this", "with", "are", "from", "was", "were",
    "have", "has", "had", "not", "but", "can", "will", "into", "also", "such",
    "more", "than", "their", "they", "them", "these", "those", "which", "when",
    "where", "while", "what", "about", "each", "other", "both", "used", "using",
    "between", "through", "during", "within", "without", "because", "however",
    "example", "often", "many", "most", "some", "only", "very", "over", "under",
    "like", "well", "does", "been", "being", "make", "made", "based", "called",
    "known", "must", "should", "would", "could", "there", "here", "one", "two",
    "three", "first", "second", "third", "may", "might", "every", "all", "any",
    "its", "it", "is", "in", "on", "at", "to", "of", "by", "as", "an", "or",
}


def _resolve_llm_config(user_settings: Any = None) -> tuple[str, str, str]:
    """Return (provider, api_key, model_name)."""
    if user_settings:
        prov = (user_settings.llm_provider or "local").lower()
        key = (user_settings.api_key or "").strip()
        model = (user_settings.model_name or "").strip()
        if prov == "openai":
            eff_key = key or settings.OPENAI_API_KEY
            if eff_key:
                return ("openai", eff_key, model or settings.OPENAI_MODEL)
        elif prov == "gemini":
            eff_key = key or settings.GEMINI_API_KEY
            if eff_key:
                return ("gemini", eff_key, model or settings.GEMINI_MODEL)

    # Auto-detect env keys only if user didn't explicitly lock to 'local'
    if not user_settings:
        if settings.OPENAI_API_KEY:
            return ("openai", settings.OPENAI_API_KEY, settings.OPENAI_MODEL)
        if settings.GEMINI_API_KEY:
            return ("gemini", settings.GEMINI_API_KEY, settings.GEMINI_MODEL)

    return ("local", "", "eduguide-hybrid-rag")


def _call_external_llm(
    provider: str,
    api_key: str,
    model_name: str,
    system_prompt: str,
    user_prompt: str,
    json_mode: bool = False,
) -> Optional[str]:
    try:
        if provider == "openai":
            from openai import OpenAI

            client = OpenAI(api_key=api_key)
            kwargs: dict[str, Any] = {
                "model": model_name,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.25,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            resp = client.chat.completions.create(**kwargs)
            return resp.choices[0].message.content
        if provider == "gemini":
            from google import genai

            client = genai.Client(api_key=api_key)
            combined = f"{system_prompt}\n\n{user_prompt}"
            if json_mode:
                combined += "\n\nRespond ONLY with valid JSON (no markdown fences)."
            resp = client.models.generate_content(model=model_name, contents=combined)
            return resp.text
    except Exception:
        return None
    return None


def _split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    raw = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)
    return [s.strip() for s in raw if 35 <= len(s.strip()) <= 360]


def _extract_key_terms(text: str, limit: int = 12) -> list[str]:
    # Prefer capitalized academic phrases & frequent informative words
    phrases = re.findall(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b", text)
    phrase_counts = Counter(
        p.strip()
        for p in phrases
        if p.lower() not in _STOP and len(p) > 3 and p.split()[0].lower() not in {"The", "This", "In", "For", "When", "During", "After"}
    )
    words = re.findall(r"\b[a-zA-Z]{5,}\b", text.lower())
    word_counts = Counter(w for w in words if w not in _STOP)

    ranked: list[str] = []
    seen: set[str] = set()
    for p, cnt in phrase_counts.most_common(limit * 2):
        pl = p.lower()
        if pl not in seen and cnt >= 1:
            ranked.append(p)
            seen.add(pl)
        if len(ranked) >= limit:
            return ranked
    for w, _ in word_counts.most_common(limit * 2):
        if w not in seen:
            ranked.append(w.title())
            seen.add(w)
        if len(ranked) >= limit:
            break
    return ranked


def _score_sentences(sentences: list[str], query: str = "") -> list[tuple[float, str]]:
    all_words = re.findall(r"\b[a-zA-Z]{4,}\b", " ".join(sentences).lower())
    freq = Counter(w for w in all_words if w not in _STOP)
    q_words = set(re.findall(r"\b[a-zA-Z]{3,}\b", query.lower())) - _STOP

    scored: list[tuple[float, str]] = []
    seen: set[str] = set()
    for s in sentences:
        norm = re.sub(r"\W+", "", s.lower())[:50]
        if norm in seen:
            continue
        seen.add(norm)
        sw = re.findall(r"\b[a-zA-Z]{4,}\b", s.lower())
        if not sw:
            continue
        tf = sum(freq.get(w, 0) for w in sw if w not in _STOP) / (len(sw) + 4)
        overlap = sum(1 for w in q_words if w in s.lower())
        def_bonus = 1.8 if re.search(r"\b(is defined as|refers to|is a|are a|means|represents|enables|consists of)\b", s.lower()) else 0.0
        scored.append((tf + overlap * 4.5 + def_bonus, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def _extract_json_block(text: str) -> Optional[Any]:
    if not text:
        return None
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except Exception:
        match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", cleaned)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                return None
    return None


# ============================================================
# 1. MULTI-INTENT RAG CHAT ANSWER GENERATION
# ============================================================
_HEADER_LINE_RE = re.compile(
    r"(?:^|\n)\s*(?:page\s+\d+\s+of\s+\d+|organizing\s+institute\s*:[^\n]*)",
    re.IGNORECASE,
)


def _clean_passage(text: str) -> str:
    # Normalize Unicode mathematical italics/bold (e.g. 𝐵𝑒𝑟𝑛𝑜𝑢𝑙𝑙𝑖 -> Bernoulli)
    txt = unicodedata.normalize("NFKC", text)
    txt = _HEADER_LINE_RE.sub("", txt)
    # Remove single repeated exam title line followed by "Page X of Y"
    txt = re.sub(r"^\s*[A-Z][^\n]{5,90}\n\s*Page\s+\d+\s+of\s+\d+[^\n]*\n?", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*Page\s+\d+\s+of\s+\d+\s*", " ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*Organizing\s+Institute\s*:[^\n]*", " ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\n{3,}", "\n\n", txt)
    return txt.strip()


_ORDINAL_WORDS = {
    "first": 1, "one": 1, "1st": 1,
    "second": 2, "two": 2, "2nd": 2,
    "third": 3, "three": 3, "3rd": 3,
    "fourth": 4, "four": 4, "4th": 4,
    "fifth": 5, "five": 5, "5th": 5,
    "sixth": 6, "six": 6, "6th": 6,
    "seventh": 7, "seven": 7, "7th": 7,
    "eighth": 8, "eight": 8, "8th": 8,
    "ninth": 9, "nine": 9, "9th": 9,
    "tenth": 10, "ten": 10, "10th": 10,
    "eleventh": 11, "eleven": 11, "11th": 11,
    "twelfth": 12, "twelve": 12, "12th": 12,
    "thirteenth": 13, "thirteen": 13, "13th": 13,
    "fourteenth": 14, "fourteen": 14, "14th": 14,
    "fifteenth": 15, "fifteen": 15, "15th": 15,
    "sixteenth": 16, "sixteen": 16, "16th": 16,
    "seventeenth": 17, "seventeen": 17, "17th": 17,
    "eighteenth": 18, "eighteen": 18, "18th": 18,
    "nineteenth": 19, "nineteen": 19, "19th": 19,
    "twentieth": 20, "twenty": 20, "20th": 20,
}

_ORD_ALT = "|".join(sorted(_ORDINAL_WORDS.keys(), key=len, reverse=True))


def _parse_num_token(tok: str) -> Optional[int]:
    t = tok.lower().strip()
    if t in _ORDINAL_WORDS:
        return _ORDINAL_WORDS[t]
    m = re.match(r"^(\d{1,4})(?:st|nd|rd|th)?$", t)
    return int(m.group(1)) if m else None


def _detect_question_number(query: str) -> Optional[int]:
    # "question 3", "Q.3", "q no 3", "problem #5", "question three"
    m = re.search(
        rf"\b(?:question|ques|problem|prob|q)\s*\.?\s*(?:no\.?|number|#)?\s*(\d{{1,3}}(?:st|nd|rd|th)?|{_ORD_ALT})\b",
        query,
        re.IGNORECASE,
    )
    if m:
        return _parse_num_token(m.group(1))
    # "3 question", "3rd question", "third question", "5th problem", "3rd q"
    m_rev = re.search(
        rf"\b(\d{{1,3}}(?:st|nd|rd|th)?|{_ORD_ALT})\s*(?:st|nd|rd|th)?\s+(?:question|ques|problem|prob|q)\b",
        query,
        re.IGNORECASE,
    )
    if m_rev:
        return _parse_num_token(m_rev.group(1))
    # "solve 3", "solution of 3", "answer for 3"
    m2 = re.search(r"\b(?:solve|solution|answer|ans)\s+(?:of|for|to)?\s*#?(\d{1,3})\b", query, re.IGNORECASE)
    if m2:
        return int(m2.group(1))
    return None


def _detect_page_number(query: str) -> Optional[int]:
    # "page 5", "p. 5", "slide 2", "page five"
    m = re.search(
        rf"\b(?:page|pg|p\.?|slide)\s*(\d{{1,4}}(?:st|nd|rd|th)?|{_ORD_ALT})\b",
        query,
        re.IGNORECASE,
    )
    if m:
        return _parse_num_token(m.group(1))
    # "5 page", "5th page", "second slide"
    m_rev = re.search(
        rf"\b(\d{{1,4}}(?:st|nd|rd|th)?|{_ORD_ALT})\s+(?:page|pg|slide)\b",
        query,
        re.IGNORECASE,
    )
    if m_rev:
        return _parse_num_token(m_rev.group(1))
    return None


def _is_subjects_query(query: str) -> bool:
    ql = query.lower().strip()
    return bool(
        re.search(
            r"\b(subjects?|subjets?|syllabus|sylabus|topics?|chapters?|domains?|units?|categories|modules?|branches?|sections?)\b",
            ql,
        )
        and re.search(
            r"\b(which|what|list|show|give|tell|contain|contains|cover|covers|covered|included?|present|have|has|in|from|breakdown|all|main|of)\b",
            ql,
        )
    ) or ql in {"subjects", "subject", "topics", "syllabus", "chapters", "contents", "table of contents"}


def _is_topic_questions_query(query: str) -> bool:
    ql = query.lower().strip()
    if _detect_question_number(ql) is not None:
        return False
    if re.search(r"\b(how many|total|count|number of)\b", ql):
        return False
    if re.search(r"\bquestions?\b", ql) and re.search(r"\b(about|on|from|related|of|regarding|mentioning|containing)\b", ql):
        return True
    # Also match "list all SQL questions", "show probability questions", "find PCA questions"
    return bool(
        re.search(r"\b(?:list|show|find|give|get)\b.*\b[a-z0-9+]{2,}\s+questions?\b", ql)
    )


def _is_count_metadata_query(query: str) -> bool:
    ql = query.lower().strip()
    return bool(
        re.search(r"\b(how many|total|count|number of|organizing institute|conducted by|which institute|year)\b", ql)
        and re.search(r"\b(questions?|pages?|slides?|words?|marks?|institute|iit|iisc|exam|paper|file|pdf|document)\b", ql)
    )


def _is_overview_query(query: str) -> bool:
    ql = query.lower().strip()
    if _is_subjects_query(ql) or _is_topic_questions_query(ql):
        return False
    patterns = [
        r"\b(explain|explane|tell me|describe|summarize|sumarize|summary|sumary|overview|overvew|about)\b.*\b(file|document|doc|pdf|ppt|pptx|docx|notes|paper|material|this|it)\b",
        r"\bwhat\s+(is|are)\s+(this|the)\s+(file|document|pdf|ppt|pptx|docx|paper|notes|about)\b",
        r"\b(give|provide)\s+(a\s+)?(brief|short|quick|full)?\s*(summary|sumary|overview)\b",
        r"^(overview|summary|sumary|explain|explain file|about this|about file|about pdf)$",
    ]
    return any(re.search(p, ql) for p in patterns)


def _is_true_followup(query: str) -> bool:
    """
    ONLY treat short pure continuation phrases as follow-ups to the previous message.
    NEVER hijack standalone queries like 'which subjects it contain' or 'summarize it'!
    """
    ql = re.sub(r"[^a-z\s]", "", query.lower()).strip()
    if not ql:
        return False
    exact_followups = {
        "more", "explain more", "tell me more", "elaborate", "go deeper",
        "details", "more details", "give more details", "give hint", "hint",
        "a hint", "why", "how", "and", "continue", "explain that", "explain it",
        "what about it", "repeat", "again", "please explain", "clarify",
    }
    return ql in exact_followups


def _is_greeting(query: str) -> bool:
    ql = re.sub(r"[^a-z\s]", "", query.lower()).strip()
    return ql in {
        "hi", "hello", "hey", "hii", "hlo", "good morning", "good afternoon",
        "good evening", "who are you", "what can you do", "help", "thanks", "thank you",
    }


def _extract_question_block(
    q_num: int,
    chunks: list[dict[str, Any]],
) -> Optional[dict[str, Any]]:
    """Locate exact text of Question N (including options A-D), skipping section range headers."""
    by_doc: dict[int, list[dict[str, Any]]] = {}
    for c in chunks:
        by_doc.setdefault(c["document_id"], []).append(c)

    # Match "Q.5", "Q. 5", "Q5" — not preceded by a range dash ("Q.1 – Q.5")
    q_start_re = re.compile(
        rf"(?<![–\-])\bQ\s*\.?\s*{q_num}\b(?!\s*[–\-]\s*Q\.?\s*\d+)(?:\s*[:.)\-]|\s+)",
        re.IGNORECASE,
    )
    range_header_re = re.compile(
        r"^(?:carry\s+(?:one|two|three|1|2|3)\s+marks?\s+each|marks?\s+each|[–\-]\s*q\.?\s*\d+)",
        re.IGNORECASE,
    )

    for doc_id, doc_chunks in by_doc.items():
        for i, c in enumerate(doc_chunks):
            txt = _clean_passage(c["content"])
            for match in q_start_re.finditer(txt):
                # Skip range end markers like "Q.1 – Q.5 Carry ONE mark Each"
                before = txt[max(0, match.start() - 10):match.start()]
                if re.search(r"(?:[–\-]|to)\s*$", before, re.IGNORECASE):
                    continue
                after_preview = txt[match.end():match.end() + 45].strip()
                if range_header_re.match(after_preview):
                    continue
                # Skip pure prose references inside a question like "using Q.5" or "from Q.5"
                if re.search(r"\b(?:from|using|in|see|refer|of)\s+$", before, re.IGNORECASE):
                    continue

                # Start from Q.N and include next chunk tail in case options spill across page break
                combined = txt[match.start():].strip()
                if i + 1 < len(doc_chunks):
                    nxt_txt = _clean_passage(doc_chunks[i + 1]["content"])
                    combined = combined + "\n" + nxt_txt

                marker_len = len(match.group(0).strip())
                after_head = combined[marker_len:]
                # Stop cleanly at the next distinct question marker (newline or inline after option/period)
                n_match = re.search(
                    rf"(?:^|\n|\s)(?:Q\s*\.?\s*(?!{q_num}\b)\d{{1,3}}\b(?:\s*[:.)\-]|\s+)(?!\s*[–\-]\s*Q))",
                    after_head,
                )
                if n_match:
                    # Only stop at inline Q.X if it's after at least 35 chars so we don't chop math labels like "(P, Q)"
                    q_body = combined[: marker_len + n_match.start()].strip()
                    if len(q_body) < 35:
                        q_body = combined[:1400].strip()
                else:
                    q_body = combined[:1400].strip()

                # Only match REAL answer-key sections (explicit "Answer Key" / "Official Answer Key" / "Solutions:")
                answer_key_text = ""
                answer_key_page = None
                for kc in doc_chunks:
                    ktxt = kc["content"]
                    if re.search(r"(?:^|\n)\s*(?:official\s+)?(?:answer\s+keys?|key\s+to\s+questions|detailed\s+solutions?)\b", ktxt, re.IGNORECASE):
                        ak = re.search(
                            rf"(?:^|\n)\s*(?:Q\.?\s*)?{q_num}\s*[:.)\-]\s*(\([A-D]\)|[A-D]\b|[\d.\-]+\s+to\s+[\d.\-]+|MTA)",
                            ktxt,
                            re.IGNORECASE,
                        )
                        if ak and kc["page_number"] != c["page_number"]:
                            answer_key_text = ak.group(0).strip()
                            answer_key_page = kc["page_number"]
                            break

                # Format options (A), (B), (C), (D) cleanly onto separate lines
                q_body = re.sub(r"\s*(\([A-D]\))\s*", r"\n- **\1** ", q_body)
                q_body = re.sub(r"\n{3,}", "\n\n", q_body).strip()

                return {
                    "document_id": doc_id,
                    "document_name": c["document_name"],
                    "page_number": c["page_number"],
                    "heading": c.get("heading", ""),
                    "question_text": q_body,
                    "answer_key": answer_key_text,
                    "answer_key_page": answer_key_page,
                    "raw_snippet": _clean_passage(c["content"])[:260],
                }
    return None


def _build_document_overview(
    scoped_docs: list[dict[str, Any]],
    all_chunks: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    citations: list[dict[str, Any]] = []
    sections_md: list[str] = []

    for d in scoped_docs[:4]:
        d_chunks = [c for c in all_chunks if c["document_id"] == d["id"]]
        if not d_chunks:
            continue
        cleaned_all = "\n".join(_clean_passage(c["content"]) for c in d_chunks)
        first_txt = _clean_passage(d_chunks[0]["content"])

        # Detect question numbers if it's an exam / PYQ paper
        q_nums = sorted({int(x) for x in re.findall(r"\bQ\s*\.?\s*(\d{1,3})\b", cleaned_all)})
        is_pyq = len(q_nums) >= 5

        # Detect section headers / topics
        headings: list[str] = []
        seen_h: set[str] = set()
        for c in d_chunks:
            h = (c.get("heading") or "").strip()
            hl = h.lower()
            if (
                h
                and len(h) > 4
                and hl not in seen_h
                and not re.match(r"^page\s+\d+", hl)
                and "organizing institute" not in hl
            ):
                seen_h.add(hl)
                headings.append(h)

        # Extract top distinctive concepts
        key_terms = _extract_key_terms(cleaned_all[:12000], limit=8)

        # Detect organizing institute / exam title if present
        inst_match = re.search(r"Organizing\s+Institute\s*:\s*([^\n]+)", d_chunks[0]["content"], re.IGNORECASE)
        inst = inst_match.group(1).strip() if inst_match else ""

        # Check for answer key presence
        has_ans_key = bool(re.search(r"\b(answer\s*key|solutions?\s*:|official\s*answers?)\b", cleaned_all, re.IGNORECASE))

        bullets = [
            f"- **Type:** {'Previous Year / Practice Question Paper' if is_pyq else 'Study Material / Notes'} ({d['file_type'].upper()})",
            f"- **Length:** {d['page_count']} pages · {d['word_count']:,} words",
        ]
        if inst:
            bullets.append(f"- **Organizing Institute:** {inst}")
        if is_pyq:
            bullets.append(f"- **Questions Detected:** Q.{q_nums[0]} to Q.{q_nums[-1]} ({len(q_nums)} unique question markers)")
            bullets.append(f"- **Answer Key Included in PDF:** {'Yes' if has_ans_key else 'No (questions only)'}")
        if headings:
            bullets.append(f"- **Sections / Headings:** {', '.join(headings[:6])}")
        if key_terms:
            bullets.append(f"- **Key Topics / Terms:** {', '.join(key_terms[:7])}")

        # Include a concise preview from page 1
        preview_sents = _split_sentences(first_txt)
        if preview_sents and not is_pyq:
            bullets.append(f"- **Summary Preview:** {preview_sents[0]}")

        sections_md.append(f"### {d['filename']}\n" + "\n".join(bullets))

        citations.append(
            {
                "document_id": d["id"],
                "document_name": d["filename"],
                "page_number": d_chunks[0]["page_number"],
                "heading": headings[0] if headings else f"Page {d_chunks[0]['page_number']}",
                "snippet": first_txt[:220].strip() + ("..." if len(first_txt) > 220 else ""),
                "score": 1.0,
            }
        )

    if not sections_md:
        return "No readable content was found in the selected documents.", []

    tips = (
        "\n\n**What you can ask next:**\n"
        "- *\"Show me Question 3\"* or *\"What is on page 5?\"*\n"
        "- *\"List key concepts from this document\"*\n"
        "- Or open **Summarizer / Quiz Generator / Question Generator** in the sidebar for structured revision sheets."
    )
    return "\n\n".join(sections_md) + tips, citations


def generate_chat_answer(
    query: str,
    retrieved_chunks: list[dict[str, Any]],
    user_settings: Any = None,
    scoped_docs: Optional[list[dict[str, Any]]] = None,
    all_scoped_chunks: Optional[list[dict[str, Any]]] = None,
    history: Optional[list[dict[str, str]]] = None,
) -> tuple[str, list[dict[str, Any]]]:
    scoped_docs = scoped_docs or []
    all_scoped_chunks = all_scoped_chunks or []
    history = history or []

    # 1. Friendly greeting / help intent
    if _is_greeting(query):
        if any(w in query.lower() for w in ("thank", "thanks")):
            return "You're welcome! Ask another question from your notes anytime, or try the Quiz and Question Generator to practice.", []
        doc_names = ", ".join(f"`{d['filename']}`" for d in scoped_docs[:4]) or "your uploaded notes"
        return (
            f"### Hello! I'm EduGuide AI\n\n"
            f"I'm ready to help you study using {doc_names}.\n\n"
            f"**Try asking:**\n"
            f"- *\"Explain about the file\"* — get a full structural overview\n"
            f"- *\"Show me Question 3\"* or *\"What is on page 5?\"* — jump straight to exact content\n"
            f"- *\"Compare overfitting and underfitting\"* — retrieve cited definitions and details\n"
            f"- *\"What are the ACID properties?\"* — study key concepts with page references",
            [],
        )

    # Handle explicit "next question" / "previous question" from last assistant message
    effective_query = query.strip()
    ql_norm = re.sub(r"[^a-z\s]", "", effective_query.lower()).strip()
    if ql_norm in {"next question", "next q", "next"} and history:
        prev_asst = next((m["content"] for m in reversed(history) if m.get("role") == "assistant"), "")
        pm = re.search(r"###\s*Question\s+(\d{1,3})\b", prev_asst)
        if pm:
            effective_query = f"question {int(pm.group(1)) + 1}"
    elif ql_norm in {"previous question", "prev question", "prev", "previous"} and history:
        prev_asst = next((m["content"] for m in reversed(history) if m.get("role") == "assistant"), "")
        pm = re.search(r"###\s*Question\s+(\d{1,3})\b", prev_asst)
        if pm and int(pm.group(1)) > 1:
            effective_query = f"question {int(pm.group(1)) - 1}"
    elif _is_true_followup(effective_query) and history:
        prev_user = next((m["content"] for m in reversed(history) if m.get("role") == "user"), "")
        if prev_user:
            effective_query = f"{prev_user} {effective_query}"

    provider, api_key, model_name = _resolve_llm_config(user_settings)
    q_num = _detect_question_number(effective_query)
    p_num = _detect_page_number(effective_query)

    # 1b. Subjects / Topics / Syllabus Analysis Intent (STRICTLY BEFORE question fallback!)
    if _is_subjects_query(query) and not _detect_question_number(query):
        from app.subject_analyzer import analyze_document_subjects

        if provider in ("openai", "gemini") and scoped_docs and all_scoped_chunks:
            sample = "\n\n".join(
                f"[{c['document_name']}, p. {c['page_number']}]\n{_clean_passage(c['content'])[:400]}"
                for c in all_scoped_chunks[:25]
            )
            sys_p = (
                "You are EduGuide AI. List ONLY the academic subjects and topics actually present in the provided document excerpts, "
                "citing question numbers or page numbers where each appears. Do NOT invent subjects."
            )
            llm_out = _call_external_llm(provider, api_key, model_name, sys_p, f"Question: {query}\n\nExcerpts:\n{sample}")
            if llm_out:
                cits = [{"document_id": d["id"], "document_name": d["filename"], "page_number": 1, "heading": "Subjects Analysis", "snippet": f"{d['page_count']} pages analyzed", "score": 1.0} for d in scoped_docs[:3]]
                return llm_out.strip(), cits
        return analyze_document_subjects(scoped_docs, all_scoped_chunks)

    # 1c. List questions by topic (e.g., "show me all SQL questions", "questions about probability")
    if _is_topic_questions_query(query) and scoped_docs and all_scoped_chunks:
        from app.subject_analyzer import find_questions_by_topic

        ans_text, cits = find_questions_by_topic(query, scoped_docs, all_scoped_chunks)
        if ans_text:
            return ans_text, cits

    # 1d. Count / structural metadata intent ("how many questions", "how many pages", "organizing institute")
    if _is_count_metadata_query(query) and not _detect_question_number(query) and scoped_docs and all_scoped_chunks:
        return _build_document_overview(scoped_docs, all_scoped_chunks)

    # 2. Exact Question Lookup (e.g., "solution of question 3", "Q.3", "what is Q48")
    if q_num is not None:
        doc_label = ", ".join(f"`{d['filename']}`" for d in scoped_docs[:3]) or "your uploaded documents"
        if not all_scoped_chunks:
            return f"I don't know — no readable document is currently selected.", []
        found = _extract_question_block(q_num, all_scoped_chunks)
        if not found:
            return (
                f"**I don't know.** Question **Q.{q_num}** was not found in {doc_label}.\n\n"
                "I only answer from your uploaded documents. Please check the question number or select another document.",
                [],
            )
        if found:
            citations = [
                {
                    "document_id": found["document_id"],
                    "document_name": found["document_name"],
                    "page_number": found["page_number"],
                    "heading": found["heading"] or f"Question {q_num}",
                    "snippet": found["question_text"][:260].replace("\n", " "),
                    "score": 1.0,
                }
            ]
            # If external LLM is configured, solve Question N directly!
            if provider in ("openai", "gemini"):
                sys_p = (
                    "You are EduGuide AI, an expert academic tutor. First show the exact question from the document, "
                    "then provide a clear, accurate, step-by-step solution and clearly state the final answer. "
                    f"Cite [{found['document_name']}, p. {found['page_number']}]."
                )
                usr_p = f"Student Request: {query}\n\nExact Question Extracted:\n{found['question_text']}"
                if found["answer_key"]:
                    usr_p += f"\n\nOfficial Answer Key in Document (p. {found['answer_key_page']}): {found['answer_key']}"
                llm_out = _call_external_llm(provider, api_key, model_name, sys_p, usr_p)
                if llm_out:
                    return llm_out.strip(), citations

            # Offline / Local Hybrid RAG response — exact question + answer key check + honest guidance
            parts = [
                f"### Question {q_num} — `{found['document_name']}` (p. {found['page_number']})",
                found["question_text"],
            ]
            if found["answer_key"]:
                parts.append(
                    f"**Answer Key Found in Document (p. {found['answer_key_page']}):** `{found['answer_key']}`"
                )
            else:
                parts.append(
                    "**About the Solution:** This uploaded PDF contains the **question paper only** (no answer key or worked solution section was found inside the file).\n\n"
                    "In **Local Hybrid RAG mode** (offline, no external LLM key), I accurately extract and cite exact questions from your PDFs rather than guessing math/reasoning answers. "
                    "To get **step-by-step AI derivations and final answers** for questions like Q."
                    f"{q_num}, connect an **OpenAI** or **Google Gemini** API key in **Settings → AI Engine**."
                )
            return "\n\n".join(parts), citations

    # 3. Exact Page / Slide Lookup (e.g., "page 5", "what is on slide 2")
    if p_num is not None:
        doc_label = ", ".join(f"`{d['filename']}`" for d in scoped_docs[:3]) or "your uploaded documents"
        page_chunks = [c for c in all_scoped_chunks if c["page_number"] == p_num]
        if not page_chunks:
            return (
                f"**I don't know.** Page **{p_num}** was not found in {doc_label}.\n\n"
                "I only answer from your uploaded documents. Please verify the page number.",
                [],
            )
        if page_chunks:
            # Show first matching document's page cleanly
            target_doc_id = page_chunks[0]["document_id"]
            doc_page_chunks = [c for c in page_chunks if c["document_id"] == target_doc_id]
            doc_name = doc_page_chunks[0]["document_name"]
            body = "\n\n".join(_clean_passage(c["content"]) for c in doc_page_chunks)
            body = re.sub(r"\s*(\([A-D]\))\s*", r"\n- **\1** ", body)
            citations = [
                {
                    "document_id": target_doc_id,
                    "document_name": doc_name,
                    "page_number": p_num,
                    "heading": doc_page_chunks[0].get("heading") or f"Page {p_num}",
                    "snippet": body[:240].replace("\n", " "),
                    "score": 1.0,
                }
            ]
            if provider in ("openai", "gemini"):
                sys_p = f"You are EduGuide AI. Explain the content of Page {p_num} from {doc_name} clearly with bullet points."
                llm_out = _call_external_llm(provider, api_key, model_name, sys_p, f"Student request: {query}\n\nPage {p_num}:\n{body[:8000]}")
                if llm_out:
                    return llm_out.strip(), citations

            return (
                f"### Page {p_num} Content — `{doc_name}`\n\n{body[:1800]}\n\n"
                f"**Source Referenced:** `{doc_name} (p. {p_num})`",
                citations,
            )

    # 4. Overview / "Explain about the file" intent
    if _is_overview_query(effective_query) and scoped_docs and all_scoped_chunks:
        if provider in ("openai", "gemini"):
            sample_text = "\n\n".join(
                f"[{c['document_name']}, p. {c['page_number']}]\n{_clean_passage(c['content'])[:700]}"
                for c in all_scoped_chunks[:8]
            )
            sys_p = "You are EduGuide AI. Give a crisp, structured academic overview of the uploaded document(s) with headings and bullet points."
            llm_out = _call_external_llm(provider, api_key, model_name, sys_p, f"Student request: {query}\n\nDocument excerpts:\n{sample_text}")
            if llm_out:
                cits = [
                    {
                        "document_id": d["id"],
                        "document_name": d["filename"],
                        "page_number": 1,
                        "heading": "Overview",
                        "snippet": f"{d['page_count']} pages, {d['word_count']} words",
                        "score": 1.0,
                    }
                    for d in scoped_docs[:3]
                ]
                return llm_out.strip(), cits
        return _build_document_overview(scoped_docs, all_scoped_chunks)

    # 5. General Hybrid RAG Retrieval + Grounded Synthesis
    if not retrieved_chunks:
        doc_label = ", ".join(f"`{d['filename']}`" for d in scoped_docs[:3]) or "your uploaded documents"
        return (
            f"**I don't know.** The answer to your question is not available in {doc_label}.\n\n"
            "I only answer strictly from the documents you upload. Please ask a question related to your selected PDF, DOCX, or PPTX study material.",
            [],
        )

    citations = [
        {
            "document_id": c["document_id"],
            "document_name": c["document_name"],
            "page_number": c["page_number"],
            "heading": c.get("heading", ""),
            "snippet": _clean_passage(c["content"])[:240].strip()
            + ("..." if len(_clean_passage(c["content"])) > 240 else ""),
            "score": round(float(c.get("score", 0.0)), 3),
        }
        for c in retrieved_chunks
    ]

    context_block = "\n\n".join(
        f"[Source {i+1}: {c['document_name']}, Page {c['page_number']}, Section: {c.get('heading', '')}]\n{_clean_passage(c['content'])}"
        for i, c in enumerate(retrieved_chunks)
    )

    if provider in ("openai", "gemini"):
        history_block = "\n".join(
            f"{m['role'].capitalize()}: {m['content'][:300]}" for m in history[-4:]
        )
        system_prompt = (
            "You are EduGuide AI, a strict document-grounded academic assistant. "
            "Answer the student's question ONLY using the provided document excerpts below. "
            "If the question is NOT covered by the provided excerpts, reply strictly with: "
            "\"I don't know. This topic is not covered in your uploaded document(s).\" "
            "Do NOT use outside knowledge or answer unrelated questions. "
            "When answering from the excerpts, cite sources inline using [Document Name, p. X]."
        )
        user_prompt = (
            (f"Recent Conversation:\n{history_block}\n\n" if history_block else "")
            + f"Student Question: {query}\n\nRetrieved Study Excerpts:\n{context_block}"
        )
        llm_out = _call_external_llm(provider, api_key, model_name, system_prompt, user_prompt)
        if llm_out:
            return llm_out.strip(), citations

    # Grounded Local Hybrid RAG Synthesis (boilerplate-free, query-targeted)
    bullet_points: list[str] = []
    used_sentences: set[str] = set()
    lead_sentence = ""

    for c in retrieved_chunks:
        cleaned_c = _clean_passage(c["content"])
        sents = _split_sentences(cleaned_c)
        if not sents:
            # Handle bullet/slide/PYQ formats cleanly
            snippet = cleaned_c[:320].strip()
            if snippet and snippet[:48].lower() not in used_sentences:
                used_sentences.add(snippet[:48].lower())
                if not lead_sentence:
                    lead_sentence = f"{snippet} **[{c['document_name']}, p. {c['page_number']}]**"
                else:
                    bullet_points.append(f"- {snippet} **[{c['document_name']}, p. {c['page_number']}]**")
            continue
        ranked = _score_sentences(sents, query=effective_query)
        max_per_chunk = 4 if re.search(r"\b(properties|conditions|types|steps|features|advantages|difference|compare|list)\b", effective_query.lower()) else 2
        for _, sent in ranked[:max_per_chunk]:
            key = re.sub(r"\W+", "", sent.lower())[:50]
            if key in used_sentences:
                continue
            used_sentences.add(key)
            if not lead_sentence:
                lead_sentence = f"{sent} **[{c['document_name']}, p. {c['page_number']}]**"
            else:
                bullet_points.append(
                    f"- {sent} **[{c['document_name']}, p. {c['page_number']}]**"
                )
            if len(bullet_points) >= 6:
                break
        if len(bullet_points) >= 6:
            break

    top_doc = retrieved_chunks[0]["document_name"]
    top_page = retrieved_chunks[0]["page_number"]
    topic_label = retrieved_chunks[0].get("heading") or f"Page {top_page}"

    parts = [f"### Answer (Grounded in *{topic_label}*)"]
    if lead_sentence:
        parts.append(lead_sentence)
    else:
        parts.append(f"Based on **{top_doc}** (p. {top_page}), here are the most relevant passages found:")

    if bullet_points:
        parts.append("\n**Relevant Details from Your Documents:**\n" + "\n".join(bullet_points))

    unique_refs = []
    seen_ref = set()
    for c in retrieved_chunks:
        ref_key = (c["document_name"], c["page_number"])
        if ref_key not in seen_ref:
            seen_ref.add(ref_key)
            unique_refs.append(f"`{c['document_name']} (p. {c['page_number']})`")

    parts.append("\n**Sources Referenced:** " + ", ".join(unique_refs))
    return "\n\n".join(parts), citations


# ============================================================
# 2. SMART SUMMARIZATION
# ============================================================
def generate_summary_content(
    doc_name: str,
    chunks: list[dict[str, Any]],
    mode: str = "short",
    user_settings: Any = None,
) -> dict[str, Any]:
    is_detailed = mode.lower() == "detailed"
    full_text = "\n\n".join(c["content"] for c in chunks[:35])

    provider, api_key, model_name = _resolve_llm_config(user_settings)
    if provider in ("openai", "gemini"):
        detail_desc = "comprehensive detailed study summary with 4-6 structured sections and 4-6 bullet points each" if is_detailed else "concise high-yield revision summary with 3 sections and 2-3 bullet points each"
        sys_p = "You are EduGuide AI. Create accurate academic summaries in JSON matching: {\"overview\": str, \"key_takeaways\": [str], \"sections\": [{\"heading\": str, \"bullets\": [str], \"page_reference\": str}]}."
        usr_p = f"Document(s): {doc_name}\nRequested format: {detail_desc}\n\nContent:\n{full_text[:12000]}"
        raw = _call_external_llm(provider, api_key, model_name, sys_p, usr_p, json_mode=True)
        parsed = _extract_json_block(raw or "")
        if isinstance(parsed, dict) and parsed.get("sections"):
            md = _summary_to_markdown(doc_name, mode, parsed)
            return {**parsed, "markdown_text": md}

    # Group chunks by heading/section
    grouped: dict[str, dict[str, Any]] = {}
    for c in chunks:
        heading = (c.get("heading") or f"Section (Page {c['page_number']})").strip()
        if heading not in grouped:
            grouped[heading] = {"texts": [], "pages": set()}
        grouped[heading]["texts"].append(c["content"])
        grouped[heading]["pages"].add(c["page_number"])

    all_sentences = _split_sentences(full_text)
    top_global = _score_sentences(all_sentences)
    overview_sents = [s for _, s in top_global[: (3 if is_detailed else 2)]]
    overview = " ".join(overview_sents) if overview_sents else f"Structured study summary compiled from {doc_name}."

    takeaway_count = 6 if is_detailed else 4
    key_takeaways = [s for _, s in top_global[1 : 1 + takeaway_count]]
    if not key_takeaways:
        terms = _extract_key_terms(full_text, limit=4)
        key_takeaways = [f"Core concept covered: {t}" for t in terms]

    max_sections = 8 if is_detailed else 4
    bullets_per_sec = 5 if is_detailed else 3
    sections: list[dict[str, Any]] = []

    for heading, info in list(grouped.items())[:max_sections]:
        sec_text = " ".join(info["texts"])
        sents = _split_sentences(sec_text)
        ranked = _score_sentences(sents)
        bullets = [s for _, s in ranked[:bullets_per_sec]]
        if not bullets:
            snippet = sec_text[:220].strip()
            if snippet:
                bullets = [snippet]
        pages_sorted = sorted(info["pages"])
        page_ref = f"p. {pages_sorted[0]}" if len(pages_sorted) == 1 else f"pp. {pages_sorted[0]}–{pages_sorted[-1]}"
        sections.append({"heading": heading, "bullets": bullets, "page_reference": page_ref})

    result = {
        "overview": overview,
        "key_takeaways": key_takeaways,
        "sections": sections,
    }
    result["markdown_text"] = _summary_to_markdown(doc_name, mode, result)
    return result


def _summary_to_markdown(doc_name: str, mode: str, data: dict[str, Any]) -> str:
    label = "Detailed Summary" if mode.lower() == "detailed" else "Short Summary"
    lines = [
        f"# {doc_name} — {label}",
        "",
        "## Overview",
        data.get("overview", ""),
        "",
        "## Key Takeaways",
    ]
    for t in data.get("key_takeaways", []):
        lines.append(f"- {t}")
    lines.append("")
    for sec in data.get("sections", []):
        ref = f" ({sec['page_reference']})" if sec.get("page_reference") else ""
        lines.append(f"## {sec['heading']}{ref}")
        for b in sec.get("bullets", []):
            lines.append(f"- {b}")
        lines.append("")
    return "\n".join(lines).strip()


# ============================================================
# 3. IMPORTANT QUESTION GENERATOR (2 / 5 / 10 MARKS)
# ============================================================
def generate_exam_questions(
    doc_name: str,
    chunks: list[dict[str, Any]],
    count_2_mark: int = 4,
    count_5_mark: int = 3,
    count_10_mark: int = 2,
    difficulty: str = "mixed",
    user_settings: Any = None,
) -> list[dict[str, Any]]:
    full_text = "\n\n".join(_clean_passage(c["content"]) for c in chunks[:30])

    provider, api_key, model_name = _resolve_llm_config(user_settings)
    if provider in ("openai", "gemini"):
        sys_p = (
            "You are EduGuide AI exam paper designer. Output valid JSON: "
            "{\"questions\": [{\"id\": str, \"marks\": 2|5|10, \"question\": str, \"topic\": str, \"difficulty\": \"easy\"|\"medium\"|\"hard\", \"page_reference\": str, \"answer_outline\": str}]}"
        )
        usr_p = (
            f"Document: {doc_name}\n"
            f"Generate exactly {count_2_mark} 2-mark questions, {count_5_mark} 5-mark questions, and {count_10_mark} 10-mark questions.\n"
            f"Difficulty preference: {difficulty}.\n\nSource Notes:\n{full_text[:12000]}"
        )
        raw = _call_external_llm(provider, api_key, model_name, sys_p, usr_p, json_mode=True)
        parsed = _extract_json_block(raw or "")
        if isinstance(parsed, dict) and isinstance(parsed.get("questions"), list) and parsed["questions"]:
            return parsed["questions"]

    # Local concept-driven question synthesis
    topics: list[dict[str, Any]] = []
    seen_headings: set[str] = set()
    for c in chunks:
        h = (c.get("heading") or f"Page {c['page_number']}").strip()
        sents = _split_sentences(c["content"])
        if not sents:
            continue
        if h not in seen_headings:
            seen_headings.add(h)
            terms = _extract_key_terms(c["content"], limit=3)
            topics.append(
                {
                    "topic": h,
                    "page": c["page_number"],
                    "terms": terms if terms else [h],
                    "sentences": sents,
                    "text": c["content"],
                }
            )
    if not topics:
        topics.append({"topic": doc_name, "page": 1, "terms": _extract_key_terms(full_text, 6) or ["Core Concept"], "sentences": _split_sentences(full_text), "text": full_text})

    def _pick_diff(default_diff: str) -> str:
        return default_diff if difficulty == "mixed" else difficulty

    questions: list[dict[str, Any]] = []
    qid = 1

    # 2-Mark Questions (definitions, short recall)
    templates_2 = [
        "Define {term} in the context of {topic}.",
        "Briefly state the primary purpose of {term}.",
        "What is meant by {term}? Give one concise characteristic.",
        "List two key features of {topic} related to {term}.",
    ]
    for i in range(count_2_mark):
        t = topics[i % len(topics)]
        term = t["terms"][i % len(t["terms"])]
        hint = t["sentences"][0] if t["sentences"] else t["text"][:180]
        questions.append(
            {
                "id": f"q-{qid}",
                "marks": 2,
                "question": templates_2[i % len(templates_2)].format(term=term, topic=t["topic"]),
                "topic": t["topic"],
                "difficulty": _pick_diff("easy"),
                "page_reference": f"p. {t['page']}",
                "answer_outline": hint,
            }
        )
        qid += 1

    # 5-Mark Questions (explanations, comparisons, working)
    templates_5 = [
        "Explain {topic} with reference to its core mechanisms and key components.",
        "Discuss the role of {term} within {topic} and illustrate how it works.",
        "Describe the advantages, constraints, and practical significance of {topic}.",
        "How does {term} contribute to overall system effectiveness in {topic}?",
    ]
    for i in range(count_5_mark):
        t = topics[(i + 1) % len(topics)]
        term = t["terms"][0]
        outline_sents = t["sentences"][:2]
        questions.append(
            {
                "id": f"q-{qid}",
                "marks": 5,
                "question": templates_5[i % len(templates_5)].format(term=term, topic=t["topic"]),
                "topic": t["topic"],
                "difficulty": _pick_diff("medium"),
                "page_reference": f"p. {t['page']}",
                "answer_outline": " ".join(outline_sents) if outline_sents else t["text"][:280],
            }
        )
        qid += 1

    # 10-Mark Questions (analytical, synthesis, long essay)
    templates_10 = [
        "Provide a comprehensive explanation of {topic}, covering architecture, workflow, key trade-offs, and real-world applications.",
        "Critically analyze {topic} and compare its major concepts (including {term}) with structured examples and diagrams where applicable.",
        "Design a detailed technical overview connecting {topic} with {term_b}, highlighting challenges, optimization strategies, and evaluation criteria.",
    ]
    for i in range(count_10_mark):
        t = topics[i % len(topics)]
        t_next = topics[(i + 1) % len(topics)]
        term = t["terms"][0]
        term_b = t_next["topic"] if t_next["topic"] != t["topic"] else t_next["terms"][-1]
        outline_sents = (t["sentences"][:2] + t_next["sentences"][:1])
        questions.append(
            {
                "id": f"q-{qid}",
                "marks": 10,
                "question": templates_10[i % len(templates_10)].format(topic=t["topic"], term=term, term_b=term_b),
                "topic": t["topic"],
                "difficulty": _pick_diff("hard"),
                "page_reference": f"pp. {t['page']}, {t_next['page']}" if t["page"] != t_next["page"] else f"p. {t['page']}",
                "answer_outline": "Key points to cover: " + (" ".join(outline_sents) if outline_sents else t["text"][:320]),
            }
        )
        qid += 1

    return questions


# ============================================================
# 4. AI QUIZ (MCQ) GENERATOR — Real Exam MCQ Extraction + Clean Concept Quiz
# ============================================================
_BAD_MCQ_SUBJECTS = {
    "it", "this", "that", "these", "those", "there", "here", "what", "which",
    "who", "whom", "whose", "when", "where", "why", "how", "an", "a", "the",
    "one", "two", "three", "four", "some", "many", "most", "each", "every",
    "all", "any", "none", "both", "such", "only", "also", "even", "just",
    "following", "given", "let", "suppose", "consider", "assume", "find",
    "calculate", "determine", "choose", "select", "identify", "state",
    "question", "answer", "option", "options", "statement", "statements",
    "figure", "table", "page", "slide", "value", "sum", "number", "result",
    "example", "note", "part", "section", "carry", "rounded", "probability",
    "event", "jaipur", "guwahati", "bengaluru", "delhi", "mumbai", "chennai",
    "kanpur", "kharagpur", "roorkee", "madras", "bombay", "iisc", "iit",
    "common", "model", "normal", "properties", "values", "system", "data",
    "method", "process", "feature", "features", "layer", "input", "output",
    "training", "testing", "error", "score", "level", "type", "types",
    "dependencies", "concurrent", "folds", "positives", "negatives",
}


def _extract_real_exam_mcqs(
    doc_name: str,
    chunks: list[dict[str, Any]],
    num_questions: int,
    difficulty: str,
) -> list[dict[str, Any]]:
    """
    If the uploaded document is already a question paper (e.g., GATE PYQ PDF),
    extract REAL 4-option (A)(B)(C)(D) MCQs directly instead of generating nonsense cloze prompts!
    """
    from app.subject_analyzer import _split_into_questions, _strip_exam_header

    enriched = [
        {
            "document_id": 0,
            "document_name": doc_name,
            "page_number": c["page_number"],
            "heading": c.get("heading", ""),
            "content": c["content"],
        }
        for c in chunks
    ]
    q_items = _split_into_questions(enriched)
    if len(q_items) < 5:
        return []

    # Check for an explicit official answer key section inside the document
    answer_key_map: dict[int, int] = {}
    letter_to_idx = {"A": 0, "B": 1, "C": 2, "D": 3}
    for c in chunks:
        txt = _strip_exam_header(c["content"])
        if re.search(r"(?:^|\n)\s*(?:official\s+)?(?:answer\s+keys?|key\s+to\s+questions|detailed\s+solutions?)\b", txt, re.IGNORECASE):
            for m in re.finditer(r"(?:^|\n)\s*(?:Q\.?\s*)?(\d{1,3})\s*[:.)\-]\s*\(?([A-D])\)?\b", txt, re.IGNORECASE):
                answer_key_map[int(m.group(1))] = letter_to_idx[m.group(2).upper()]

    extracted: list[dict[str, Any]] = []
    for qi in q_items:
        txt = _strip_exam_header(qi["text"])
        # Must contain all 4 distinct options (A), (B), (C), (D)
        opt_match = re.search(
            r"^(.*?)\(\s*A\s*\)(.*?)\(\s*B\s*\)(.*?)\(\s*C\s*\)(.*?)\(\s*D\s*\)(.*)$",
            txt,
            re.DOTALL,
        )
        if not opt_match:
            continue

        stem = re.sub(r"^Q\s*\.?\s*\d{1,3}\s*[:.)\-]?\s*", "", opt_match.group(1).strip())
        stem = re.sub(r"\s+", " ", stem).strip()
        opt_a = re.sub(r"\s+", " ", opt_match.group(2)).strip()
        opt_b = re.sub(r"\s+", " ", opt_match.group(3)).strip()
        opt_c = re.sub(r"\s+", " ", opt_match.group(4)).strip()
        # Trim option D at newline before any next footer/section or accidental option echo
        opt_d_raw = opt_match.group(5).strip()
        opt_d_raw = re.split(r"\n\s*(?:Q\s*\.?\s*\d+|Data Science|Organizing Institute|Page\s+\d+)|\s*\(\s*A\s*\)\s*", opt_d_raw)[0]
        opt_d = re.sub(r"\s+", " ", opt_d_raw).strip()

        options = [opt_a, opt_b, opt_c, opt_d]
        if len(stem) < 25 or len(stem) > 480:
            continue
        if any(len(o) == 0 or len(o) > 160 or re.search(r"\(\s*[A-C]\s*\)", o) for o in options):
            continue
        if len({o.lower() for o in options}) < 4:
            continue
        # Skip figure-dependent questions whose diagram isn't rendered in text
        if re.search(r"\b(shown in the figure|given figure|figure below|diagram below|following figure)\b", stem, re.IGNORECASE):
            continue

        correct_idx = answer_key_map.get(qi["num"], -1)
        if correct_idx >= 0:
            explanation = (
                f"Official answer from {doc_name} (Q.{qi['num']}, p. {qi['page']}): "
                f"Option {['A','B','C','D'][correct_idx]} ({options[correct_idx]})."
            )
        else:
            explanation = (
                f"Original exam MCQ extracted from {doc_name} (Q.{qi['num']}, p. {qi['page']}). "
                "No official answer key was included in this PDF — connect OpenAI or Gemini in Settings "
                "for automated grading and step-by-step derivations."
            )

        extracted.append(
            {
                "id": f"mcq-q{qi['num']}",
                "question": f"[Q.{qi['num']}] {stem}",
                "options": options,
                "correct_index": correct_idx if correct_idx >= 0 else 0,
                "has_official_key": correct_idx >= 0,
                "explanation": explanation,
                "topic": f"Exam Question Q.{qi['num']}",
                "difficulty": difficulty,
                "page_reference": f"p. {qi['page']}",
            }
        )

    if len(extracted) < 3:
        return []

    rng = random.Random(hash(doc_name + difficulty + str(num_questions)))
    rng.shuffle(extracted)
    selected = extracted[:num_questions]
    # Re-number IDs cleanly while preserving Q.N label
    for idx, q in enumerate(selected, start=1):
        q["id"] = f"mcq-{idx}"
    return selected


def generate_mcq_quiz(
    doc_name: str,
    chunks: list[dict[str, Any]],
    num_questions: int = 6,
    difficulty: str = "medium",
    user_settings: Any = None,
) -> list[dict[str, Any]]:
    full_text = "\n\n".join(_clean_passage(c["content"]) for c in chunks[:30])

    provider, api_key, model_name = _resolve_llm_config(user_settings)
    if provider in ("openai", "gemini"):
        sys_p = (
            "You are EduGuide AI quiz generator. Output valid JSON: "
            "{\"questions\": [{\"id\": str, \"question\": str, \"options\": [str, str, str, str], \"correct_index\": 0|1|2|3, \"explanation\": str, \"topic\": str, \"difficulty\": str, \"page_reference\": str}]}"
        )
        usr_p = (
            f"Document: {doc_name}\n"
            f"Create exactly {num_questions} distinct, high-quality multiple-choice questions with 4 plausible options each at {difficulty} difficulty.\n\nContent:\n{full_text[:12000]}"
        )
        raw = _call_external_llm(provider, api_key, model_name, sys_p, usr_p, json_mode=True)
        parsed = _extract_json_block(raw or "")
        if isinstance(parsed, dict) and isinstance(parsed.get("questions"), list) and len(parsed["questions"]) >= 1:
            return parsed["questions"][:num_questions]

    # FIRST: If the uploaded document is already an exam/PYQ paper, extract its REAL 4-option MCQs!
    exam_mcqs = _extract_real_exam_mcqs(doc_name, chunks, num_questions, difficulty)
    if exam_mcqs:
        return exam_mcqs

    # Otherwise: Build clean, strictly IN-DOCUMENT conceptual MCQs from study notes/textbooks.
    # ZERO hardcoded outside distractors — every option MUST come from the uploaded document itself!
    candidate_items: list[dict[str, Any]] = []
    global_terms = [
        t for t in _extract_key_terms(full_text, limit=50)
        if t.lower().strip() not in _BAD_MCQ_SUBJECTS
        and not re.search(r"[?_()\[\]{}]", t)
        and 4 <= len(t.strip()) <= 36
    ]
    all_headings = list({
        (c.get("heading") or f"Section {c['page_number']}").strip()
        for c in chunks
        if len((c.get("heading") or "").strip()) >= 4
        and "organizing institute" not in (c.get("heading") or "").lower()
    })

    def _extract_mcq_statements(text: str) -> list[str]:
        cleaned = _clean_passage(text)
        sents = _split_sentences(cleaned)
        if len(sents) >= 2:
            return sents
        lines = [ln.strip(" •-*") for ln in cleaned.split("\n") if 35 <= len(ln.strip(" •-*")) <= 240]
        return sents + [ln for ln in lines if ln not in sents]

    for c in chunks:
        heading = _clean_passage((c.get("heading") or f"Page {c['page_number']}").strip())
        # Avoid meaningless generic headings like "Page 1" in concept prompts
        is_generic_heading = bool(re.match(r"^(?:page|slide|section)\s+\d+$", heading, re.IGNORECASE))
        for s in _extract_mcq_statements(c["content"]):
            # Reject exam fragments, blanks, options, questions, boilerplate, or raw code lines
            if (
                len(s) < 42
                or len(s) > 240
                or "?" in s
                or "___" in s
                or re.search(r"\(\s*[A-D]\s*\)", s)
                or re.search(r"\b(rounded off|answer in integer|carry (?:one|two) mark|organizing institute)\b", s, re.IGNORECASE)
                or re.search(r"^(?:if|elif|else|for|while|def|class|return|import|from|try|except|print|yield)\b", s.strip())
                or re.search(r"(?:==|!=|<=|>=|\.append\(|\.setdefault\(|\.pop\(|\.get\(|\[[\"'])", s)
            ):
                continue

            def_match = re.match(
                r"^([A-Z][A-Za-z0-9\s\-]{3,38}?)\s+(?:is defined as|is a|is an|are|refers to|means|represents|enables|measures|guarantees|eliminates|ensures|discourages|divides|splits|prevents)\s+(.+)$",
                s,
            )
            if def_match:
                subject = def_match.group(1).strip()
                predicate = def_match.group(2).strip().rstrip(".")
                subj_words = [w.lower() for w in subject.split()]
                if (
                    len(subj_words) <= 4
                    and subj_words[0] not in _BAD_MCQ_SUBJECTS
                    and subject.lower() not in _BAD_MCQ_SUBJECTS
                    and not re.search(r"\d", subject)
                    and len(predicate) >= 24
                ):
                    candidate_items.append(
                        {
                            "type": "definition",
                            "subject": subject,
                            "predicate": predicate,
                            "sentence": s,
                            "topic": heading,
                            "page": c["page_number"],
                        }
                    )
                    continue

            if not is_generic_heading:
                candidate_items.append(
                    {
                        "type": "concept",
                        "subject": heading,
                        "predicate": s,
                        "sentence": s,
                        "topic": heading,
                        "page": c["page_number"],
                    }
                )

    rng = random.Random(hash(doc_name + str(len(chunks))))
    defs = [x for x in candidate_items if x["type"] == "definition"]
    concepts = [x for x in candidate_items if x["type"] == "concept"]
    rng.shuffle(defs)
    rng.shuffle(concepts)

    ordered = defs + concepts
    questions: list[dict[str, Any]] = []
    used_sentences: set[str] = set()

    for item in ordered:
        if len(questions) >= num_questions:
            break
        q_idx = len(questions) + 1
        sent_key = item["sentence"][:50].lower()
        if sent_key in used_sentences:
            continue
        used_sentences.add(sent_key)

        if item["type"] == "definition":
            correct = item["subject"]
            prompt = f"Which concept best matches this description: \"{item['predicate']}\""

            distractor_pool = [
                t for t in (global_terms + all_headings)
                if t.lower() != correct.lower()
                and t.lower() not in correct.lower()
                and correct.lower() not in t.lower()
                and t.lower().split()[0] not in _BAD_MCQ_SUBJECTS
            ]
            uniq_distractors = []
            seen_d = {correct.lower()}
            for d in distractor_pool:
                dl = d.lower().strip()
                if dl not in seen_d and 4 <= len(d) <= 42:
                    seen_d.add(dl)
                    uniq_distractors.append(d.strip())
            if len(uniq_distractors) < 3:
                continue
            rng.shuffle(uniq_distractors)
            options = [correct] + uniq_distractors[:3]
        else:
            correct_topic = item["topic"]
            prompt = f"According to the study material, which statement accurately describes \"{correct_topic}\"?"

            correct = item["sentence"][:155].rstrip(".,;") + ("..." if len(item["sentence"]) > 155 else "")
            other_sents = [
                c["sentence"][:155].rstrip(".,;") + ("..." if len(c["sentence"]) > 155 else "")
                for c in concepts
                if c["topic"] != correct_topic and c["sentence"][:30] != item["sentence"][:30]
            ]
            uniq_other = list(dict.fromkeys(other_sents))
            if len(uniq_other) < 3:
                continue
            rng.shuffle(uniq_other)
            options = [correct] + uniq_other[:3]

        correct_text = options[0]
        rng.shuffle(options)
        correct_index = options.index(correct_text)

        questions.append(
            {
                "id": f"mcq-{q_idx}",
                "question": prompt,
                "options": options,
                "correct_index": correct_index,
                "explanation": f"From {doc_name} (p. {item['page']}, {item['topic']}): {item['sentence']}",
                "topic": item["topic"],
                "difficulty": difficulty,
                "page_reference": f"p. {item['page']}",
            }
        )

    if len(questions) < min(3, num_questions):
        code_questions = _generate_code_mcqs(doc_name, chunks, num_questions - len(questions), difficulty, start_idx=len(questions) + 1)
        questions.extend(code_questions)

    return questions


def _generate_code_mcqs(
    doc_name: str,
    chunks: list[dict[str, Any]],
    num_questions: int,
    difficulty: str,
    start_idx: int = 1,
) -> list[dict[str, Any]]:
    """Generate meaningful comprehension MCQs when a document is primarily source code."""
    if num_questions <= 0:
        return []

    # Reconstruct page-by-page deduplicated text (chunks may overlap)
    page_lines: dict[int, list[str]] = {}
    for c in chunks:
        p = int(c.get("page_number") or 1)
        bucket = page_lines.setdefault(p, [])
        for raw_ln in (c.get("content") or "").splitlines():
            ln = raw_ln.strip()
            if not ln or re.match(r"^(?:page|slide)\s+\d+$", ln, re.IGNORECASE):
                continue
            if ln not in bucket[-12:]:
                bucket.append(ln)

    full_lines: list[tuple[int, str]] = []
    for p in sorted(page_lines):
        for ln in page_lines[p]:
            full_lines.append((p, ln))

    code_text = "\n".join(ln for _, ln in full_lines)
    if not re.search(r"\b(?:def |class |import |for .+ in |while |elif |return )\b", code_text):
        return []

    rng = random.Random(hash(doc_name + difficulty + str(num_questions) + "code"))
    candidates: list[dict[str, Any]] = []

    # 1. Extract functions: def name(params):
    func_defs: list[tuple[int, str, str]] = []
    for p, ln in full_lines:
        m = re.match(r"^def\s+([A-Za-z_]\w*)\s*\(([^)]*)\)\s*:", ln)
        if m:
            func_defs.append((p, m.group(1), m.group(2).strip()))

    all_func_names = list(dict.fromkeys(f[1] for f in func_defs))
    # Collect other identifiers for distractors if needed
    all_idents = list(dict.fromkeys(re.findall(r"\b([a-z_][a-z0-9_]{3,24})\b", code_text)))

    for p, fname, params in func_defs:
        pool = [n for n in all_func_names if n != fname]
        if len(pool) < 3:
            pool.extend([i for i in all_idents if i != fname and i not in pool])
        if len(pool) >= 3:
            rng.shuffle(pool)
            opts = [fname] + pool[:3]
            if params:
                q_text = f"Which function in {doc_name} accepts the parameter(s) `({params})`?"
                exp = f"On p. {p} of {doc_name}, the function `{fname}({params})` is defined with those parameters."
            else:
                q_text = f"Which zero-argument function is defined in {doc_name} on Page {p}?"
                exp = f"On p. {p} of {doc_name}, `def {fname}():` is defined without parameters."
            candidates.append({
                "question": q_text,
                "options": opts,
                "correct": fname,
                "explanation": exp,
                "topic": f"Function: {fname}",
                "page": p,
            })

    # 2. Extract dictionary literals: dict_name = { "KEY": value, ... }
    dict_matches = re.finditer(
        r"([A-Za-z_]\w*)\s*=\s*\{([^}]{10,400})\}",
        code_text,
        re.MULTILINE,
    )
    for dm in dict_matches:
        dname = dm.group(1)
        body = dm.group(2)
        pairs = re.findall(r'["\']([A-Za-z0-9_]+)["\']\s*:\s*(-?\d+|["\'][^"\']+["\'])', body)
        if len(pairs) >= 4:
            # Find page of dict_name
            d_page = next((p for p, ln in full_lines if dname in ln), 1)
            distinct_vals = list(dict.fromkeys(v for _, v in pairs))
            if len(distinct_vals) >= 4:
                for k, v in pairs[:3]:
                    distractors = [val for val in distinct_vals if val != v]
                    rng.shuffle(distractors)
                    opts = [v] + distractors[:3]
                    candidates.append({
                        "question": f'In the `{dname}` mapping in {doc_name}, what value is assigned to `"{k}"`?',
                        "options": opts,
                        "correct": v,
                        "explanation": f'From {doc_name} (p. {d_page}): in `{dname}`, `"{k}"` is mapped to `{v}`.',
                        "topic": f"Mapping: {dname}",
                        "page": d_page,
                    })

    # 3. Extract variable initializations (var = [] / {} / None / -1 / 0)
    init_matches: list[tuple[int, str, str]] = []
    init_types = {"[]": "An empty list (`[]`)", "{}": "An empty dictionary (`{}`)", "None": "`None`", "-1": "`-1`", "0": "`0`"}
    for p, ln in full_lines:
        m = re.match(r"^([a-z_][a-z0-9_]{2,24})\s*=\s*(\[\]|\{\}|None|-1|0)\s*$", ln)
        if m and m.group(1) not in ("seq", "max_time"):
            init_matches.append((p, m.group(1), m.group(2)))

    for p, vname, vval in init_matches[:5]:
        correct_label = init_types[vval]
        other_labels = [lbl for k, lbl in init_types.items() if k != vval]
        rng.shuffle(other_labels)
        candidates.append({
            "question": f"In {doc_name} (Page {p}), how is `{vname}` initialized before processing?",
            "options": [correct_label] + other_labels[:3],
            "correct": correct_label,
            "explanation": f"From {doc_name} (p. {p}): `{vname} = {vval}` initializes `{vname}`.",
            "topic": "Data Structures & State",
            "page": p,
        })

    # 4. Extract tuple/set membership checks: if var in ("A", "B", ...)
    for p, ln in full_lines:
        m = re.search(r"([A-Za-z_]\w*(?:\[[^\]]+\])?)\s+in\s+\(([^)]{8,120})\)", ln)
        if m:
            lhs = m.group(1)
            items = re.findall(r'["\']([^"\']+)["\']', m.group(2))
            if len(items) >= 2:
                # Find other string literals in code for distractors
                other_lits = list(dict.fromkeys(
                    s for s in re.findall(r'["\']([A-Z_]{2,20})["\']', code_text)
                    if s not in items
                ))
                if len(other_lits) >= 3:
                    correct_item = items[0]
                    rng.shuffle(other_lits)
                    candidates.append({
                        "question": f"In {doc_name} (Page {p}), which value is checked in `{lhs} in (...)`?",
                        "options": [correct_item] + other_lits[:3],
                        "correct": correct_item,
                        "explanation": f"From {doc_name} (p. {p}): `{ln}` checks against {', '.join(items)}.",
                        "topic": "Control Flow",
                        "page": p,
                    })

    # 5. Extract comment-annotated steps: # <comment> followed by a code line
    for idx, (p, ln) in enumerate(full_lines[:-1]):
        if ln.startswith("#"):
            comment = ln.lstrip("# ").strip()
            if 12 <= len(comment) <= 90:
                next_ln = full_lines[idx + 1][1]
                if next_ln and not next_ln.startswith("#") and len(next_ln) >= 8:
                    other_code = [
                        oln for _, oln in full_lines
                        if oln != next_ln and not oln.startswith("#") and 10 <= len(oln) <= 75 and oln[:15] != next_ln[:15]
                    ]
                    other_code = list(dict.fromkeys(other_code))
                    if len(other_code) >= 3 and len(next_ln) <= 75:
                        rng.shuffle(other_code)
                        candidates.append({
                            "question": f'In {doc_name} (Page {p}), which line directly begins the step "{comment}"?',
                            "options": [next_ln] + other_code[:3],
                            "correct": next_ln,
                            "explanation": f'From {doc_name} (p. {p}): under `# {comment}`, the code starts with `{next_ln}`.',
                            "topic": comment,
                            "page": p,
                        })

    # 6. Extract module imports
    imports = []
    for p, ln in full_lines:
        m = re.match(r"^(?:import|from)\s+([A-Za-z_][\w.]*)", ln)
        if m:
            imports.append((p, m.group(1)))
    std_libs = ["sys", "os", "math", "json", "collections", "heapq", "itertools", "re"]
    for p, mod in imports[:2]:
        distractors = [s for s in std_libs if s != mod]
        rng.shuffle(distractors)
        candidates.append({
            "question": f"Which Python module is imported in {doc_name} (Page {p})?",
            "options": [mod] + distractors[:3],
            "correct": mod,
            "explanation": f"From {doc_name} (p. {p}): `{mod}` is imported at the top of the script.",
            "topic": "Imports & Setup",
            "page": p,
        })

    # Deduplicate by question text, shuffle, and format
    seen_q: set[str] = set()
    unique_cands: list[dict[str, Any]] = []
    for c in candidates:
        qk = c["question"].lower()
        if qk not in seen_q:
            seen_q.add(qk)
            unique_cands.append(c)

    rng.shuffle(unique_cands)
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(unique_cands[:num_questions], start=start_idx):
        opts = list(item["options"])
        rng.shuffle(opts)
        out.append({
            "id": f"mcq-{idx}",
            "question": item["question"],
            "options": opts,
            "correct_index": opts.index(item["correct"]),
            "explanation": item["explanation"],
            "topic": item["topic"],
            "difficulty": difficulty,
            "page_reference": f"p. {item['page']}",
        })
    return out
