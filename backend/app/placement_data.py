import re
from typing import Any

# ============================================================
# APTITUDE & REASONING PRACTICE BANK (with step-by-step solutions)
# ============================================================
APTITUDE_QUESTIONS: list[dict[str, Any]] = [
    # Quantitative Aptitude
    {
        "id": "apt-q1",
        "category": "Quantitative",
        "difficulty": "easy",
        "question": "A train 150 m long passes a pole in 15 seconds. What is its speed in km/h?",
        "options": ["30 km/h", "36 km/h", "45 km/h", "54 km/h"],
        "correct_index": 1,
        "explanation": "Speed = 150 / 15 = 10 m/s. Convert to km/h: 10 × (18 / 5) = 36 km/h.",
    },
    {
        "id": "apt-q2",
        "category": "Quantitative",
        "difficulty": "easy",
        "question": "A can complete a piece of work in 12 days and B in 18 days. Working together, how many days will they take?",
        "options": ["6.5 days", "7.2 days", "8 days", "9 days"],
        "correct_index": 1,
        "explanation": "Combined 1-day work = 1/12 + 1/18 = 5/36. Total days = 36/5 = 7.2 days.",
    },
    {
        "id": "apt-q3",
        "category": "Quantitative",
        "difficulty": "medium",
        "question": "If the price of a product increases by 25%, by what percentage must consumption decrease to keep expenditure constant?",
        "options": ["15%", "20%", "25%", "30%"],
        "correct_index": 1,
        "explanation": "Reduction = [R / (100 + R)] × 100 = (25 / 125) × 100 = 20%.",
    },
    {
        "id": "apt-q4",
        "category": "Quantitative",
        "difficulty": "medium",
        "question": "The average age of 5 students is 20 years. When a teacher joins, the average increases by 3 years. What is the teacher's age?",
        "options": ["35 years", "38 years", "40 years", "43 years"],
        "correct_index": 1,
        "explanation": "Sum of 5 students = 100. Sum of 6 people = 6 × 23 = 138. Teacher's age = 138 − 100 = 38 years.",
    },
    {
        "id": "apt-q5",
        "category": "Quantitative",
        "difficulty": "hard",
        "question": "In how many ways can 4 boys and 3 girls be seated in a row such that all 3 girls always sit together?",
        "options": ["144", "504", "720", "1440"],
        "correct_index": 2,
        "explanation": "Treat the 3 girls as 1 unit → 5 units arranged in 5! = 120 ways. Within the unit, girls arrange in 3! = 6 ways. Total = 120 × 6 = 720.",
    },
    {
        "id": "apt-q6",
        "category": "Quantitative",
        "difficulty": "medium",
        "question": "Find the compound interest on ₹10,000 at 10% per annum for 2 years, compounded annually.",
        "options": ["₹2,000", "₹2,050", "₹2,100", "₹2,200"],
        "correct_index": 2,
        "explanation": "Amount = 10000 × (1.1)² = ₹12,100. Compound Interest = 12,100 − 10,000 = ₹2,100.",
    },
    {
        "id": "apt-q7",
        "category": "Quantitative",
        "difficulty": "medium",
        "question": "Two dice are thrown simultaneously. What is the probability of getting a sum equal to 7?",
        "options": ["1/12", "1/9", "1/6", "5/36"],
        "correct_index": 2,
        "explanation": "Favorable pairs: (1,6),(2,5),(3,4),(4,3),(5,2),(6,1) = 6 out of 36 outcomes → 6/36 = 1/6.",
    },
    {
        "id": "apt-q8",
        "category": "Quantitative",
        "difficulty": "easy",
        "question": "What is the ratio of 25 minutes to 1 hour 15 minutes?",
        "options": ["1 : 2", "1 : 3", "2 : 5", "1 : 4"],
        "correct_index": 1,
        "explanation": "1 hour 15 minutes = 75 minutes. Ratio = 25 : 75 = 1 : 3.",
    },
    # Logical Reasoning
    {
        "id": "apt-l1",
        "category": "Logical",
        "difficulty": "easy",
        "question": "Find the next number in the series: 2, 6, 12, 20, 30, ?",
        "options": ["36", "40", "42", "48"],
        "correct_index": 2,
        "explanation": "Differences are +4, +6, +8, +10, so next difference is +12 → 30 + 12 = 42 (or n(n+1) for n=6).",
    },
    {
        "id": "apt-l2",
        "category": "Logical",
        "difficulty": "easy",
        "question": "If CODE is written as DPEF, how is GUIDE written in that code?",
        "options": ["HVJEF", "HVJDF", "HVIEF", "GVJEF"],
        "correct_index": 0,
        "explanation": "Each letter shifts forward by +1: G→H, U→V, I→J, D→E, E→F → HVJEF.",
    },
    {
        "id": "apt-l3",
        "category": "Logical",
        "difficulty": "medium",
        "question": "Pointing to a photograph, Maya said, 'He is the son of the only daughter of my father.' How is the boy related to Maya?",
        "options": ["Brother", "Nephew", "Son", "Cousin"],
        "correct_index": 2,
        "explanation": "The only daughter of Maya's father is Maya herself. Therefore the boy is Maya's son.",
    },
    {
        "id": "apt-l4",
        "category": "Logical",
        "difficulty": "medium",
        "question": "Statements: All engineers are problem solvers. Some problem solvers are designers. Conclusion I: Some engineers are designers. Conclusion II: Some designers are problem solvers.",
        "options": ["Only I follows", "Only II follows", "Both I and II follow", "Neither follows"],
        "correct_index": 1,
        "explanation": "Since some problem solvers are designers, the converse (some designers are problem solvers) definitely follows. Engineers and designers need not overlap.",
    },
    {
        "id": "apt-l5",
        "category": "Logical",
        "difficulty": "medium",
        "question": "A person walks 5 km North, then turns right and walks 3 km, then turns right and walks 5 km. How far and in which direction is the person from the starting point?",
        "options": ["3 km East", "3 km West", "5 km East", "8 km South"],
        "correct_index": 0,
        "explanation": "North 5 km and South 5 km cancel out, leaving 3 km due East of the starting point.",
    },
    {
        "id": "apt-l6",
        "category": "Logical",
        "difficulty": "hard",
        "question": "At 3:30, what is the smaller angle between the hour hand and the minute hand of a clock?",
        "options": ["60°", "75°", "82.5°", "90°"],
        "correct_index": 1,
        "explanation": "Angle = |30H − 5.5M| = |30(3) − 5.5(30)| = |90 − 165| = 75°.",
    },
    # Verbal Ability
    {
        "id": "apt-v1",
        "category": "Verbal",
        "difficulty": "easy",
        "question": "Choose the word most nearly opposite in meaning to 'PRAGMATIC':",
        "options": ["Practical", "Idealistic", "Realistic", "Efficient"],
        "correct_index": 1,
        "explanation": "'Pragmatic' means dealing with things sensibly and practically. Its antonym is 'idealistic'.",
    },
    {
        "id": "apt-v2",
        "category": "Verbal",
        "difficulty": "easy",
        "question": "Identify the grammatically correct sentence:",
        "options": [
            "Neither of the candidates were selected.",
            "Neither of the candidates was selected.",
            "Neither of the candidate was selected.",
            "Neither candidates were selected.",
        ],
        "correct_index": 1,
        "explanation": "'Neither of + plural noun' takes a singular verb ('was').",
    },
    {
        "id": "apt-v3",
        "category": "Verbal",
        "difficulty": "medium",
        "question": "Choose the synonym of 'METICULOUS':",
        "options": ["Careless", "Thorough", "Hasty", "Vague"],
        "correct_index": 1,
        "explanation": "'Meticulous' means showing great attention to detail; 'thorough' is the closest synonym.",
    },
    {
        "id": "apt-v4",
        "category": "Verbal",
        "difficulty": "medium",
        "question": "Fill in the blank: The deployment succeeded ______ the tight deadline and limited resources.",
        "options": ["because", "despite", "although", "unless"],
        "correct_index": 1,
        "explanation": "'Despite' is a preposition used before a noun phrase ('the tight deadline') to express contrast.",
    },
]

# ============================================================
# TECHNICAL INTERVIEW Q&A BANK
# ============================================================
TECHNICAL_QUESTIONS: list[dict[str, Any]] = [
    # DSA
    {
        "id": "tech-dsa-1",
        "topic": "DSA",
        "difficulty": "easy",
        "question": "What is the difference between an Array and a Linked List?",
        "answer": "Arrays store elements in contiguous memory with O(1) random access by index, but resizing and mid-insertions take O(n). Linked Lists store nodes with data and pointers scattered in memory, offering O(1) insertion/deletion when a pointer is known, but O(n) lookup and extra pointer memory overhead.",
        "tip": "Mention CPU cache locality — arrays are generally faster in practice for sequential scans.",
    },
    {
        "id": "tech-dsa-2",
        "topic": "DSA",
        "difficulty": "medium",
        "question": "Compare HashMap/dict average vs worst-case time complexity and how collisions are resolved.",
        "answer": "Average lookup, insert, and delete are O(1) using a good hash function and load-factor resizing. Worst case is O(n) when all keys collide into one bucket (O(log n) in Java HashMap using balanced red-black trees after a threshold). Collisions are resolved via Separate Chaining or Open Addressing (linear/quadratic probing, double hashing).",
        "tip": "Be ready to explain load factor (typically 0.75) and rehashing.",
    },
    {
        "id": "tech-dsa-3",
        "topic": "DSA",
        "difficulty": "medium",
        "question": "How do you detect a cycle in a singly linked list in O(1) space?",
        "answer": "Use Floyd's Cycle Detection (Tortoise and Hare) algorithm: advance a slow pointer by 1 step and a fast pointer by 2 steps. If a cycle exists, fast eventually catches slow (slow == fast). If fast or fast.next reaches NULL, there is no cycle. Time: O(n), Space: O(1).",
        "tip": "Bonus: after meeting, resetting one pointer to head and moving both by 1 finds the cycle start node.",
    },
    {
        "id": "tech-dsa-4",
        "topic": "DSA",
        "difficulty": "hard",
        "question": "Explain the difference between Dynamic Programming and Greedy Algorithms with examples.",
        "answer": "Both solve optimization problems with optimal substructure. Greedy makes the locally optimal choice at each step without reconsidering (e.g., Dijkstra's, Kruskal's MST, Activity Selection). Dynamic Programming explores overlapping subproblems and caches results via memoization or tabulation (e.g., 0/1 Knapsack, LCS, Edit Distance) when greedy fails to guarantee a global optimum.",
        "tip": "Contrast Fractional Knapsack (Greedy works) vs 0/1 Knapsack (requires DP).",
    },
    # DBMS & SQL
    {
        "id": "tech-db-1",
        "topic": "DBMS & SQL",
        "difficulty": "easy",
        "question": "Explain ACID properties in database transactions.",
        "answer": "Atomicity: entire transaction succeeds or rolls back. Consistency: database moves from one valid state to another preserving constraints. Isolation: concurrent transactions do not expose intermediate uncommitted states to each other. Durability: committed data persists even after crashes or power loss (via WAL/redo logs).",
        "tip": "Connect Isolation to isolation levels (Read Uncommitted, Read Committed, Repeatable Read, Serializable).",
    },
    {
        "id": "tech-db-2",
        "topic": "DBMS & SQL",
        "difficulty": "medium",
        "question": "What is the difference between INNER JOIN, LEFT JOIN, and self JOIN in SQL?",
        "answer": "INNER JOIN returns only rows matching the join condition in both tables. LEFT JOIN returns all rows from the left table and matched rows from the right (filling NULLs when unmatched). A self JOIN joins a table to itself (e.g., matching employees to their managers using table aliases).",
        "tip": "Know how to find the 2nd highest salary using DENSE_RANK() or a correlated subquery.",
    },
    {
        "id": "tech-db-3",
        "topic": "DBMS & SQL",
        "difficulty": "medium",
        "question": "What is database normalization (1NF, 2NF, 3NF, BCNF) and why is it used?",
        "answer": "Normalization reduces redundancy and prevents insert/update/delete anomalies. 1NF: atomic values, no repeating groups. 2NF: 1NF + no partial dependency on a composite primary key. 3NF: 2NF + no transitive dependency between non-key attributes. BCNF: stricter 3NF where every determinant must be a candidate key.",
        "tip": "Also mention denormalization — read-heavy analytics/OLAP systems trade space for fewer joins.",
    },
    {
        "id": "tech-db-4",
        "topic": "DBMS & SQL",
        "difficulty": "hard",
        "question": "Why do relational databases prefer B+ Trees over Binary Search Trees or Hash indexes?",
        "answer": "B+ Trees have high fan-out (hundreds of keys per disk page), keeping tree height very low (typically 3–4 disk I/Os for millions of rows). All data pointers live in linked leaf nodes, making range queries (BETWEEN, ORDER BY) extremely fast. Hash indexes only support equality lookups and cannot accelerate range scans.",
        "tip": "Great interview tie-in with disk page sizes (4KB/16KB) and sequential leaf traversal.",
    },
    # Operating Systems
    {
        "id": "tech-os-1",
        "topic": "Operating Systems",
        "difficulty": "easy",
        "question": "What is the difference between a Process and a Thread?",
        "answer": "A Process is an independent executing program with its own isolated virtual address space, file descriptors, and PCB. A Thread is the smallest unit of CPU execution inside a process; threads of the same process share code, heap, and global data while keeping separate stacks and registers, making thread creation and context switching much lighter.",
        "tip": "Note that one crashing thread can bring down its entire process due to shared memory.",
    },
    {
        "id": "tech-os-2",
        "topic": "Operating Systems",
        "difficulty": "medium",
        "question": "What are the four Coffman conditions for Deadlock and how can you prevent it?",
        "answer": "1) Mutual Exclusion, 2) Hold and Wait, 3) No Preemption, 4) Circular Wait. Deadlock can be prevented by breaking at least one condition — most commonly Circular Wait via strict global lock ordering, or Hold and Wait by requesting all resources up front. Avoidance uses Banker's Algorithm.",
        "tip": "Use the Dining Philosophers problem as a clean example.",
    },
    {
        "id": "tech-os-3",
        "topic": "Operating Systems",
        "difficulty": "medium",
        "question": "Explain Virtual Memory, Paging, and Thrashing.",
        "answer": "Virtual Memory gives each process the illusion of a large contiguous address space backed by RAM + swap disk. Paging splits logical memory into fixed-size pages and RAM into equal frames mapped by a Page Table (accelerated by the TLB). Thrashing occurs when active working sets exceed physical RAM, causing continuous page faults and collapsing CPU utilization.",
        "tip": "Mention LRU (Least Recently Used) page replacement and working-set model.",
    },
    # OOPs
    {
        "id": "tech-oop-1",
        "topic": "OOPs",
        "difficulty": "easy",
        "question": "Explain the four pillars of Object-Oriented Programming.",
        "answer": "Encapsulation: bundling data + methods and restricting direct access via access modifiers. Abstraction: hiding internal complexity and exposing only essential interfaces. Inheritance: deriving reusable specialized classes from base classes. Polymorphism: allowing one interface/method name to behave differently (compile-time overloading and runtime overriding).",
        "tip": "Be prepared to give a short real-world example like a PaymentGateway interface.",
    },
    {
        "id": "tech-oop-2",
        "topic": "OOPs",
        "difficulty": "medium",
        "question": "What is the difference between an Abstract Class and an Interface?",
        "answer": "An Abstract Class models an 'is-a' relationship, can hold instance state/constructors and concrete + abstract methods, and typically supports single inheritance. An Interface defines a capability/contract ('can-do') that multiple unrelated classes can implement (multiple inheritance of type).",
        "tip": "Also mention SOLID principles, especially Dependency Inversion & Liskov Substitution.",
    },
    # Computer Networks
    {
        "id": "tech-cn-1",
        "topic": "Computer Networks",
        "difficulty": "easy",
        "question": "Compare TCP and UDP with real-world use cases.",
        "answer": "TCP is connection-oriented (3-way handshake), reliable, ordered, and provides congestion/flow control — used in HTTP/HTTPS, SSH, email, and file transfers. UDP is connectionless, lightweight, and has minimal latency without delivery guarantees — used in DNS, live video streaming, VoIP, and online gaming.",
        "tip": "Walk through SYN → SYN-ACK → ACK cleanly if asked about the TCP handshake.",
    },
    {
        "id": "tech-cn-2",
        "topic": "Computer Networks",
        "difficulty": "medium",
        "question": "What happens when you type a URL like https://example.com into a browser?",
        "answer": "1) DNS lookup resolves domain to IP address (checking cache → OS → recursive resolver). 2) Browser opens a TCP connection (3-way handshake) and performs TLS handshake for HTTPS. 3) Sends an HTTP request. 4) Server/backend processes it and returns HTTP response (HTML/CSS/JS/JSON). 5) Browser parses DOM/CSSOM, executes JS, and renders the page.",
        "tip": "One of the most frequently asked SDE interview questions — practice answering concisely in 60–90 seconds.",
    },
    # ML & AI
    {
        "id": "tech-ml-1",
        "topic": "ML & AI",
        "difficulty": "easy",
        "question": "What is the bias-variance trade-off, and how do L1 vs L2 regularization help?",
        "answer": "High bias causes underfitting (model too simple; high train and test error). High variance causes overfitting (model memorizes noise; low train error, high test error). Regularization penalizes large weights: L1 (Lasso) adds λ|w| encouraging sparsity/feature selection; L2 (Ridge) adds λw² shrinking weights smoothly to reduce variance.",
        "tip": "Mention cross-validation and adding more training data as practical overfitting fixes.",
    },
    {
        "id": "tech-ml-2",
        "topic": "ML & AI",
        "difficulty": "medium",
        "question": "Why is Accuracy misleading on imbalanced datasets, and which metrics should you use instead?",
        "answer": "If 98% of samples belong to Class 0, predicting Class 0 always achieves 98% accuracy while missing 100% of Class 1 (e.g., fraud/disease). Instead use Precision (minimizing false positives), Recall (minimizing false negatives), F1-Score (harmonic mean of both), and PR-AUC / ROC-AUC curves.",
        "tip": "Give a crisp domain example: medical screening prioritizes Recall; spam filters weigh Precision heavily.",
    },
    {
        "id": "tech-ml-3",
        "topic": "ML & AI",
        "difficulty": "medium",
        "question": "What is Retrieval-Augmented Generation (RAG) and why is it better than standalone LLMs for documents?",
        "answer": "RAG retrieves top-relevant document chunks from a vector store (e.g., FAISS/ChromaDB) at query time and injects them into the LLM prompt. Compared to standalone LLMs, RAG grounds answers in private/up-to-date data, reduces hallucinations, provides page-level citations, and avoids expensive fine-tuning.",
        "tip": "Bonus: mention chunk size/overlap, hybrid BM25 + dense retrieval, and reranking.",
    },
    # Python
    {
        "id": "tech-py-1",
        "topic": "Python",
        "difficulty": "easy",
        "question": "What is the difference between a list, tuple, set, and dict in Python?",
        "answer": "List: ordered, mutable, allows duplicates. Tuple: ordered, immutable, hashable (if elements are hashable), faster and safe for fixed records. Set: unordered, mutable, unique elements with O(1) membership lookup. Dict: insertion-ordered key-value mapping with O(1) average lookup by hashable key.",
        "tip": "Expect follow-up on shallow copy vs deep copy (`copy.copy` vs `copy.deepcopy`).",
    },
    {
        "id": "tech-py-2",
        "topic": "Python",
        "difficulty": "medium",
        "question": "Explain decorators and generators in Python.",
        "answer": "A decorator is a higher-order function that wraps another function to add behavior (logging, auth, caching) without modifying its core code using `@decorator`. A generator uses `yield` to produce items lazily one at a time, preserving local state and dramatically lowering memory usage on large streams or files.",
        "tip": "Mention `@functools.wraps` to preserve the wrapped function's metadata.",
    },
]

# ============================================================
# HR & BEHAVIORAL INTERVIEW BANK (STAR Framework)
# ============================================================
HR_QUESTIONS: list[dict[str, Any]] = [
    {
        "id": "hr-1",
        "category": "Introduction",
        "question": "Tell me about yourself.",
        "framework": "Present → Past → Future (60–90 seconds)",
        "guidance": "Start with your current degree/role and core technical stack. Highlight 1–2 standout projects with measurable impact (users, latency, accuracy). End with why this specific role and company excite you.",
        "sample_points": [
            "Current education/major and top 2–3 technical skills",
            "One flagship project (problem solved + tech stack + result)",
            "What you're eager to contribute to this team",
        ],
    },
    {
        "id": "hr-2",
        "category": "Self-Awareness",
        "question": "What are your biggest strengths and weaknesses?",
        "framework": "Strength + Evidence | Real Weakness + Active Fix",
        "guidance": "Pair a relevant strength (e.g., structured debugging, rapid learning, clear communication) with a concrete example. For weakness, pick a genuine non-fatal area and show the concrete habit you built to improve it.",
        "sample_points": [
            "Avoid clichés like 'I work too hard' or 'I'm a perfectionist'",
            "Show self-awareness and measurable progress on the weakness",
        ],
    },
    {
        "id": "hr-3",
        "category": "Project Deep Dive",
        "question": "Walk me through the most challenging technical project you built.",
        "framework": "STAR (Situation, Task, Action, Result)",
        "guidance": "Briefly describe the project goal, focus 60% of your answer on the exact technical bottleneck you solved (architecture, debugging, trade-offs), and close with concrete outcomes and what you'd improve next.",
        "sample_points": [
            "Clearly state your individual contribution vs team contribution",
            "Mention one trade-off or failure you iterated past",
            "Share quantifiable results (speedup, accuracy, test coverage, users)",
        ],
    },
    {
        "id": "hr-4",
        "category": "Teamwork",
        "question": "Describe a time you had a disagreement with a teammate and how you resolved it.",
        "framework": "STAR — Focus on Collaboration & Data",
        "guidance": "Never blame the teammate. Show that you listened first, framed the debate around objective criteria (performance, deadlines, user impact), ran a quick prototype or comparison, and aligned as a team.",
        "sample_points": [
            "Keep tone calm, respectful, and solution-oriented",
            "Show willingness to compromise or adopt the better idea",
        ],
    },
    {
        "id": "hr-5",
        "category": "Company Fit",
        "question": "Why do you want to join our company, and why should we hire you?",
        "framework": "Company Hook + Skill Match + Attitude",
        "guidance": "Reference something specific about the company's product, engineering blog, or domain. Connect your hands-on skills and willingness to take ownership directly to the job description.",
        "sample_points": [
            "Mention 1 specific product, tech stack, or value of the company",
            "Match 2–3 JD requirements with proof from your projects",
        ],
    },
    {
        "id": "hr-6",
        "category": "Career Goals",
        "question": "Where do you see yourself in 3 to 5 years?",
        "framework": "Growth + Impact + Alignment",
        "guidance": "Focus on deepening technical craft, owning larger systems end-to-end, and mentoring junior engineers — aligned with realistic growth inside the company rather than sounding disconnected from the role.",
        "sample_points": [
            "Year 1–2: master codebase, ship reliable features independently",
            "Year 3–5: lead technical design, mentor peers, drive measurable product outcomes",
        ],
    },
]

DEFAULT_PLACEMENT_CHECKLIST: list[dict[str, str]] = [
    {"title": "Finalize 1-page ATS-friendly Resume (PDF)", "category": "Resume"},
    {"title": "Solve 50 core DSA problems (Arrays, Strings, Trees, DP)", "category": "DSA"},
    {"title": "Revise SQL Joins, Indexing & Normalization", "category": "Core CS"},
    {"title": "Review OS (Processes, Deadlocks, Paging) & TCP/IP basics", "category": "Core CS"},
    {"title": "Practice 2 mock Aptitude & Logical tests", "category": "Aptitude"},
    {"title": "Prepare crisp 90-second project pitch & HR answers", "category": "HR"},
]


# ============================================================
# ROLE PROFILES FOR TARGET-ROLE RESUME ANALYSIS & INTERVIEW PREP
# ============================================================
ROLE_PROFILES: dict[str, dict[str, Any]] = {
    "Data Analyst": {
        "aliases": ["data analyst", "data analytics", "bi analyst", "reporting analyst", "mis analyst"],
        "core_skills": ["SQL", "Excel", "Python", "Power BI", "Tableau", "Statistics", "Pandas", "Data Visualization", "Data Cleaning"],
        "bonus_skills": ["NumPy", "Matplotlib", "DAX", "ETL", "A/B Testing", "MySQL", "PostgreSQL", "R"],
        "questions": [
            "How do you handle missing values, duplicate records, and outliers before building a stakeholder dashboard?",
            "Write/explain a SQL query using GROUP BY, HAVING, and a window function (RANK or DENSE_RANK) to find the top 2 customers per region.",
            "Compare INNER JOIN vs LEFT JOIN and explain when a JOIN accidentally inflates row counts (fan-out).",
            "How do you decide between a bar chart, line chart, scatter plot, and box plot when presenting KPIs to non-technical leaders?",
            "Explain the difference between mean, median, and mode, and when median is better for skewed business data.",
        ],
    },
    "Data Scientist": {
        "aliases": ["data scientist", "data science", "applied scientist"],
        "core_skills": ["Python", "SQL", "Machine Learning", "Statistics", "Pandas", "NumPy", "Scikit-learn", "Probability", "Data Visualization"],
        "bonus_skills": ["Deep Learning", "PyTorch", "TensorFlow", "NLP", "A/B Testing", "Feature Engineering", "XGBoost", "Tableau"],
        "questions": [
            "Walk through an end-to-end ML project: problem framing, feature engineering, model choice, validation strategy, and business metric.",
            "Explain the bias-variance trade-off and how L1 (Lasso) vs L2 (Ridge) regularization affect coefficients.",
            "How do you handle severely imbalanced classification datasets (sampling, class weights, PR-AUC, F1)?",
            "Explain p-value, Type I vs Type II errors, and how you would design an A/B test for a product feature.",
            "When would you prefer Random Forest or XGBoost over Logistic Regression or Neural Networks?",
        ],
    },
    "AI / ML Engineer": {
        "aliases": ["machine learning engineer", "ml engineer", "ai engineer", "ai/ml", "generative ai", "llm engineer", "deep learning engineer"],
        "core_skills": ["Python", "Machine Learning", "Deep Learning", "PyTorch", "TensorFlow", "NLP", "Transformers", "RAG", "Docker"],
        "bonus_skills": ["FAISS", "ChromaDB", "LangChain", "FastAPI", "SQL", "Kubernetes", "MLOps", "AWS", "Vector Database"],
        "questions": [
            "How does Retrieval-Augmented Generation (RAG) prevent hallucinations? Discuss chunk size, overlap, embeddings, and reranking.",
            "Compare precision, recall, and F1-score with an example of a deployed AI system where false negatives are costly.",
            "Explain vanishing/exploding gradients and how residual connections, LayerNorm, and Adam help stabilize training.",
            "How would you deploy, monitor, and version a machine learning model in production (data drift, latency, rollback)?",
            "Explain how self-attention works in Transformers and why it scales quadratically with sequence length.",
        ],
    },
    "Software Developer / SDE": {
        "aliases": ["software developer", "software engineer", "sde", "programmer", "software development engineer", "associate software engineer"],
        "core_skills": ["DSA", "OOP", "SQL", "Git", "REST", "Python", "Java", "C++", "Problem Solving"],
        "bonus_skills": ["JavaScript", "TypeScript", "React", "Docker", "System Design", "Linux", "Testing", "AWS", "PostgreSQL"],
        "questions": [
            "Compare time and space complexity trade-offs between HashMap, Binary Search Tree, and Array for frequent lookups and range queries.",
            "Explain the four OOP pillars and design a clean class hierarchy for a parking lot or notification service.",
            "How do database indexes (B+ Trees) speed up queries, and when can an index hurt write performance?",
            "Walk through what happens end-to-end when a user submits a request in one of your backend APIs.",
            "Describe a challenging bug you debugged: how did you isolate the root cause and prevent it from recurring?",
        ],
    },
    "Full Stack Developer": {
        "aliases": ["full stack", "fullstack", "mern", "web developer"],
        "core_skills": ["JavaScript", "TypeScript", "React", "Node", "HTML", "CSS", "REST", "SQL", "Git"],
        "bonus_skills": ["Tailwind", "PostgreSQL", "MongoDB", "Next.js", "FastAPI", "Docker", "JWT", "Redis", "AWS"],
        "questions": [
            "How do JWT authentication, access tokens, and CORS work together between a React frontend and a REST API?",
            "Explain React reconciliation, controlled vs uncontrolled inputs, and how you prevent unnecessary re-renders.",
            "Compare SQL (PostgreSQL) vs NoSQL (MongoDB) — how did you decide the database for your projects?",
            "How do you handle API validation, loading/error states, and pagination cleanly in a full-stack app?",
            "Walk through designing a scalable URL shortener or collaborative notes app end-to-end.",
        ],
    },
    "Frontend Developer": {
        "aliases": ["frontend developer", "front-end", "ui developer", "react developer"],
        "core_skills": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Responsive Design", "REST", "Git"],
        "bonus_skills": ["Tailwind", "Next.js", "Accessibility", "Redux", "Vite", "Testing", "Performance"],
        "questions": [
            "Explain the JavaScript event loop, promises, async/await, and microtasks vs macrotasks.",
            "How does React's Virtual DOM work, and why should array indices not be used as list keys?",
            "Compare Flexbox vs CSS Grid and how you build a fully responsive mobile-first dashboard.",
            "How do you optimize frontend performance (code splitting, lazy loading, memoization, debouncing)?",
            "Explain semantic HTML and practical steps you take for web accessibility (ARIA, keyboard navigation, contrast).",
        ],
    },
    "Backend Developer": {
        "aliases": ["backend developer", "back-end", "api developer", "python developer", "java developer"],
        "core_skills": ["Python", "Java", "SQL", "REST", "FastAPI", "Django", "PostgreSQL", "Git", "Authentication"],
        "bonus_skills": ["Docker", "Redis", "MySQL", "MongoDB", "Node", "Microservices", "CI/CD", "AWS"],
        "questions": [
            "Explain RESTful API design principles, HTTP status codes (200/201/400/401/403/404/422/500), and idempotency.",
            "How do ACID transactions, isolation levels, and indexing ensure correctness under concurrent requests?",
            "When would you introduce caching (e.g., Redis) or background task queues into a backend service?",
            "How do you protect APIs against SQL injection, broken access control, and oversized file uploads?",
            "Explain database connection pooling and how you diagnose slow queries (EXPLAIN ANALYZE).",
        ],
    },
    "Business Analyst": {
        "aliases": ["business analyst", "product analyst", "business intelligence"],
        "core_skills": ["SQL", "Excel", "Power BI", "Tableau", "Communication", "Requirements", "KPI", "Statistics"],
        "bonus_skills": ["Python", "Jira", "Agile", "Dashboard", "Stakeholder", "Forecasting"],
        "questions": [
            "Walk through turning an ambiguous business problem into measurable KPIs and an executive dashboard.",
            "How do you prioritize conflicting stakeholder requests when engineering capacity is limited?",
            "Explain a time your data analysis uncovered an unexpected insight that changed a decision.",
            "How would you validate data accuracy before presenting quarterly metrics to leadership?",
            "Compare leading vs lagging indicators with an example from e-commerce or EdTech.",
        ],
    },
    "Cloud / DevOps Engineer": {
        "aliases": ["devops", "cloud engineer", "site reliability", "sre", "platform engineer"],
        "core_skills": ["Linux", "Docker", "Git", "CI/CD", "AWS", "Networking", "Python", "Kubernetes"],
        "bonus_skills": ["Terraform", "Monitoring", "Nginx", "PostgreSQL", "Security", "Bash"],
        "questions": [
            "Explain Docker images vs containers, layers, and how multi-stage builds shrink production images.",
            "Walk through a CI/CD pipeline from git push to zero-downtime production deployment and rollback.",
            "Compare AWS EC2, Lambda, S3, and RDS — when would you choose each?",
            "How do DNS, TLS handshakes, load balancers, and reverse proxies route user traffic safely?",
            "What metrics, logs, and alerts do you set up first for a newly launched web service?",
        ],
    },
}


def _skill_present(skill: str, text_lower: str) -> bool:
    s = skill.lower().strip()
    if s == "r":
        return bool(re.search(r"(?<![a-z0-9])r(?:\s+programming|\s*[,/|)]|$)", text_lower))
    if s == "c++":
        return "c++" in text_lower
    if s == "ci/cd":
        return "ci/cd" in text_lower or "github actions" in text_lower
    if s == "a/b testing":
        return "a/b" in text_lower
    if s == "oop":
        return bool(re.search(r"\boops?\b|object[\s\-]oriented", text_lower))
    if s == "dsa":
        return bool(re.search(r"\bdsa\b|data structures?", text_lower))
    if s == "css":
        return bool(re.search(r"\bcss\b|tailwind", text_lower))
    if s == "scikit-learn":
        return "scikit" in text_lower or "sklearn" in text_lower
    if len(s) <= 4 and re.match(r"^[a-z0-9]+$", s):
        return bool(re.search(rf"\b{re.escape(s)}\b", text_lower))
    return s in text_lower


def detect_target_role(text: str) -> str:
    tl = text.lower()
    # Strong explicit objective/headline/summary alias match first
    for role_name, profile in ROLE_PROFILES.items():
        for alias in profile["aliases"]:
            if re.search(rf"\b{re.escape(alias)}\b", tl):
                return role_name

    # Fallback: highest core-skill overlap ratio across all roles
    best_role = "Software Developer / SDE"
    best_score = -1.0
    for role_name, profile in ROLE_PROFILES.items():
        hits = sum(1 for sk in profile["core_skills"] if _skill_present(sk, tl))
        ratio = hits / max(len(profile["core_skills"]), 1)
        if ratio > best_score:
            best_score = ratio
            best_role = role_name
    return best_role


def generate_resume_interview_questions(
    doc_name: str,
    text: str,
    target_role_override: str | None = None,
) -> dict[str, Any]:
    """
    Real ATS & role-fit Resume Analyzer + role-specific interview question generator.
    Every score is transparently calculated from real content inside the uploaded PDF.
    """
    tl = text.lower()
    detected_role = detect_target_role(text)
    selected_role = (
        target_role_override
        if target_role_override and target_role_override in ROLE_PROFILES
        else detected_role
    )
    profile = ROLE_PROFILES[selected_role]

    # 1. Contact & Online Presence (15 pts)
    contact_checks = {
        "Email": bool(re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)),
        "Phone": bool(re.search(r"(?:\+?\d{1,3}[\s\-]?)?\(?\d{3,5}\)?[\s\-]?\d{3,5}[\s\-]?\d{3,5}", text)),
        "LinkedIn": "linkedin" in tl,
        "GitHub / Portfolio": bool(re.search(r"\b(github|gitlab|portfolio|netlify|vercel)\b", tl)),
    }
    contact_score = round((sum(1 for v in contact_checks.values() if v) / len(contact_checks)) * 100)

    # 2. Core Resume Sections (25 pts)
    section_patterns = {
        "Summary / Objective": r"\b(summary|objective|profile|about me)\b",
        "Education": r"\b(education|b\.?tech|b\.?e\.?|b\.?sc|m\.?tech|university|college|cgpa|gpa)\b",
        "Skills": r"\b(skills|technologies|technical stack|tech stack|tools)\b",
        "Projects": r"\b(projects?|academic projects?|built|developed)\b",
        "Experience / Internships": r"\b(experience|internship|intern|employment|work history)\b",
        "Certifications / Achievements": r"\b(certifications?|certificates?|achievements?|awards?|hackathons?)\b",
    }
    sections_found = [name for name, pat in section_patterns.items() if re.search(pat, tl)]
    sections_missing = [name for name in section_patterns if name not in sections_found]
    sections_score = round((len(sections_found) / len(section_patterns)) * 100)

    # 3. Role-Specific Skills Match (35 pts)
    matched_core = [sk for sk in profile["core_skills"] if _skill_present(sk, tl)]
    missing_core = [sk for sk in profile["core_skills"] if sk not in matched_core]
    matched_bonus = [sk for sk in profile["bonus_skills"] if _skill_present(sk, tl)]
    core_ratio = len(matched_core) / max(len(profile["core_skills"]), 1)
    bonus_boost = min(0.15, (len(matched_bonus) / max(len(profile["bonus_skills"]), 1)) * 0.25)
    role_skill_score = round(min(100, (core_ratio + bonus_boost) * 100))

    # 4. Quantified Impact & Action Verbs (15 pts)
    metrics_found = re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|s|k\+|users|rows|accuracy|records|fps)\b", tl)
    action_verbs = [
        "built", "developed", "designed", "implemented", "optimized", "automated",
        "analyzed", "deployed", "created", "reduced", "improved", "led", "trained",
        "engineered", "migrated", "integrated",
    ]
    verb_hits = sum(1 for v in action_verbs if re.search(rf"\b{v}\b", tl))
    impact_score = round(min(100, (min(len(metrics_found), 4) / 4) * 55 + (min(verb_hits, 6) / 6) * 45))

    # 5. Length & Readability (10 pts — sweet spot 250 to 900 words for 1–2 page student resume)
    word_count = len(text.split())
    if 250 <= word_count <= 900:
        length_score = 100
    elif 150 <= word_count < 250 or 900 < word_count <= 1200:
        length_score = 75
    else:
        length_score = 45

    overall_score = round(
        0.15 * contact_score
        + 0.25 * sections_score
        + 0.35 * role_skill_score
        + 0.15 * impact_score
        + 0.10 * length_score
    )

    # Actionable improvement tips grounded in real gaps
    tips: list[str] = []
    if missing_core:
        tips.append(
            f"Add or highlight core {selected_role} skills if you have practiced them: {', '.join(missing_core[:5])}."
        )
    if len(metrics_found) < 2:
        tips.append(
            "Quantify project impact with numbers (e.g., 'improved accuracy by 12%', 'reduced API latency by 40%', 'analyzed 50k+ rows')."
        )
    for missing_sec in sections_missing[:2]:
        tips.append(f"Consider adding a dedicated '{missing_sec}' section to strengthen ATS parsing.")
    for label, ok in contact_checks.items():
        if not ok:
            tips.append(f"Include your {label} link/info in the resume header.")
    if word_count < 250:
        tips.append(f"Resume text looks concise ({word_count} words). Add clear 2–3 bullet impact descriptions per project.")
    elif word_count > 1000:
        tips.append(f"Resume is lengthy ({word_count} words). Trim older bullets to stay crisp and ATS-friendly (1 page preferred for freshers).")

    # Build Role-Tailored + Detected-Skill Interview Questions
    questions: list[dict[str, str]] = [
        {"skill": selected_role, "type": "Role-Specific", "question": q}
        for q in profile["questions"]
    ]

    # Add project / resume deep-dive questions
    if re.search(r"\b(projects?|built|developed|implemented|designed|created)\b", tl):
        questions.append({
            "skill": "Project Architecture",
            "type": "Project Deep Dive",
            "question": f"Pick the top {selected_role}-relevant project in {doc_name}. Explain its architecture, key trade-offs, and one hard technical problem you solved.",
        })
    if re.search(r"\b(intern|internship|experience|worked)\b", tl):
        questions.append({
            "skill": "Experience",
            "type": "Behavioral",
            "question": "Tell me about a task from your internship/experience where requirements changed midway. How did you adapt and deliver?",
        })

    # Add matched bonus/core skill verification prompts
    if matched_core:
        questions.append({
            "skill": matched_core[0],
            "type": "Skill Verification",
            "question": f"You listed {matched_core[0]} for a {selected_role} profile — describe a real scenario where you applied it and what pitfalls you avoided.",
        })
    if len(matched_core) >= 2:
        questions.append({
            "skill": matched_core[1],
            "type": "Skill Verification",
            "question": f"How did you combine {matched_core[0]} and {matched_core[1]} in your projects or coursework?",
        })

    return {
        "document_name": doc_name,
        "detected_role": detected_role,
        "selected_role": selected_role,
        "available_roles": list(ROLE_PROFILES.keys()),
        "overall_score": overall_score,
        "word_count": word_count,
        "impact_metrics_count": len(metrics_found),
        "score_breakdown": [
            {"label": f"{selected_role} Skill Match", "score": role_skill_score, "weight": "35%"},
            {"label": "Core Resume Sections", "score": sections_score, "weight": "25%"},
            {"label": "Contact & Links", "score": contact_score, "weight": "15%"},
            {"label": "Quantified Impact & Verbs", "score": impact_score, "weight": "15%"},
            {"label": "Length & Formatting", "score": length_score, "weight": "10%"},
        ],
        "contact_checks": contact_checks,
        "sections_found": sections_found,
        "sections_missing": sections_missing,
        "detected_skills": matched_core + matched_bonus,
        "matched_core_skills": matched_core,
        "missing_core_skills": missing_core,
        "tips": tips[:6],
        "questions": questions[:10],
    }
