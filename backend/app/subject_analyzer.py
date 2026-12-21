import re
import unicodedata
from typing import Any

# Grounded, high-precision academic subject/topic keyword taxonomy.
# Avoids ambiguous everyday English words like "from ", "where ", "mean", "max is", "mode", "lock".
SUBJECT_TAXONOMY: list[tuple[str, list[str]]] = [
    (
        "General Aptitude (Verbal, Quantitative & Spatial)",
        [
            "general aptitude", "verbosity", "brevity", "insolence", "analogous",
            "fills the blank", "choose the word", "three-digit number", "pieces of a puzzle",
            "circle of radius", "infinite series", "dairy farming", "based on the given passage",
            "based only on the above sentence", "parted __ the door", "sponsor his next movie",
            "grammatically", "synonym", "antonym", "syllogism", "folded", "mirror image",
        ],
    ),
    (
        "Probability & Statistics",
        [
            "random variable", "probability", "conditional probability", "bayes",
            "bernoulli", "binomial", "poisson", "normal distribution", "normal(",
            "gaussian", "uniform(", "uniform distribution", "exponential distribution",
            "variance of", "covariance", "correlation coefficient", "standard deviation",
            "expected value", "expectation", "maximum likelihood", "mle",
            "cumulative distribution", "probability density", "independent random",
            "fair coin", "fair dice", "hypothesis test", "p-value", "confidence interval",
            "chi-square", "sample variance", "random sample", "randomly chosen",
        ],
    ),
    (
        "Linear Algebra",
        [
            "eigenvalue", "eigenvector", "determinant", "rank of the matrix",
            "null space", "column space", "orthogonal", "orthonormal", "singular value",
            "svd", "identity matrix", "invertible", "transpose", "positive definite",
            "positive semi-definite", "vector space", "linearly independent", "inner product",
            "projection matrix", "characteristic polynomial", "lu decomposition",
            "subspace", "quadratic form", "symmetric matrix", "be a matrix",
            "diagonalizable", "trace of",
        ],
    ),
    (
        "Calculus & Optimization",
        [
            "derivative", "differentiable", "partial derivative", "gradient descent",
            "stochastic gradient", "convex function", "concave", "taylor series",
            "local minimum", "global minimum", "lagrange multiplier", "hessian",
            "jacobian", "saddle point", "objective function", "minimized",
            "maximized", "learning rate", "stationary point", "continuous function",
        ],
    ),
    (
        "Machine Learning",
        [
            "supervised learning", "unsupervised learning", "reinforcement learning",
            "linear regression", "logistic regression", "ridge regression",
            "lasso", "regularization", "regularizer", "overfitting", "underfitting",
            "cross-validation", "k-fold", "classification problem", "clustering",
            "k-means", "hierarchical clustering", "principal component", "pca",
            "dimensionality reduction", "support vector", "svm", "decision tree",
            "random forest", "naive bayes", "k-nearest", "knn", "neural network",
            "multi-layer perceptron", "perceptron", "hidden layer", "activation function",
            "backpropagation", "softmax", "information gain", "gini impurity",
            "f1-score", "precision and recall", "confusion matrix", "feature space",
            "training set", "hyperparameter", "loss function", "kernel", "boosting",
            "bagging", "bias of the model", "variance in predictions",
        ],
    ),
    (
        "Artificial Intelligence & Search",
        [
            "minimax", "alpha-beta", "optimal strategies throughout the game",
            "heuristic", "a* search", "breadth-first search", "depth-first search",
            "best-first search", "greedy best-first", "admissible heuristic",
            "consistent heuristic", "game tree", "adversarial search",
            "propositional logic", "first-order logic", "predicate logic",
            "inference engine", "expert system", "knowledge base", "bayesian network",
            "markov decision", "mdp", "constraint satisfaction", "tautology",
            "satisfiable", "modus ponens", "state space search",
        ],
    ),
    (
        "Programming, Data Structures & Algorithms",
        [
            "python program", "def fun(", "sorted array", "binary search",
            "merge sort", "quick sort", "insertion sort", "bubble sort",
            "min-heap", "max-heap", "hash table", "linked list", "binary tree",
            "binary search tree", "avl tree", "dijkstra", "kruskal", "prim's",
            "minimum spanning tree", "topological sort", "dynamic programming",
            "greedy algorithm", "recursive binary", "time complexity",
            "space complexity", "big-o", "asymptotic", "divide and conquer",
            "data structure", "preorder", "inorder", "postorder", "traversal",
            "python", "adjacency",
        ],
    ),
    (
        "Database Management Systems (DBMS) & SQL",
        [
            "relational database", "rdbms", "dbms", "b+ tree", "b-tree",
            "node pointer", "data record pointer", "sql query", "sql",
            "select accno", "group by", "tuple relational calculus",
            "relational algebra", "er model", "entities e1", "multi-valued attribute",
            "primary key", "foreign key", "candidate key", "composite key",
            "normalization", "1nf", "2nf", "3nf", "bcnf", "functional dependency",
            "transitive dependency", "partial dependency", "database transaction",
            "acid properties", "atomicity", "durability", "serializability",
            "concurrency control", "data warehouse", "olap", "star schema",
        ],
    ),
    (
        "Operating Systems",
        [
            "operating system", "process control block", "pcb", "cpu scheduling",
            "round robin", "fcfs", "sjf", "priority scheduling", "context switch",
            "deadlock", "coffman", "mutual exclusion", "hold and wait", "no preemption",
            "circular wait", "banker's algorithm", "virtual memory", "paging",
            "page table", "page fault", "thrashing", "semaphore", "mutex",
            "segmentation", "tlb", "file system", "inode", "disk scheduling",
        ],
    ),
    (
        "Computer Networks",
        [
            "tcp", "udp", "ip address", "subnet", "cidr", "routing protocol",
            "osi model", "http", "dns", "arp", "dhcp", "sliding window",
            "congestion control", "ethernet", "mac address",
        ],
    ),
    (
        "Discrete Mathematics & Logic",
        [
            "truth table", "bijection", "injection", "surjection",
            "equivalence relation", "partial order", "poset", "combinatorics",
            "permutation", "pigeonhole", "recurrence relation", "non-empty subset",
            "graph theory", "chromatic number", "planar graph", "eulerian",
            "hamiltonian", "divisible by", "propositional", "logical",
        ],
    ),
]


def _normalize_text(text: str) -> str:
    """Convert Unicode mathematical italics/bold (e.g., 𝐵𝑒𝑟𝑛𝑜𝑢𝑙𝑙𝑖) to plain ASCII text."""
    return unicodedata.normalize("NFKC", text)


def _strip_exam_header(text: str) -> str:
    t = _normalize_text(text)
    t = re.sub(r"Data\s+Science\s*(?:&|and)\s*Artificial\s+Intelligence\s*\(DA\)", " ", t, flags=re.IGNORECASE)
    t = re.sub(r"Organizing\s+Institute\s*:[^\n]*", " ", t, flags=re.IGNORECASE)
    t = re.sub(r"Page\s+\d+\s+of\s+\d+", " ", t, flags=re.IGNORECASE)
    return t


def _merge_overlapping_text(prev: str, nxt: str, max_overlap: int = 240) -> str:
    """Remove chunk-size overlap tail/head duplication when reconstructing a full document."""
    if not prev:
        return nxt
    tail = prev[-max_overlap:]
    max_k = min(len(tail), len(nxt))
    for k in range(max_k, 24, -1):
        if tail.endswith(nxt[:k]):
            return prev + nxt[k:]
    return prev + "\n" + nxt


def _split_into_questions(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_doc: dict[int, list[dict[str, Any]]] = {}
    for c in chunks:
        by_doc.setdefault(c["document_id"], []).append(c)

    items: list[dict[str, Any]] = []
    q_marker = re.compile(
        r"(?<![–\-])\bQ\s*\.?\s*(\d{1,3})\b(?!\s*[–\-]\s*Q\.?\s*\d+)(?:\s*[:.)\-]|\s+)"
    )
    range_re = re.compile(r"^(?:carry\s+(?:one|two|three|1|2|3)\s+marks?\s+each|marks?\s+each)", re.IGNORECASE)

    for _, d_chunks in by_doc.items():
        pieces: list[tuple[int, int, int]] = []
        full_text = ""
        for c in d_chunks:
            txt = _strip_exam_header(c["content"])
            prev_len = len(full_text)
            full_text = _merge_overlapping_text(full_text, txt)
            pieces.append((prev_len, len(full_text), c["page_number"]))

        def page_at(offset: int) -> int:
            for s, e, p in pieces:
                if s <= offset < e:
                    return p
            return d_chunks[0]["page_number"]

        matches: list[tuple[int, int]] = []
        seen_q: set[int] = set()
        for m in q_marker.finditer(full_text):
            qnum = int(m.group(1))
            before = full_text[max(0, m.start() - 10):m.start()]
            if re.search(r"(?:[–\-]|to|from|using|in|see|refer|of)\s*$", before, re.IGNORECASE):
                continue
            after = full_text[m.end():m.end() + 45].strip()
            if range_re.match(after):
                continue
            if qnum not in seen_q:
                seen_q.add(qnum)
                matches.append((m.start(), qnum))

        for idx, (start, qnum) in enumerate(matches):
            end = matches[idx + 1][0] if idx + 1 < len(matches) else len(full_text)
            q_txt = full_text[start:min(end, start + 1500)].strip()
            items.append({"num": qnum, "page": page_at(start), "text": q_txt})

    return items


def _kw_in_text(kw: str, text_lower: str) -> bool:
    k = kw.strip().lower()
    if re.match(r"^[a-z0-9]+$", k) and len(k) <= 4:
        return bool(re.search(rf"\b{re.escape(k)}\b", text_lower))
    return k in text_lower


def analyze_document_subjects(
    scoped_docs: list[dict[str, Any]],
    all_chunks: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    if not scoped_docs or not all_chunks:
        return "**I don't know.** No readable documents are currently selected.", []

    sections_md: list[str] = []
    citations: list[dict[str, Any]] = []

    for d in scoped_docs[:3]:
        d_chunks = [c for c in all_chunks if c["document_id"] == d["id"]]
        if not d_chunks:
            continue

        q_items = _split_into_questions(d_chunks)
        is_exam = len(q_items) >= 5
        full_lower = "\n".join(_strip_exam_header(c["content"]) for c in d_chunks).lower()

        found_subjects: list[dict[str, Any]] = []
        for subj_name, keywords in SUBJECT_TAXONOMY:
            matched_kws = [kw.strip() for kw in keywords if _kw_in_text(kw, full_lower)]
            specific_multi = [k for k in matched_kws if " " in k and len(k) >= 9]
            if len(matched_kws) < 2 and len(specific_multi) < 1:
                continue

            if is_exam:
                q_refs = [
                    qi["num"]
                    for qi in q_items
                    if any(_kw_in_text(kw, qi["text"].lower()) for kw in keywords)
                ]
                if not q_refs:
                    continue
                found_subjects.append(
                    {
                        "name": subj_name,
                        "count": len(q_refs),
                        "refs": q_refs,
                        "keywords": matched_kws[:5],
                        "is_exam": True,
                    }
                )
            else:
                p_refs = sorted(
                    {
                        c["page_number"]
                        for c in d_chunks
                        if any(_kw_in_text(k, _strip_exam_header(c["content"]).lower()) for k in matched_kws)
                    }
                )
                if not p_refs:
                    continue
                found_subjects.append(
                    {
                        "name": subj_name,
                        "count": len(p_refs),
                        "refs": p_refs,
                        "keywords": matched_kws[:5],
                        "is_exam": False,
                    }
                )

        found_subjects.sort(key=lambda x: x["count"], reverse=True)

        if not found_subjects:
            sections_md.append(
                f"### Subjects Detected in `{d['filename']}`\n"
                f"I could not confidently map `{d['filename']}` ({d['page_count']} pages) to a standard syllabus category. "
                "Try asking *\"Explain about the file\"* for raw headings and key terms."
            )
            continue

        lines = [
            f"### Subjects & Topics in `{d['filename']}`",
            f"Analyzed **{d['page_count']} pages**"
            + (f" and **{len(q_items)} questions** (`Q.{q_items[0]['num']}–Q.{q_items[-1]['num']}`):" if is_exam else ":"),
            "",
        ]
        for idx, s in enumerate(found_subjects, start=1):
            if s["is_exam"]:
                ref_list = ", ".join(f"Q.{n}" for n in s["refs"][:12])
                extra = f" (+{len(s['refs']) - 12} more)" if len(s["refs"]) > 12 else ""
                lines.append(f"- **{idx}. {s['name']}** — {s['count']} question(s): {ref_list}{extra}")
            else:
                ref_list = ", ".join(f"p. {n}" for n in s["refs"][:12])
                lines.append(f"- **{idx}. {s['name']}** — covered on {ref_list}")
            lines.append(f"  - *Matched terms:* {', '.join(s['keywords'])}")

        sections_md.append("\n".join(lines))
        citations.append(
            {
                "document_id": d["id"],
                "document_name": d["filename"],
                "page_number": d_chunks[0]["page_number"],
                "heading": "Subjects & Topics Analysis",
                "snippet": f"Detected {len(found_subjects)} subject area(s) across {d['page_count']} pages"
                + (f" and {len(q_items)} questions." if is_exam else "."),
                "score": 1.0,
            }
        )

    tips = (
        "\n\n**Ask next:** *\"List all SQL questions\"*, *\"Show questions about probability\"*, "
        "or *\"Show me Question 44\"*."
    )
    return "\n\n".join(sections_md) + tips, citations


def find_questions_by_topic(
    topic_query: str,
    scoped_docs: list[dict[str, Any]],
    all_chunks: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    cleaned_topic = re.sub(
        r"\b(show|list|find|give|get|all|the|me|questions?|ques|problems?|from|about|on|related|to|in|this|file|pdf|document|which|are|of|for)\b",
        " ",
        topic_query,
        flags=re.IGNORECASE,
    )
    topic_terms = [t for t in re.findall(r"[a-zA-Z0-9+]+", cleaned_topic.lower()) if len(t) >= 2]
    if not topic_terms:
        return "", []

    expanded = set(topic_terms)
    for subj_name, kws in SUBJECT_TAXONOMY:
        if any(t in subj_name.lower() for t in topic_terms if len(t) >= 3):
            for kw in kws:
                expanded.add(kw.strip().lower())

    hits: list[dict[str, Any]] = []
    for d in scoped_docs[:3]:
        d_chunks = [c for c in all_chunks if c["document_id"] == d["id"]]
        q_items = _split_into_questions(d_chunks)
        if len(q_items) < 3:
            continue
        for qi in q_items:
            ql = qi["text"].lower()
            matched = [term for term in expanded if _kw_in_text(term, ql)]
            direct = any(_kw_in_text(t, ql) for t in topic_terms)
            if direct or (len(matched) >= 2 and any(t in subj.lower() for t in topic_terms for subj, _ in SUBJECT_TAXONOMY)):
                if not matched:
                    continue
                preview = re.sub(r"\s+", " ", qi["text"])[:165].strip()
                hits.append(
                    {
                        "doc_id": d["id"],
                        "doc_name": d["filename"],
                        "num": qi["num"],
                        "page": qi["page"],
                        "preview": preview,
                        "score": (10 if direct else 0) + len(matched),
                    }
                )

    if not hits:
        doc_label = ", ".join(f"`{d['filename']}`" for d in scoped_docs[:3]) or "your uploaded documents"
        return (
            f"**I don't know.** No questions related to **{' '.join(topic_terms)}** were found in {doc_label}.",
            [],
        )

    hits.sort(key=lambda x: (-x["score"], x["num"]))
    shown = hits[:12]
    lines = [
        f"### Questions Related to *{' '.join(topic_terms).title()}* ({len(hits)} found)",
        "",
    ]
    for h in shown:
        lines.append(f"- **Q.{h['num']} (`{h['doc_name']}`, p. {h['page']}):** {h['preview']}...")
    if len(hits) > len(shown):
        lines.append(f"\n*Showing top {len(shown)} of {len(hits)} matching questions.*")
    lines.append("\nAsk *\"Show me Question X\"* to view any question in full with its options.")

    citations = [
        {
            "document_id": h["doc_id"],
            "document_name": h["doc_name"],
            "page_number": h["page"],
            "heading": f"Question {h['num']}",
            "snippet": h["preview"],
            "score": 1.0,
        }
        for h in shown[:5]
    ]
    return "\n".join(lines), citations
