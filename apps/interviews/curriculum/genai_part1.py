# Steps 1 to 6 of the GenAI & Agentic AI Learning Journey

GENAI_PART1_TOPICS = [
    {
        "slug": "genai-fundamentals",
        "order": 1,
        "track": "genai",
        "badge": "Step 01 · GenAI Journey",
        "title": "GenAI Fundamentals: LLM, Transformers, Tokens & Embeddings",
        "subtitle": "LLM, Transformers, Self-Attention, Tokens, Context Window, Embeddings",
        "image": None,
        "mermaid": """flowchart LR
    A["User Text: 'Order biryani'"] --> B["Tokenizer (BPE)"]
    B --> C["Token IDs: [4120, 892, 41]"]
    C --> D["Embedding Vectors (1536 dims)"]
    D --> E["Transformer + Self-Attention"]
    E --> F["Next Token Probabilities"]
    F --> G["Generated Response"]""",
        "analogy_en": "Think of an LLM as the world's fastest autocomplete engine that has read the entire internet. <strong>Tokens</strong> are word pieces (like LEGO bricks), <strong>Embeddings</strong> convert words into GPS coordinates of meaning (so 'King' and 'Queen' live close together), and <strong>Self-Attention</strong> is a spotlight letting the model focus on which earlier words matter right now.",
        "analogy_hi": "LLM ko duniya ka sabse smart autocomplete engine samjho jisne poora internet padha hai. <strong>Tokens</strong> shabdon ke chhote tukde (LEGO bricks) hote hain, <strong>Embeddings</strong> har shabd ko meaning ke GPS coordinates me badalta hai (jaise 'Biryani' aur 'Pulao' paas-paas honge), aur <strong>Self-Attention</strong> ek spotlight hai jo model ko batata hai ki sentence ke kis purane shabd par dhyan dena hai.",
        "core_en": """<ul>
<li><strong>Transformers &amp; Self-Attention:</strong> Replaced slow sequential RNNs by processing all tokens in parallel. Multi-head self-attention computes <code>Query (Q)</code>, <code>Key (K)</code>, <code>Value (V)</code> weights so the model understands context (e.g., 'bank' near 'river' vs 'money').</li>
<li><strong>Tokens &amp; Context Window:</strong> ~1 token ≈ 4 English characters (or 0.75 words). Context window (e.g., 128k tokens) is the model's <em>working RAM</em>—includes system prompt + chat history + retrieved docs + output.</li>
<li><strong>Embeddings &amp; Cosine Similarity:</strong> Dense float vectors (e.g., 1536-d from <code>text-embedding-3-small</code>) capturing semantic meaning. Two texts are compared via Cosine Similarity (angle between vectors, 0 to 1).</li>
<li><strong>Sampling Controls:</strong> <code>Temperature</code> (0 = deterministic/factual for code &amp; RAG; 0.7+ = creative), <code>Top-P</code> (nucleus sampling cutoff).</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>Transformers &amp; Self-Attention:</strong> Purane RNNs ek-ek word dheere padhte the; Transformers saare words ko parallel process karte hain. <code>Query, Key, Value</code> math se model samajhta hai ki sentence me kis word ka connection kisse hai (jaise 'Python' coding wala hai ya saap wala).</li>
<li><strong>Tokens &amp; Context Window:</strong> 1 token lagbhag 4 characters hota hai. Context window (jaise 128k tokens) LLM ki <em>RAM memory</em> hai — isi me system prompt, chat history, RAG docs aur answer sab fit hona chahiye.</li>
<li><strong>Embeddings &amp; Cosine Similarity:</strong> Text ko numbers ki list (vector, jaise 1536 numbers) me badalna taaki similar meaning wale sentences mathematical roop se paas aayein. Similarity check karne ke liye <strong>Cosine Similarity</strong> use hoti hai.</li>
<li><strong>Temperature &amp; Top-P:</strong> RAG, SQL ya production APIs me hamesha <code>temperature=0</code> ya <code>0.1</code> rakhte hain taaki model tukke (hallucination) na maare.</li>
</ul>""",
        "code_title": "Python: Token Counting (tiktoken) & Cosine Similarity for Embeddings",
        "code": """import tiktoken
import numpy as np

# 1. Exact token budget check before calling LLM API
enc = tiktoken.encoding_for_model("gpt-4o-mini")
text = "Django + Kafka powers our food delivery backend."
tokens = enc.encode(text)
print(f"Tokens ({len(tokens)}):", tokens)

# 2. Semantic similarity using Cosine Similarity
def cosine_similarity(vec_a, vec_b):
    a, b = np.array(vec_a), np.array(vec_b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))""",
        "sde2_answer_en": "In production, I never send raw unbounded text to an LLM. I enforce strict token budgeting with <code>tiktoken</code>, keep <code>temperature=0</code> for deterministic backend workflows, and store normalized embeddings in <code>pgvector</code> with HNSW indexing so similarity queries stay under 20ms.",
        "sde2_answer_hi": "Production me main kabhi bhi bina check kiye bada text LLM ko nahi bhejta. Pehle <code>tiktoken</code> se token count aur cost control karta hoon, deterministic outputs ke liye <code>temperature=0</code> rakhta hoon, aur embeddings ko PostgreSQL <code>pgvector</code> (HNSW index) me store karke &lt;20ms me search nikalta hoon.",
        "qa": [
            {
                "q_en": "Why do LLMs hallucinate, and how do Temperature and Context Window affect it?",
                "q_hi": "LLM hallucinate (galat jawab banana) kyun karte hain, aur Temperature/Context Window ka ispar kya asar hota hai?",
                "a_en": "LLMs predict the statistically most plausible next token, not verified truth. High temperature flattens token probabilities and increases creative guessing. Exceeding or stuffing too much noise in the context window ('lost in the middle') degrades recall. Fix: keep temperature=0, ground answers via RAG, and instruct 'say I don't know if missing from context'.",
                "a_hi": "LLM sach nahi check karta, wo sirf agla sabse likely token guess karta hai. High temperature se random guessing badhti hai, aur context window me kachra bharne se 'lost in the middle' problem hoti hai. Solution: temperature=0 rakho, RAG se factual context do, aur explicit fallback rule lagao."
            },
            {
                "q_en": "Embeddings vs Fine-Tuning vs RAG — when do you pick which?",
                "q_hi": "Embeddings/RAG aur Fine-Tuning me se kab kya use karna chahiye?",
                "a_en": "Use RAG (Embeddings + Retrieval) for dynamic, private, or frequently changing knowledge (company docs, order status, menus) where citations matter. Use Fine-Tuning (LoRA) to teach a specific tone, format, or domain jargon—never to memorize fresh facts.",
                "a_hi": "Naye, private ya roz badalne wale data (company docs, live inventory) ke liye hamesha RAG use karein kyunki source citation milta hai. Fine-Tuning sirf model ka style, tone ya specific format sikhane ke liye hota hai, fresh facts yaad karwane ke liye nahi."
            },
            {
                "q_en": "What is the quadratic complexity bottleneck in standard Self-Attention?",
                "q_hi": "Standard Self-Attention me O(N^2) complexity ki bottleneck kya hoti hai?",
                "a_en": "Every token attends to every other token, requiring an N x N attention matrix. Doubling prompt length quadruples compute and KV-cache memory. Production engines solve this via FlashAttention and KV-caching.",
                "a_hi": "Har token ko baaki har token se compare karna padta hai (N x N matrix). Input length double karne par memory aur compute 4 guna badh jaata hai — isliye production me FlashAttention aur KV-Cache use hota hai."
            }
        ]
    },
    {
        "slug": "prompt-engineering",
        "order": 2,
        "track": "genai",
        "badge": "Step 02 · GenAI Journey",
        "title": "Prompt Engineering: Context, Few-Shot & Structured Outputs",
        "subtitle": "System Prompts, Context Packing, Chain-of-Thought, Pydantic Structured Outputs",
        "image": None,
        "mermaid": """flowchart LR
    S["System Role + Constraints"] --> P["Assembled Prompt"]
    F["2-3 Few-Shot Examples"] --> P
    C["Retrieved Context + User Query"] --> P
    P --> L["LLM (temperature=0)"]
    L --> J["Strict JSON / Pydantic Schema"]
    J --> V{"Schema Valid?"}
    V -- Yes --> O["Safe Backend Action"]
    V -- No --> R["Auto-Retry / Fallback"]""",
        "analogy_en": "Prompt Engineering is like writing a clear API contract for a brilliant junior developer: give them a strict Role, 2 concrete examples (Few-Shot), exact reference notes (Context), and demand the output strictly in JSON so your Django backend never crashes parsing text.",
        "analogy_hi": "Prompt Engineering kisi smart junior developer ko crystal-clear task spec dene jaisa hai: usko Role batao, 2 examples do (Few-Shot), reference notes pakdao (Context), aur strictly JSON format mango taaki aapka Django/Python code bina crash hue data parse kar sake.",
        "core_en": """<ul>
<li><strong>Prompt Anatomy:</strong> Role/Persona + Task Instruction + Constraints + Few-Shot Examples + Context Delimiters (<code>&lt;context&gt;...&lt;/context&gt;</code>) + Output Format.</li>
<li><strong>Prompting Techniques:</strong> <em>Zero-Shot</em> (simple classification), <em>Few-Shot</em> (2–5 input/output pairs for high accuracy), <em>Chain-of-Thought (CoT)</em> ('think step-by-step' for math/logic/debugging).</li>
<li><strong>Structured Outputs (Critical for SDE-2!):</strong> Never rely on regex over markdown JSON. Use OpenAI Structured Outputs (<code>response_format</code> with Pydantic models) to guarantee 100% schema adherence.</li>
<li><strong>Context Packing &amp; Defense:</strong> Put retrieved context inside XML tags and treat user input as untrusted data to reduce prompt injection.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>Prompt Structure:</strong> Role + Clear Rules + Constraints + 2-3 Few-Shot Examples + XML Delimiters (<code>&lt;context&gt;...&lt;/context&gt;</code>) + Strict Output Schema.</li>
<li><strong>Core Techniques:</strong> <em>Few-Shot</em> accuracy ko turant 20-30% badha deta hai; <em>Chain-of-Thought (CoT)</em> complex reasoning aur debugging me kaam aata hai.</li>
<li><strong>Structured Outputs (Backend Rule):</strong> Kabhi bhi plain text JSON par regex mat lagao. Pydantic model ke sath <code>response_format</code> use karo taaki 100% valid fields milein.</li>
<li><strong>Prompt Injection Safety:</strong> User input aur retrieved docs ko XML tags me isolate rakho aur system prompt me clear override protection likho.</li>
</ul>""",
        "code_title": "Python + Pydantic: Guaranteed Structured Output from OpenAI",
        "code": """from pydantic import BaseModel, Field
from openai import OpenAI

class OrderIntent(BaseModel):
    action: str = Field(description="One of: track_order, cancel_order, refund")
    order_id: str | None = None
    urgency: int = Field(ge=1, le=5)

client = OpenAI()
resp = client.beta.chat.completions.parse(
    model="gpt-4o-mini",
    temperature=0,
    messages=[
        {"role": "system", "content": "Extract customer support intent strictly."},
        {"role": "user", "content": "Where is my order #FD-9821? It's 40 mins late!"}
    ],
    response_format=OrderIntent,
)
intent: OrderIntent = resp.choices[0].message.parsed
print(intent.action, intent.order_id, intent.urgency)""",
        "sde2_answer_en": "In backend services, free-form LLM text breaks downstream parsers. I use Pydantic schemas with native Structured Outputs and explicit XML delimiters around user inputs, plus Few-Shot edge cases stored and versioned in code like any API contract.",
        "sde2_answer_hi": "Backend APIs me free-text LLM output aksar parser tod deta hai. Main Pydantic schemas ke sath native Structured Outputs use karta hoon, user input ko XML tags me wrap karta hoon, aur prompts ko version-controlled templates ki tarah manage karta hoon.",
        "qa": [
            {
                "q_en": "What is the 'Lost in the Middle' problem in long prompts?",
                "q_hi": "Lambe prompts me 'Lost in the Middle' problem kya hoti hai?",
                "a_en": "LLMs pay highest attention to the start and end of the context window, often ignoring facts buried in the middle. Solution: rank retrieved chunks with a reranker and place the top-1/top-2 chunks at the start and end.",
                "a_hi": "LLMs shuru aur aakhir ki lines par zyada dhyan dete hain aur beech ke paragraphs ignore kar dete hain. Solution: Reranker se sabse important chunks ko upar ya neeche rakhein aur kachra hata dein."
            },
            {
                "q_en": "How does Prompt Caching save cost in production?",
                "q_hi": "Production me Prompt Caching se cost aur latency kaise bachti hai?",
                "a_en": "By placing static system instructions, tool schemas, and few-shot examples at the very beginning (prefix) of the prompt, providers cache the KV prefix—cutting input token cost by ~50%+ and lowering Time-To-First-Token.",
                "a_hi": "Agar aap static system prompt aur few-shot examples ko prompt ke shuru me fix rakhein aur dynamic user query end me lagayein, to LLM provider prefix ko cache kar leta hai — isse cost ~50% kam aur speed tez ho jaati hai."
            }
        ]
    },
    {
        "slug": "llm-apis-django",
        "order": 3,
        "track": "genai",
        "badge": "Step 03 · GenAI + Django",
        "title": "LLM APIs & Integration: OpenAI Responses API, Python & Django",
        "subtitle": "OpenAI Chat & Responses API, Streaming SSE, Async FastAPI/Django + Celery",
        "image": None,
        "mermaid": """sequenceDiagram
    participant U as Frontend (AJAX/JS)
    participant D as Django / FastAPI API
    participant R as Redis / Celery
    participant O as OpenAI Responses API
    U->>D: POST /api/chat/stream/
    D->>O: Async Stream Request (timeout=20s)
    O-->>D: Token chunks (SSE)
    D-->>U: StreamingHttpResponse chunks
    D->>R: Enqueue Async Usage & Audit Log""",
        "analogy_en": "Calling an LLM API synchronously inside a normal Django view is like making every customer in a restaurant wait at the billing counter while the chef cooks the biryani. Use <strong>Streaming (SSE)</strong> for instant typing UX and <strong>Celery + Redis</strong> for heavy background AI jobs.",
        "analogy_hi": "Normal Django view me synchronously LLM call karna aisa hai jaise ek biryani banne tak poori billing line rok dena. Chat UX ke liye <strong>Streaming (SSE)</strong> use karein taaki shabd turant screen par dikhein, aur heavy AI tasks (PDF summary, bulk tagging) ko <strong>Celery + Redis</strong> worker me daalein.",
        "core_en": """<ul>
<li><strong>OpenAI Chat vs Responses API:</strong> The newer <strong>Responses API</strong> unifies text generation, built-in tools (web/file search), stateful conversation IDs, and structured outputs in one clean loop instead of manually stitching Assistants threads.</li>
<li><strong>Streaming (Server-Sent Events):</strong> Django's <code>StreamingHttpResponse</code> or FastAPI's <code>StreamingResponse</code> reduces perceived wait from 8s to &lt;400ms Time-To-First-Token (TTFT).</li>
<li><strong>Resilience in Python:</strong> Always configure timeouts, exponential backoff retries on <code>429 RateLimitError</code>, circuit breakers, and fallback models (e.g., <code>gpt-4o</code> → <code>gpt-4o-mini</code>).</li>
<li><strong>Async vs Background Tasks:</strong> Use <code>AsyncOpenAI</code> in async ASGI views/FastAPI; offload long batch processing to Celery workers.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>Chat Completions vs Responses API:</strong> Naya <strong>Responses API</strong> model calls, tool execution, aur stateful conversation ko ek hi simple interface me handle karta hai.</li>
<li><strong>Streaming SSE (Fast UX):</strong> Poora 8 second rukne ke bajaye <code>StreamingHttpResponse</code> (Django) ya <code>StreamingResponse</code> (FastAPI) se tokens turant browser ko bhejein (TTFT &lt;400ms).</li>
<li><strong>Production Reliability:</strong> Hamesha explicit <code>timeout</code>, <code>429 RateLimitError</code> par exponential backoff retry (<code>tenacity</code>), aur fallback model rakhein.</li>
<li><strong>Django + Celery Pattern:</strong> User-facing chat me async streaming rakhein, aur bulk document indexing / summarization ko Celery queue me offload karein.</li>
</ul>""",
        "code_title": "Django View: Streaming OpenAI Responses via StreamingHttpResponse",
        "code": """from django.http import StreamingHttpResponse
from openai import OpenAI

client = OpenAI(timeout=25.0, max_retries=2)

def stream_ai_answer(request):
    prompt = request.GET.get("q", "Explain Django select_related")

    def token_generator():
        with client.responses.stream(
            model="gpt-4o-mini",
            input=prompt,
        ) as stream:
            for event in stream:
                if event.type == "response.output_text.delta":
                    yield f"data: {event.delta}\\n\\n"
        yield "data: [DONE]\\n\\n"

    return StreamingHttpResponse(token_generator(), content_type="text/event-stream")""",
        "sde2_answer_en": "In Django/FastAPI, LLM calls are slow I/O-bound operations (2–10s). I never block Gunicorn sync workers—I use async streaming for interactive chat, Celery with Redis for background document processing, and exponential backoff + token tracking middleware for cost visibility.",
        "sde2_answer_hi": "Django ya FastAPI me LLM calls slow network I/O hote hain (2–10 sec). Sync workers ko block hone se bachane ke liye main interactive chat me SSE streaming, background jobs me Celery + Redis, aur har call par token/cost logging + retry backoff lagata hoon.",
        "qa": [
            {
                "q_en": "Why shouldn't you run blocking OpenAI calls inside synchronous Django WSGI views under high traffic?",
                "q_hi": "High traffic par synchronous Django WSGI views me direct LLM call kyun nahi karni chahiye?",
                "a_en": "Each Gunicorn sync worker holds one request thread for the entire 5–10s LLM wait, quickly exhausting the worker pool and causing 502/504 outages for normal APIs. Fix: use ASGI async views, streaming, or Celery queues.",
                "a_hi": "Sync Gunicorn worker 5–10 second tak ek hi request pakad kar baith jaata hai, jisse baaki saari normal APIs hang (504 Timeout) ho jaati hain. Solution: ASGI async view ya Celery worker queue."
            },
            {
                "q_en": "How do you handle LLM API Rate Limits (HTTP 429) in production?",
                "q_hi": "Production me OpenAI/LLM API ke 429 Rate Limit error ko kaise handle karoge?",
                "a_en": "Use jittered exponential backoff retries, Redis-backed token-bucket rate limiting per user/tenant, prompt caching, and automatic fallback to a secondary model or provider.",
                "a_hi": "Exponential backoff with jitter retry, Redis token-bucket se per-user limit, prompt caching, aur fallback model routing lagate hain."
            }
        ]
    },
    {
        "slug": "rag-mastery",
        "order": 4,
        "track": "genai",
        "badge": "Step 04 · Most Asked",
        "title": "RAG (Retrieval Augmented Generation): Vector DB, Chunking & Reranking",
        "subtitle": "Chunking, Embeddings, Vector DB (pgvector/Pinecone), Hybrid Search, Reranking, HyDE",
        "image": "interviews/images/rag_architecture.jpg",
        "mermaid": """flowchart LR
    Q["User Query"] --> H1["Dense Vector Search (pgvector)"]
    Q --> H2["Sparse Keyword Search (BM25)"]
    H1 --> RRF["Reciprocal Rank Fusion (Top 25)"]
    H2 --> RRF
    RRF --> RR["Cross-Encoder Reranker (Top 5)"]
    RR --> LLM["LLM + Citations Prompt"]
    LLM --> ANS["Grounded Answer"]""",
        "analogy_en": "Standard LLM is a closed-book exam from memory (can hallucinate). <strong>RAG</strong> is an open-book exam: first fetch the exact 5 relevant pages using <strong>Hybrid Search + Reranker</strong>, hand them to the LLM, and tell it: 'Answer ONLY from these pages and cite the source.'",
        "analogy_hi": "Normal LLM bina kitaab ke exam dene jaisa hai (bhool sakta hai ya fek sakta hai). <strong>RAG</strong> ek Open-Book exam hai: pehle <strong>Vector + Keyword Search + Reranker</strong> se exact 5 sahi paragraphs nikalo, aur LLM ko bolo ki sirf inhi paragraphs ko padh kar jawab aur source do.",
        "core_en": """<ul>
<li><strong>Chunking Strategies:</strong> RecursiveCharacterTextSplitter (500–800 tokens with 10–15% overlap so sentences aren't cut in half), Document-aware (Markdown/Header chunking), and Parent-Child (search small 200-token chunks, feed full 1000-token parent to LLM).</li>
<li><strong>Why Hybrid Search (Vector + BM25)?</strong> Vector search understands synonyms ('refund' ≈ 'money back') but fails on exact IDs/SKUs/error codes (<code>ERR_504</code>, <code>#ORD-991</code>). Combining BM25 keyword + Vector via <strong>Reciprocal Rank Fusion (RRF)</strong> gives best recall.</li>
<li><strong>Reranking (Huge Accuracy Boost!):</strong> Vector retrieval (Bi-Encoder) is fast but coarse. Fetch Top 25 candidates, then run a <strong>Cross-Encoder Reranker</strong> (Cohere Rerank / BGE-Reranker) to score (Query, Chunk) pairs together and pick the sharpest Top 5.</li>
<li><strong>Vector DBs:</strong> <code>pgvector</code> (HNSW index right inside PostgreSQL—best if you already run Django+Postgres!), Pinecone/Qdrant (managed scale), FAISS (in-memory prototype).</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>Chunking Strategies:</strong> Bahut bada chunk = noise; bahut chhota chunk = context gayab. Best practice: 500–800 tokens with 15% overlap, ya <strong>Parent-Child Chunking</strong> (search chhote chunk par, LLM ko bada parent paragraph do).</li>
<li><strong>Hybrid Search (Vector + BM25):</strong> Vector search meaning samajhta hai par exact order ID ya error code (<code>ERR_402</code>) miss kar deta hai. Isliye <strong>Vector + BM25 Keyword</strong> ko RRF formula se milana production standard hai.</li>
<li><strong>Reranking (Sabse Bada Quality Jump):</strong> Pehle top 25 chunks fast nikaalo, fir <strong>Cross-Encoder Reranker</strong> (jaise BGE-Reranker / Cohere) se unko dobara score karke top 5 best chunks LLM ko do.</li>
<li><strong>Vector DB Choice:</strong> Agar Django/PostgreSQL pehle se chal raha hai to <code>pgvector</code> (HNSW index) sabse best hai — transactional metadata + vector join ek hi query me ho jaata hai!</li>
</ul>""",
        "code_title": "Django + pgvector: Hybrid Retrieval & Metadata Filtering",
        "code": """from pgvector.django import CosineDistance
from django.contrib.postgres.search import SearchVector, SearchRank

def hybrid_retrieve(query_text, query_embedding, tenant_id, top_k=5):
    # 1. Pre-filter by tenant_id for strict multi-tenant security!
    qs = DocChunk.objects.filter(tenant_id=tenant_id)

    # 2. Vector similarity (Dense)
    vec_hits = list(
        qs.annotate(dist=CosineDistance("embedding", query_embedding))
          .order_by("dist")[:20]
    )

    # 3. Full-text keyword match (Sparse)
    kw_hits = list(
        qs.annotate(rank=SearchRank(SearchVector("content"), query_text))
          .filter(rank__gt=0.05)
          .order_by("-rank")[:20]
    )
    # Combine via Reciprocal Rank Fusion (RRF), then Rerank -> top_k
    return rrf_and_rerank(query_text, vec_hits, kw_hits, top_k=top_k)""",
        "sde2_answer_en": "For production RAG, naive vector search alone isn't enough. I implement metadata pre-filtering (tenant ACLs), Hybrid Search (BM25 + pgvector HNSW), Parent-Child chunking, and a Cross-Encoder Reranker on the top 25 candidates before passing top 5 chunks to the LLM.",
        "sde2_answer_hi": "Production RAG me sirf simple vector search kaafi nahi hoti. Main multi-tenant metadata filtering, Hybrid Search (BM25 + pgvector HNSW), Parent-Child chunking, aur top-25 par Cross-Encoder Reranker lagakar top-5 sharp chunks hi LLM ko bhejta hoon.",
        "qa": [
            {
                "q_en": "How do you decide chunk size and overlap in RAG?",
                "q_hi": "RAG me chunk size aur overlap kaise decide karte hain?",
                "a_en": "Too small (100 tokens) loses context; too large (2000 tokens) dilutes embedding meaning and adds noise. Usually 400–800 tokens with 10–15% overlap works well, or use Parent-Child retrieval (index 200-token child chunks, return 1000-token parent). Validate with RAGAS Context Precision/Recall.",
                "a_hi": "Chhote chunks me context toot jaata hai, bade chunks me embedding blur ho jaati hai. 400–800 tokens + 15% overlap best start hota hai, ya Parent-Child strategy use karke RAGAS metrics se tune karte hain."
            },
            {
                "q_en": "Bi-Encoder vs Cross-Encoder — what is the difference in RAG?",
                "q_hi": "RAG me Bi-Encoder aur Cross-Encoder me kya difference hota hai?",
                "a_en": "Bi-Encoder embeds query and documents separately (fast vector DB search over millions of docs). Cross-Encoder processes [query + document] together through attention (much more accurate, slower—so used only as a Reranker on top 20–30 hits).",
                "a_hi": "Bi-Encoder query aur docs ko alag-alag embed karta hai (lakhon docs par fast search ke liye). Cross-Encoder query aur doc ko ek sath padhta hai — zyada accurate par slow hota hai, isliye sirf top 25 results ko rerank karne ke liye use hota hai."
            },
            {
                "q_en": "What is HyDE (Hypothetical Document Embeddings)?",
                "q_hi": "HyDE kya hota hai aur kab kaam aata hai?",
                "a_en": "When a user query is short/vague, the LLM first generates a hypothetical ideal answer, and we embed THAT answer to search the vector DB—since answers match stored documents much closer than short questions.",
                "a_hi": "Jab user ka sawal bahut chhota ya unclear ho, to LLM pehle ek kalpanik (hypothetical) answer banata hai aur us answer ki embedding se Vector DB search hoti hai — isse matching accuracy badh jaati hai."
            }
        ]
    },
    {
        "slug": "langchain",
        "order": 5,
        "track": "genai",
        "badge": "Step 05 · GenAI Journey",
        "title": "LangChain: LCEL Chains, Tools, Retrievers & Agents",
        "subtitle": "LCEL Pipe Syntax, Runnables, Retrievers, Structured Output, Tool Binding",
        "image": None,
        "mermaid": """flowchart LR
    IN["User Input"] --> P["ChatPromptTemplate"]
    IN --> RET["Retriever (pgvector)"]
    RET --> P
    P --> LLM["ChatOpenAI.with_structured_output()"]
    LLM --> OUT["Parsed Result / Tool Call"]""",
        "analogy_en": "LangChain's <strong>LCEL (LangChain Expression Language)</strong> is like Unix pipes (<code>prompt | llm | parser</code>): modular building blocks snapped together that automatically get streaming, async (<code>ainvoke</code>), and batching for free.",
        "analogy_hi": "LangChain ka <strong>LCEL</strong> Linux pipes (<code>prompt | llm | parser</code>) jaisa hai: har component ek block hai jise jodte hi streaming, async (<code>ainvoke</code>), aur parallel execution automatic mil jaata hai.",
        "core_en": """<ul>
<li><strong>LCEL &amp; Runnables:</strong> Every step implements <code>invoke</code>, <code>ainvoke</code>, <code>stream</code>, and <code>batch</code>. <code>RunnableParallel</code> runs retrieval and metadata lookup concurrently.</li>
<li><strong>Retrievers:</strong> Unified interface (<code>retriever.invoke(query)</code>) supporting multi-query retrieval, contextual compression, and ensemble (BM25 + Vector) retrievers.</li>
<li><strong>Tool Binding:</strong> Decorate Python functions with <code>@tool</code> (including type hints &amp; docstrings), then call <code>llm.bind_tools([search_orders, issue_refund])</code>.</li>
<li><strong>When NOT to use LangChain:</strong> For simple 1-prompt API calls, raw OpenAI SDK is cleaner and has zero abstraction overhead. Use LangChain/LangGraph for complex orchestration, retrievers, and stateful workflows.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>LCEL Pipe Architecture:</strong> Har step ek <code>Runnable</code> hai — <code>RunnableParallel</code> se aap multiple retrievers ek sath parallel chala sakte hain.</li>
<li><strong>@tool Integration:</strong> Kisi bhi Python function par <code>@tool</code> lagakar docstring likho, aur <code>llm.bind_tools([...])</code> se LLM use call karne layak ban jaata hai.</li>
<li><strong>Senior SDE-2 Opinion (Honest Trade-off!):</strong> Simple ek prompt call ke liye LangChain zabardasti mat lagao (raw SDK fast aur clean hai). LangChain/LangGraph tab use karein jab multi-step pipelines, retrievers, ya stateful tool loops chahiye.</li>
</ul>""",
        "code_title": "LangChain LCEL: Parallel Retrieval + Prompt + Pydantic Output",
        "code": """from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableParallel, RunnablePassthrough
from langchain_openai import ChatOpenAI

prompt = ChatPromptTemplate.from_template(
    "Answer ONLY from context:\\n{context}\\n\\nQuestion: {question}"
)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

rag_chain = (
    RunnableParallel({"context": retriever, "question": RunnablePassthrough()})
    | prompt
    | llm
)
# Async execution for FastAPI / ASGI Django
# answer = await rag_chain.ainvoke("How do I cancel an order?")""",
        "sde2_answer_en": "I know both raw SDKs and LangChain LCEL. For simple single-step calls, I prefer raw OpenAI SDK for debuggability and minimal dependencies; for multi-retriever RAG or tool pipelines, LCEL gives built-in async, streaming, and LangSmith tracing.",
        "sde2_answer_hi": "Simple single-step API calls ke liye main raw OpenAI SDK prefer karta hoon kyunki debugging asaan hoti hai. Lekin complex RAG pipelines, parallel retrievers aur LangSmith tracing ke liye LangChain LCEL aur LangGraph best kaam karte hain.",
        "qa": [
            {
                "q_en": "What are the pros and cons of using LangChain in production?",
                "q_hi": "Production me LangChain use karne ke fayde aur nuksan (trade-offs) kya hain?",
                "a_en": "Pros: unified interfaces across LLM/VectorDB swaps, LCEL async/streaming, LangSmith observability. Cons: rapid breaking changes, heavy abstraction layers that can hide prompt payloads during debugging.",
                "a_hi": "Fayde: LLM/VectorDB switch karna asaan, built-in streaming/async aur LangSmith tracing. Nuksan: extra abstraction layers se kabhi-kabhi raw prompt debug karna mushkil hota hai aur versions jaldi change hote hain."
            }
        ]
    },
    {
        "slug": "agentic-ai",
        "order": 6,
        "track": "genai",
        "badge": "Step 06 · GenAI Journey",
        "title": "Agentic AI: Tool Calling, Planning & Autonomous Agents",
        "subtitle": "ReAct Loop (Reason + Act), Tool Calling, Planning, Reflection, Guardrails",
        "image": None,
        "mermaid": """flowchart TD
    Q["Goal: 'Refund delayed order #102'"] --> T["Thought: Check order status first"]
    T --> A["Action: call get_order_status('#102')"]
    A --> O["Observation: Delivered 90m late"]
    O --> T2["Thought: Policy allows ₹100 coupon"]
    T2 --> A2["Action: call issue_coupon('#102', 100)"]
    A2 --> F["Final Reply to Customer"]""",
        "analogy_en": "A regular chatbot is like an FAQ brochure—it only talks. An <strong>AI Agent</strong> has hands (Tools): it thinks, checks your database/APIs, reads the result, decides the next step (<strong>ReAct loop</strong>), and completes the task end-to-end.",
        "analogy_hi": "Normal chatbot sirf baat kar sakta hai. <strong>AI Agent</strong> ke paas haath (Tools) hote hain: wo pehle sochta hai, database/API tool call karta hai, result dekhta hai, fir agla step decide karta hai (<strong>ReAct Loop</strong>) aur kaam khatam karta hai.",
        "core_en": """<ul>
<li><strong>Tool / Function Calling Reality:</strong> The LLM does NOT run code! It outputs a structured JSON request (<code>{"tool": "get_order", "args": {"id": 102}}</code>). Your Python backend executes the function safely and feeds the result back as an Observation.</li>
<li><strong>Planning Patterns:</strong> <em>ReAct</em> (step-by-step Thought → Action → Observation), <em>Plan-and-Execute</em> (planner makes a 5-step checklist first, executor runs each), <em>Reflection</em> (critic agent checks output for bugs before returning).</li>
<li><strong>Production Guardrails (SDE-2 Must!):</strong> Max iteration limit (e.g., <code>max_steps=6</code> so agents don't loop infinitely and burn $50), read-only vs write-tool permissions, and schema validation on tool arguments.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>Tool Calling Ka Asli Sach:</strong> LLM khud Python code run NAHI karta! LLM sirf JSON batata hai ki <em>"ye function in arguments ke sath chalao"</em>. Aapka Django/Python server code chalakar result wapas LLM ko deta hai.</li>
<li><strong>Agent Patterns:</strong> <em>ReAct</em> (Think → Act → Observe loop), <em>Plan-and-Execute</em> (pehle poora plan banana, fir execute karna), aur <em>Reflection</em> (khud ke answer ki galti pakadna).</li>
<li><strong>Safety Guardrails:</strong> Infinite loop aur bill fatne se bachane ke liye hamesha <code>max_iterations=6</code>, token budget cap, aur write/delete tools par strict permission checks lagana zaroori hai.</li>
</ul>""",
        "code_title": "Python: Safe ReAct Tool Loop with Max-Step Guardrail",
        "code": """MAX_STEPS = 5

def run_agent(user_query, tools_map):
    messages = [{"role": "user", "content": user_query}]
    for step in range(MAX_STEPS):
        resp = client.chat.completions.create(
            model="gpt-4o-mini", messages=messages, tools=TOOL_SCHEMAS
        )
        msg = resp.choices[0].message
        messages.append(msg)
        if not msg.tool_calls:
            return msg.content  # Final answer reached!

        for tc in msg.tool_calls:
            fn = tools_map[tc.function.name]
            result = fn(**json.loads(tc.function.arguments))
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": str(result)})

    return "Stopped safely: max agent steps reached." """,
        "sde2_answer_en": "An agent is an LLM inside a controlled while-loop with tools. Because the LLM never executes code directly, our backend enforces authorization, argument validation, idempotency on write actions, and a strict <code>max_steps</code> cap to prevent runaway cost loops.",
        "sde2_answer_hi": "Agent basically ek controlled while-loop hai jahan LLM tools choose karta hai aur hamara backend execute karta hai. Production me write actions par idempotency, user permission checks, aur infinite loop rokne ke liye <code>max_steps</code> limit lagana mandatory hota hai.",
        "qa": [
            {
                "q_en": "How do you prevent an autonomous agent from getting stuck in an infinite loop?",
                "q_hi": "Autonomous AI agent ko infinite loop me fasne se kaise rokte hain?",
                "a_en": "Enforce a hard max_steps / max_tokens cap, detect repeated identical tool calls with identical args, return clear error hints from tools so the LLM adapts, and add timeouts.",
                "a_hi": "Hard max_steps aur max_tokens limit lagate hain, same tool+args repeat hone par loop break karte hain, aur tool errors ko clear hint ke sath return karte hain taaki LLM rasta badal sake."
            }
        ]
    },
]
