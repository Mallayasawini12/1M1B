import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Optional
import zlib

try:
    import faiss  # type: ignore
    import numpy as np  # type: ignore
    from sklearn.feature_extraction.text import HashingVectorizer  # type: ignore
    _HAS_FAISS = True
except ImportError:
    faiss = None  # type: ignore
    np = None  # type: ignore
    HashingVectorizer = None  # type: ignore
    _HAS_FAISS = False

from app.config import VECTOR_DIR

EMBEDDING_DIM = 1024

_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "what", "which", "who", "whom",
    "this", "that", "these", "those", "am", "it", "its", "as", "if", "then",
    "than", "so", "can", "could", "will", "would", "shall", "should", "may",
    "might", "must", "about", "into", "over", "after", "before", "between",
    "explain", "define", "describe", "tell", "me", "give", "notes", "please",
    "document", "file", "pdf", "ppt", "pptx", "docx", "how", "why", "when",
    "where", "solution", "solve", "answer", "find", "show", "get", "provide",
    "help", "need", "want", "understand", "something", "anything", "everything",
    "does", "mean", "meaning", "difference", "compare", "list", "write", "make",
}

_ACRONYM_EXPANSIONS = {
    "ai": ["artificial", "intelligence"],
    "ml": ["machine", "learning"],
    "dl": ["deep", "learning"],
    "nlp": ["natural", "language", "processing"],
    "pca": ["principal", "component"],
    "svm": ["support", "vector"],
    "knn": ["nearest", "neighbor"],
    "dbms": ["database", "management"],
    "rdbms": ["relational", "database"],
    "os": ["operating", "system"],
    "pcb": ["process", "control", "block"],
    "sql": ["structured", "query"],
    "cpu": ["central", "processing"],
    "nn": ["neural", "network"],
    "rag": ["retrieval", "augmented"],
}

# Matches common repeating PDF running headers like "Page 31 of 41" or "Organizing Institute: ..."
_HEADER_NOISE_RE = re.compile(
    r"(?:page\s+\d+\s+of\s+\d+|organizing\s+institute\s*:[^\n]*)",
    re.IGNORECASE,
)


def strip_boilerplate_headers(text: str) -> str:
    cleaned = unicodedata.normalize("NFKC", text)
    cleaned = _HEADER_NOISE_RE.sub("", cleaned)
    # Remove duplicate blank lines
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def tokenize_query(text: str) -> list[str]:
    """Tokenize preserving numbers and short technical terms (e.g., Q3, L1, L2, OS, AI)."""
    raw = re.findall(r"[a-zA-Z0-9]+(?:\.[0-9]+)?", text.lower())
    tokens: list[str] = []
    for t in raw:
        t_clean = t.strip(".")
        if not t_clean:
            continue
        if t_clean in _STOPWORDS:
            continue
        # Keep numbers and 2+ char technical tokens
        if t_clean.isdigit() or len(t_clean) >= 2:
            tokens.append(t_clean)
    return tokens


class FaissRAGStore:
    """
    Persistent FAISS vector store with L2-normalized hybrid hashing embeddings
    + IDF-weighted lexical BM25-style reranking for accurate, fast, offline-ready RAG retrieval.
    """

    def __init__(self, persist_dir: Path = VECTOR_DIR):
        self.persist_dir = persist_dir
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.persist_dir / "eduguide.faiss"
        self.meta_path = self.persist_dir / "metadata.json"

        self.metadata: list[dict[str, Any]] = []
        self._sparse_vecs: list[dict[int, float]] = []

        if _HAS_FAISS:
            self.vectorizer = HashingVectorizer(
                n_features=EMBEDDING_DIM,
                ngram_range=(1, 2),
                alternate_sign=False,
                norm="l2",
                lowercase=True,
                stop_words="english",
            )
            self.index: Any = faiss.IndexFlatIP(EMBEDDING_DIM)
        else:
            self.vectorizer = None
            self.index = None
        self._load()

    def _pure_embed(self, text: str) -> dict[int, float]:
        cleaned = (strip_boilerplate_headers(text) or text).lower()
        toks = [t for t in re.findall(r"[a-z0-9]+", cleaned) if t not in _STOPWORDS and len(t) >= 2]
        grams = list(toks) + [f"{toks[i]} {toks[i+1]}" for i in range(len(toks) - 1)]
        counts: dict[int, float] = {}
        for g in grams:
            bucket = zlib.crc32(g.encode("utf-8")) % EMBEDDING_DIM
            counts[bucket] = counts.get(bucket, 0.0) + 1.0
        norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
        return {k: v / norm for k, v in counts.items()}

    def _load(self) -> None:
        if _HAS_FAISS and self.index_path.exists() and self.meta_path.exists():
            try:
                self.index = faiss.read_index(str(self.index_path))
                self.metadata = json.loads(self.meta_path.read_text(encoding="utf-8"))
                if self.index.ntotal != len(self.metadata):
                    self.index = faiss.IndexFlatIP(EMBEDDING_DIM)
                    self.metadata = []
            except Exception:
                self.index = faiss.IndexFlatIP(EMBEDDING_DIM)
                self.metadata = []
        elif not _HAS_FAISS and self.meta_path.exists():
            try:
                self.metadata = json.loads(self.meta_path.read_text(encoding="utf-8"))
                self._sparse_vecs = [
                    self._pure_embed(f"{m.get('heading', '')}. {m['content']}")
                    for m in self.metadata
                ]
            except Exception:
                self.metadata = []
                self._sparse_vecs = []

    def _save(self) -> None:
        if _HAS_FAISS and self.index is not None:
            faiss.write_index(self.index, str(self.index_path))
        self.meta_path.write_text(json.dumps(self.metadata, ensure_ascii=False), encoding="utf-8")

    def _embed(self, texts: list[str]) -> Any:
        if not texts:
            return np.empty((0, EMBEDDING_DIM), dtype="float32")
        cleaned = [strip_boilerplate_headers(t) or t for t in texts]
        mat = self.vectorizer.transform(cleaned).toarray().astype("float32")
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return mat / norms

    def add_document_chunks(
        self,
        user_id: int,
        document_id: int,
        document_name: str,
        chunks: list[dict[str, Any]],
    ) -> None:
        if not chunks:
            return
        self.remove_document(document_id, persist=False)

        texts = [f"{c.get('heading', '')}. {c['content']}" for c in chunks]
        if _HAS_FAISS:
            vectors = self._embed(texts)
            self.index.add(vectors)
        else:
            self._sparse_vecs.extend(self._pure_embed(t) for t in texts)
        for c in chunks:
            self.metadata.append(
                {
                    "user_id": user_id,
                    "document_id": document_id,
                    "document_name": document_name,
                    "chunk_index": c["chunk_index"],
                    "page_number": c["page_number"],
                    "heading": c.get("heading", ""),
                    "content": c["content"],
                }
            )
        self._save()

    def remove_document(self, document_id: int, persist: bool = True) -> None:
        kept = [m for m in self.metadata if m["document_id"] != document_id]
        if len(kept) == len(self.metadata):
            return
        self.metadata = kept
        if _HAS_FAISS:
            self.index = faiss.IndexFlatIP(EMBEDDING_DIM)
            if kept:
                texts = [f"{m.get('heading', '')}. {m['content']}" for m in kept]
                vectors = self._embed(texts)
                self.index.add(vectors)
        else:
            self._sparse_vecs = [
                self._pure_embed(f"{m.get('heading', '')}. {m['content']}")
                for m in kept
            ]
        if persist:
            self._save()

    def _token_matches_doc(self, qt: str, doc_tokens: set[str], doc_text: str) -> bool:
        if qt in doc_tokens:
            return True
        if qt in _ACRONYM_EXPANSIONS:
            if all(exp in doc_text for exp in _ACRONYM_EXPANSIONS[qt]):
                return True
        if len(qt) >= 5:
            stem = qt[:5]
            if any(dt.startswith(stem) and abs(len(dt) - len(qt)) <= 5 for dt in doc_tokens):
                return True
        return False

    def _bm25_idf_score(
        self,
        q_tokens: list[str],
        raw_query: str,
        text: str,
        idf_map: dict[str, float],
        avg_len: float,
    ) -> tuple[float, float, int]:
        """Returns (bm25_norm_score, token_coverage_ratio, matched_count)."""
        if not q_tokens:
            return (0.0, 0.0, 0)
        cleaned = strip_boilerplate_headers(text).lower()
        doc_tokens = re.findall(r"[a-zA-Z0-9]+", cleaned)
        doc_tok_set = set(doc_tokens)
        doc_len = max(len(doc_tokens), 1)
        tf_counts = Counter(doc_tokens)

        k1 = 1.4
        b = 0.75
        score = 0.0
        max_possible = 0.0
        matched_count = 0
        uniq_q = list(dict.fromkeys(q_tokens))

        for qt in uniq_q:
            idf = idf_map.get(qt, 1.0)
            max_possible += idf
            tf = tf_counts.get(qt, 0)
            matched = tf > 0
            if not matched and qt in _ACRONYM_EXPANSIONS:
                if all(exp in cleaned for exp in _ACRONYM_EXPANSIONS[qt]):
                    matched = True
                    tf = 1
            if not matched and len(qt) >= 5:
                stem = qt[:5]
                tf = sum(
                    cnt for tok, cnt in tf_counts.items()
                    if tok.startswith(stem) and abs(len(tok) - len(qt)) <= 5
                )
                matched = tf > 0
            if matched:
                matched_count += 1
                denom = tf + k1 * (1 - b + b * (doc_len / max(avg_len, 1.0)))
                score += idf * ((tf * (k1 + 1)) / denom)

        norm_score = score / max(max_possible, 1.0)
        coverage = matched_count / max(len(uniq_q), 1)
        q_strip = raw_query.lower().strip()
        if len(q_strip) > 6 and q_strip in cleaned:
            norm_score += 0.35
        return (min(1.0, norm_score), coverage, matched_count)

    def search(
        self,
        user_id: int,
        query: str,
        top_k: int = 5,
        document_ids: Optional[list[int]] = None,
    ) -> list[dict[str, Any]]:
        if (_HAS_FAISS and (self.index is None or self.index.ntotal == 0)) or not self.metadata:
            return []

        allowed_docs = set(document_ids) if document_ids else None
        user_pool = [
            m for m in self.metadata
            if m["user_id"] == user_id and (allowed_docs is None or m["document_id"] in allowed_docs)
        ]
        if not user_pool:
            return []

        q_tokens = tokenize_query(query)
        uniq_q = list(dict.fromkeys(q_tokens))
        if not uniq_q:
            return []

        df_counts: dict[str, int] = {t: 0 for t in uniq_q}
        total_len = 0
        for meta in user_pool:
            txt = strip_boilerplate_headers(f"{meta.get('heading', '')} {meta['content']}").lower()
            tok_set = set(re.findall(r"[a-zA-Z0-9]+", txt))
            total_len += max(len(tok_set), 1)
            for t in df_counts:
                if self._token_matches_doc(t, tok_set, txt):
                    df_counts[t] += 1

        n_docs = max(len(user_pool), 1)
        avg_len = total_len / n_docs
        idf_map = {
            t: math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            for t, df in df_counts.items()
        }

        # Strict Corpus-Level Grounding Gate:
        # Compute how many distinct query terms actually exist ANYWHERE in the scoped documents!
        present_in_corpus = {t for t, df in df_counts.items() if df > 0}
        corpus_coverage = len(present_in_corpus) / max(len(uniq_q), 1)
        if len(uniq_q) == 1 and len(present_in_corpus) < 1:
            return []
        if len(uniq_q) == 2 and len(present_in_corpus) < 2:
            # Allow 2-term query only if 1 very distinctive word matches with high semantic score
            # Wait: strict mode — reject if a major noun is totally absent (e.g. "pizza recipe", "reducing fat")
            return []
        if len(uniq_q) >= 3 and corpus_coverage < 0.6:
            return []

        # Dense FAISS search (or pure-Python sparse cosine search when faiss is omitted)
        if _HAS_FAISS and self.index is not None:
            q_vec = self._embed([query])
            search_k = min(self.index.ntotal, max(top_k * 20, 80))
            scores_mat, indices_mat = self.index.search(q_vec, search_k)
            paired = list(zip(scores_mat[0], indices_mat[0]))
        else:
            q_sparse = self._pure_embed(query)
            scored: list[tuple[float, int]] = []
            for idx, vec in enumerate(self._sparse_vecs):
                dot = sum(q_sparse[b] * vec[b] for b in q_sparse if b in vec)
                scored.append((dot, idx))
            scored.sort(key=lambda x: x[0], reverse=True)
            paired = scored[: max(top_k * 20, 80)]

        candidates: list[dict[str, Any]] = []
        for raw_score, idx in paired:
            if idx < 0 or idx >= len(self.metadata):
                continue
            meta = self.metadata[idx]
            if meta["user_id"] != user_id:
                continue
            if allowed_docs is not None and meta["document_id"] not in allowed_docs:
                continue

            vec_score = max(0.0, float(raw_score))
            bm25_score, coverage, matched_count = self._bm25_idf_score(
                q_tokens,
                query,
                f"{meta.get('heading', '')} {meta['content']}",
                idf_map,
                avg_len,
            )

            # Per-chunk strict grounding threshold
            if len(uniq_q) == 1 and matched_count < 1:
                continue
            if len(uniq_q) == 2 and matched_count < 1:
                continue
            if len(uniq_q) >= 3 and coverage < 0.5:
                continue

            hybrid = round(0.42 * vec_score + 0.58 * bm25_score, 4)
            if not math.isfinite(hybrid):
                hybrid = 0.0
            candidates.append(
                {
                    **meta,
                    "score": hybrid,
                    "vec_score": vec_score,
                    "kw_score": bm25_score,
                    "coverage": coverage,
                }
            )

        if not candidates:
            return []

        candidates.sort(key=lambda x: (x["coverage"], x["score"]), reverse=True)

        top_score = candidates[0]["score"]
        if top_score < 0.22:
            return []

        min_threshold = max(0.18, top_score * 0.40)

        results: list[dict[str, Any]] = []
        seen_sigs: set[str] = set()
        for item in candidates:
            if results and item["score"] < min_threshold:
                continue
            sig = re.sub(r"\W+", "", strip_boilerplate_headers(item["content"]).lower())[:90]
            if sig in seen_sigs:
                continue
            seen_sigs.add(sig)
            results.append(item)
            if len(results) >= top_k:
                break

        return results


rag_store = FaissRAGStore()
