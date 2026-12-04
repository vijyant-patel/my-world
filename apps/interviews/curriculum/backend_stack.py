# Modules 12 to 16: 5 YOE Python Backend, Distributed Systems, Databases & Cloud Stack

BACKEND_STACK_TOPICS = [
    {
        "slug": "python-django-fastapi-flask-odoo",
        "order": 12,
        "track": "backend",
        "badge": "5 YOE · Core Stack",
        "title": "Python Core, Django ORM, FastAPI, Flask & Odoo Internals",
        "subtitle": "GIL, Asyncio vs Multiprocessing, ASGI vs WSGI, Django ORM N+1, FastAPI, Flask, Odoo",
        "image": "interviews/images/django_backend_arch.jpg",
        "mermaid": """flowchart LR
    C["Client Request"] --> LB["Nginx / AWS ALB"]
    LB --> S{"WSGI vs ASGI"}
    S -- "Sync (Django/Flask)" --> G["Gunicorn Workers (Threads/Processes)"]
    S -- "Async (FastAPI/Django ASGI)" --> U["Uvicorn Event Loop (async/await)"]
    G --> ORM["Django ORM: select_related / prefetch_related"]
    U --> ORM
    ORM --> DB["PostgreSQL (Indexed Queries)"]""",
        "analogy_en": "Python's <strong>GIL</strong> is like having only one chef at the stove (CPU work runs one thread at a time), while <strong>Asyncio</strong> is like one smart waiter serving 100 tables concurrently while food cooks in the background (I/O wait). And <strong>select_related</strong> fetches parent + child data in 1 trip instead of 101 trips (N+1 bug)!",
        "analogy_hi": "Python ka <strong>GIL</strong> aisa hai ki kitchen me ek time par ek hi chef chulha chala sakta hai (CPU tasks). Lekin <strong>Asyncio</strong> ek smart waiter jaisa hai jo ek order kitchen me dekar turant doosri table ka order le aata hai (I/O wait). Aur Django ORM me <strong>select_related</strong> 101 baar fridge kholne ke bajaye 1 hi baar me saara samaan le aata hai!",
        "core_en": """<ul>
<li><strong>Python GIL &amp; Concurrency (90% Interview Question!):</strong>
  - <em>GIL (Global Interpreter Lock):</em> Allows only 1 thread to execute Python bytecode at a time.<br>
  - <em>I/O-bound (DB, HTTP, LLM APIs):</em> Use <code>asyncio</code> (FastAPI/ASGI) or <code>threading</code> (GIL is released during I/O!).<br>
  - <em>CPU-bound (ML, Image/PDF processing):</em> Use <code>multiprocessing</code> or Celery worker processes.</li>
<li><strong>Django ORM N+1 Fix:</strong>
  - <code>select_related('user')</code> → SQL <code>INNER JOIN</code> for ForeignKey / OneToOne (single query).<br>
  - <code>prefetch_related('items')</code> → Separate <code>WHERE id IN (...)</code> query + Python join for ManyToMany / reverse FK.<br>
  - Use <code>only()</code>, <code>defer()</code>, <code>F()</code> expressions (atomic DB updates avoiding race conditions!), and <code>bulk_create()</code>.</li>
<li><strong>Django vs FastAPI vs Flask vs Odoo:</strong>
  - <em>Django + DRF:</em> Batteries-included (ORM, Admin, Auth, Migrations)—ideal for monolithic core ERPs, dashboards, complex relational logic.<br>
  - <em>FastAPI:</em> Native ASGI <code>async/await</code> + Pydantic validation + auto OpenAPI docs—ideal for high-throughput microservices, WebSockets, and LLM/RAG inference APIs.<br>
  - <em>Flask:</em> Lightweight micro-framework with Blueprints for small custom services.<br>
  - <em>Odoo:</em> Modular Python ERP framework with its own ORM (<code>models.Model</code>, <code>@api.depends</code>, XML views/inherits) great for inventory/accounting/sales workflows.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>GIL Aur Concurrency (Sabse Zyada Pucha Jaane Wala Sawal):</strong>
  - <em>GIL:</em> Ek process me ek time par ek hi thread Python bytecode chalata hai.<br>
  - <em>I/O-bound (DB/API/OpenAI calls):</em> <code>asyncio</code> (FastAPI) ya threading use karo kyunki network wait ke dauran GIL release ho jaata hai.<br>
  - <em>CPU-bound (Data crunching/PDF):</em> <code>multiprocessing</code> ya alag Celery worker processes chalao.</li>
<li><strong>Django ORM Performance:</strong>
  - <em>N+1 Problem:</em> Loop me har order ka <code>order.user.name</code> nikaalne se 101 queries chalti hain. Fix: <code>select_related('user')</code> (SQL JOIN) ya <code>prefetch_related('items')</code> (2 queries total).<br>
  - <em>Race Condition Fix:</em> Balance update karte waqt <code>F('balance') + 100</code> ya <code>select_for_update()</code> use karein.</li>
<li><strong>Django vs FastAPI vs Flask vs Odoo:</strong>
  - <em>Django:</em> Complex ERP, Admin, Auth, fast product delivery.<br>
  - <em>FastAPI:</em> Async microservices, LLM streaming, ultra-fast Pydantic APIs.<br>
  - <em>Flask:</em> Lightweight custom APIs / Blueprints.<br>
  - <em>Odoo:</em> Modular ERP customization (ORM models, XML views, inventory/ERP connectors).</li>
</ul>""",
        "code_title": "Django ORM: Fixing N+1 Queries & Atomic Balance Update (Zero Race Condition)",
        "code": """from django.db import transaction
from django.db.models import F

# 1. N+1 Fix: 100 orders fetched in just 2 SQL queries instead of 101+
orders = (
    Order.objects
    .select_related("customer", "restaurant")   # FK -> SQL JOIN
    .prefetch_related("items__menu_item")       # Reverse FK / M2M -> IN query
    .only("id", "status", "total", "customer__name", "restaurant__name")
)

# 2. Race-Condition Safe Wallet Deduction inside Transaction
with transaction.atomic():
    wallet = Wallet.objects.select_for_update().get(user_id=user_id)
    if wallet.balance < amount:
        raise ValueError("Insufficient funds")
    Wallet.objects.filter(pk=wallet.pk).update(balance=F("balance") - amount)""",
        "sde2_answer_en": "In 5 years of building with Django, FastAPI, Flask, and Odoo, my rule is: pick Django when relational integrity, Admin, and rapid CRUD matter; pick FastAPI for async high-concurrency microservices or GenAI streaming; eliminate ORM N+1 bottlenecks early using <code>select_related</code>/<code>prefetch_related</code> and Django Debug Toolbar; and guard all financial mutations with <code>transaction.atomic()</code> + <code>select_for_update()</code>.",
        "sde2_answer_hi": "5 saal ke Python experience me main relational/ERP apps ke liye Django aur high-concurrency async microservices/GenAI APIs ke liye FastAPI choose karta hoon. Performance ke liye <code>select_related</code>/<code>prefetch_related</code> se N+1 queries hatata hoon aur financial updates hamesha <code>transaction.atomic()</code> + <code>select_for_update()</code> ke andar karta hoon.",
        "qa": [
            {
                "q_en": "What is the exact difference between select_related and prefetch_related in Django?",
                "q_hi": "Django ORM me select_related aur prefetch_related me kya farq hai?",
                "a_en": "select_related performs a SQL JOIN in a single query and is used for single-valued relationships (ForeignKey, OneToOne). prefetch_related runs a separate query for the related table using WHERE id IN (...) and joins in Python—used for ManyToMany and reverse ForeignKeys.",
                "a_hi": "select_related SQL JOIN karke 1 hi query me data laata hai (ForeignKey / OneToOne ke liye). prefetch_related alag query chalakar Python me jodta hai (ManyToMany / reverse ForeignKey ke liye)."
            },
            {
                "q_en": "WSGI vs ASGI — when does Django need ASGI?",
                "q_hi": "WSGI aur ASGI me kya difference hai aur Django ko ASGI kab chahiye?",
                "a_en": "WSGI is synchronous (one request per thread/worker at a time). ASGI is asynchronous and supports long-lived connections like WebSockets (Django Channels), Server-Sent Events (LLM token streaming), and concurrent async views.",
                "a_hi": "WSGI synchronous hai (ek time par ek request per thread). ASGI asynchronous hai — WebSockets (real-time rider tracking), SSE LLM streaming, aur concurrent async views ke liye ASGI zaroori hai."
            }
        ]
    },
    {
        "slug": "apis-auth-connectors-scraping",
        "order": 13,
        "track": "backend",
        "badge": "5 YOE · APIs & Integrations",
        "title": "REST APIs, OAuth2/JWT Auth, Connectors, PrestaShop & Web Scraping",
        "subtitle": "REST Idempotency, OAuth2/JWT, PrestaShop Modules, 3rd-Party Connectors, BS4/Selenium, AJAX",
        "image": None,
        "mermaid": """flowchart LR
    CL["Client / JS AJAX"] -- "Authorization: Bearer JWT" --> GW["API Gateway / DRF Auth"]
    GW --> IDEM{"Idempotency-Key\nin Redis?"}
    IDEM -- "Duplicate Retry" --> CACHED["Return Saved Response (No Double Charge)"]
    IDEM -- "New Key" --> SVC["Django Service / PrestaShop Connector"]
    SVC --> SCR["Celery Headless Scraping (BS4 / Selenium)"]""",
        "analogy_en": "An <strong>Idempotency Key</strong> is like a token number on a restaurant order: if your phone network drops and the app retries the 'Pay ₹500' button 3 times, the server checks the same token and charges you only ONCE. And <strong>JWT</strong> is a digitally signed VIP wristband—the server verifies the signature instantly without hitting the database on every click.",
        "analogy_hi": "<strong>Idempotency Key</strong> ek unique token number hai: agar network glitch ki wajah se payment request 3 baar fire ho jaye, to server same key dekh kar paisa sirf 1 hi baar kaatega! Aur <strong>JWT</strong> ek signed VIP pass hai jise server bina DB check kiye turant verify kar leta hai.",
        "core_en": """<ul>
<li><strong>OAuth2 &amp; JWT Best Practices:</strong> Short-lived Access Token (5–15 mins) + HttpOnly Secure Refresh Token with Rotation &amp; Redis JTI Blacklist for instant logout/revocation. Know Authorization Code + PKCE flow for OAuth2.</li>
<li><strong>REST API Idempotency &amp; Pagination:</strong> Use <code>Idempotency-Key</code> header backed by Redis/DB for POST payments/orders. Use <strong>Cursor Pagination</strong> over Offset Pagination on large tables (Offset 100,000 is O(N) slow; Cursor is O(1) indexed!).</li>
<li><strong>Connector &amp; PrestaShop/Odoo Integrations:</strong> Built webhook + polling sync connectors (PrestaShop PHP/REST API ↔ Odoo/Django ERP) handling schema mapping, rate-limit throttling, incremental cursor sync (<code>updated_after</code>), and Dead-Letter Queues for failed syncs.</li>
<li><strong>Scalable Web Scraping (BeautifulSoup &amp; Selenium) + JS/AJAX:</strong> Use <code>requests</code>/<code>httpx</code> + BeautifulSoup for static HTML (10x faster); reserve headless Selenium/Playwright strictly for JS-rendered SPAs, running inside Celery worker pools with proxy rotation and exponential backoff. On frontend, use Fetch/AJAX/jQuery with CSRF headers &amp; debounced search.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>OAuth2 &amp; JWT Security:</strong> Short-lived Access Token (15 min) + Refresh Token Rotation + logout ke liye Redis Token Blacklist. OAuth2 Authorization Code Flow interview me zaroor poochte hain.</li>
<li><strong>Idempotency &amp; Cursor Pagination:</strong> Payment/Order POST APIs me <code>Idempotency-Key</code> use karein. Bade tables par <code>OFFSET 100000</code> slow hota hai — hamesha indexed <strong>Cursor Pagination</strong> use karein.</li>
<li><strong>PrestaShop / Odoo Connectors:</strong> 2 systems ko sync karne ke liye incremental sync (<code>updated_at</code> watermark), webhook verification, rate-limit respect, aur failed records ke liye retry/DLQ lagate hain.</li>
<li><strong>Web Scraping (BS4 vs Selenium) + AJAX/jQuery:</strong> Static pages ke liye fast BeautifulSoup/lxml; JS-heavy sites ke liye Selenium headless pool inside Celery workers with proxy rotation.</li>
</ul>""",
        "code_title": "Django/DRF: Redis-Backed Idempotency Middleware Pattern for Payment/Order APIs",
        "code": """from django.core.cache import cache
from rest_framework.response import Response

def create_order_idempotent(request):
    idem_key = request.headers.get("Idempotency-Key")
    if not idem_key:
        return Response({"error": "Idempotency-Key required"}, status=400)

    cache_key = f"idem:order:{request.user.id}:{idem_key}"
    cached_resp = cache.get(cache_key)
    if cached_resp:
        return Response(cached_resp, status=200)  # Safe retry!

    # Acquire short lock to prevent concurrent duplicate race
    if not cache.add(f"lock:{cache_key}", "1", timeout=10):
        return Response({"error": "Request in progress"}, status=409)

    result = process_order_and_payment(request.user, request.data)
    cache.set(cache_key, result, timeout=86400)
    return Response(result, status=201)""",
        "sde2_answer_en": "For reliable APIs and e-commerce/ERP connectors (like PrestaShop ↔ Django/Odoo), I enforce idempotency keys on mutating POST endpoints, cursor pagination for scale, short-lived JWTs with Redis revocation lists, and decouple slow Selenium/BS4 scraping jobs into Celery queues with retries and rate-limiters.",
        "sde2_answer_hi": "Reliable APIs aur PrestaShop/Odoo connectors ke liye main mutating POST endpoints par Idempotency Keys, bade datasets par Cursor Pagination, JWT + Redis blacklist auth, aur slow Selenium/BS4 scraping ko Celery workers + proxy/rate-limit control ke sath chalata hoon.",
        "qa": [
            {
                "q_en": "How do you invalidate/logout a stateless JWT token immediately?",
                "q_hi": "Stateless JWT token ko turant logout/revoke kaise karte hain?",
                "a_en": "Keep Access Token lifetime short (5–15 min) and maintain a lightweight Redis blacklist keyed by the token's unique jti claim with TTL equal to remaining token expiry. On logout or password reset, blacklist the jti and delete the Refresh Token.",
                "a_hi": "Access Token ko chhota (10–15 min) rakhte hain aur Redis me token ki `jti` ID ko remaining expiry TTL ke sath blacklist me daal dete hain, aur Refresh Token delete kar dete hain."
            },
            {
                "q_en": "Why is Cursor Pagination preferred over Offset Pagination at 5M+ rows?",
                "q_hi": "50 lakh+ rows par Offset Pagination ke bajaye Cursor Pagination kyun use hota hai?",
                "a_en": "OFFSET 1000000 forces PostgreSQL to scan and discard 1,000,000 rows first (O(N)). Cursor pagination uses an indexed WHERE id > last_seen_id LIMIT 20 (O(log N)), staying fast even on page 50,000.",
                "a_hi": "OFFSET lagane se DB ko pehle 10 lakh rows scan karke discard karni padti hain (bahut slow). Cursor pagination indexed `WHERE id > last_id LIMIT 20` use karta hai jo hamesha fast rehta hai."
            }
        ]
    },
    {
        "slug": "redis-celery-kafka",
        "order": 14,
        "track": "backend",
        "badge": "5 YOE · Distributed Async",
        "title": "Redis, Celery & Kafka: Caching, Task Queues & Event-Driven Architecture",
        "subtitle": "Redis Caching/Locks/Geo, Celery Retries/DLQ, Kafka Partitions/Consumer Groups",
        "image": None,
        "mermaid": """flowchart LR
    API["Django / FastAPI"] -- "1. Fast Read/Lock/Geo" --> RED["Redis (Cache + Locks + GEO)"]
    API -- "2. Background Job" --> CEL["Celery Worker (Email, PDF, Scraping)"]
    API -- "3. Domain Event: OrderPlaced" --> KAF["Kafka Topic (3 Partitions)"]
    KAF --> C1["Consumer Group A: Rider Dispatch"]
    KAF --> C2["Consumer Group B: Analytics / Billing"]""",
        "analogy_en": "<strong>Redis</strong> is your desk sticky-note (ultra-fast sub-millisecond memory &amp; locks). <strong>Celery</strong> is a personal assistant to whom you hand specific chores ('send this invoice email, retry if SMTP fails'). <strong>Kafka</strong> is a multi-lane highway broadcast log where one 'OrderPlaced' event triggers 5 independent microservices at once without coupling them!",
        "analogy_hi": "<strong>Redis</strong> aapke table par rakhi sticky-note hai (sub-millisecond cache, locks, live rider location). <strong>Celery</strong> ek assistant hai jise aap specific kaam dete ho ('ye PDF bhejo aur fail ho to retry karo'). Aur <strong>Kafka</strong> ek event highway hai jahan ek 'OrderPlaced' event dalte hi Kitchen, Rider, Billing aur Notification services sab alag-alag listen kar leti hain!",
        "core_en": """<ul>
<li><strong>Redis Mastery:</strong>
  - <em>Structures:</em> Strings (cache/counters), Hashes (session/cart), Sorted Sets (leaderboards/rate-limiting), <strong>GEO (<code>GEOADD</code>/<code>GEORADIUS</code> for nearby delivery riders!)</strong>.<br>
  - <em>Cache Patterns:</em> Cache-Aside (app checks Redis -> on miss reads DB -> sets Redis with TTL).<br>
  - <em>Problems &amp; Fixes:</em> <strong>Cache Stampede</strong> (thundering herd when hot key expires -> fix with single-flight mutex lock or probabilistic early refresh); <strong>Distributed Lock</strong> (<code>SET lock_key val NX PX 10000</code>). Eviction: <code>allkeys-lru</code>.</li>
<li><strong>Celery Best Practices:</strong>
  - Always set <code>acks_late=True</code> (so crashed worker doesn't lose tasks) AND make tasks <strong>idempotent</strong>!<br>
  - Use exponential backoff retries (<code>autoretry_for</code>, <code>retry_backoff=True</code>), <code>task_time_limit</code>, separate queues for fast vs heavy jobs, and a Dead-Letter Queue (DLQ) for failures.</li>
<li><strong>Kafka Event-Driven Architecture:</strong>
  - <em>Partitions = Parallelism:</em> Key events by <code>order_id</code> or <code>restaurant_id</code> so all events for one order go to the SAME partition (strict ordering!).<br>
  - <em>Consumer Groups:</em> Multiple services get their own copy of every event; consumers within ONE group split partitions.<br>
  - <em>Celery vs Kafka:</em> Celery = task queue (command: 'do X'); Kafka = durable distributed event log (fact: 'X happened', replayable for 7+ days).</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>Redis Deep-Dive:</strong>
  - <em>Use cases:</em> Cache-Aside pattern, Sorted Sets se Sliding-Window Rate Limiter, Distributed Lock (<code>SET key val NX PX</code>), aur <strong>Redis GEO</strong> (nearby delivery riders search karne ke liye).<br>
  - <em>Cache Stampede:</em> Ek popular key expire hote hi 10,000 requests ek sath DB par toot padti hain — solution: mutex lock ya staggered TTL jitter.</li>
<li><strong>Celery Reliability Rules:</strong>
  - <code>acks_late=True</code> + <strong>Idempotent tasks</strong> (taaki task dobara chale to double email/charge na ho).<br>
  - <code>retry_backoff=True</code>, hard time limits, aur heavy vs urgent tasks ke liye alag queues (<code>high_priority</code>, <code>default</code>).</li>
<li><strong>Kafka vs Celery (Classic 5-YOE Question!):</strong>
  - <em>Celery:</em> Task Queue — ek kaam kisi ek worker se karwana aur queue se delete karna.<br>
  - <em>Kafka:</em> Durable Event Log — event publish karke save rakhna taaki multiple microservices (Dispatch, Notification, Analytics) use padh sakein aur zaroorat padne par replay kar sakein. Ordering ke liye Partition Key (<code>order_id</code>) use hota hai!</li>
</ul>""",
        "code_title": "Celery Task with Idempotency, Late Ack & Exponential Backoff + Kafka Partitioning",
        "code": """from celery import shared_task
from django.core.cache import cache

@shared_task(bind=True, acks_late=True, max_retries=4, retry_backoff=True, soft_time_limit=30)
def send_order_confirmation(self, order_id):
    # Idempotency guard so retries never send duplicate alerts
    if not cache.add(f"sent_confirm:{order_id}", 1, timeout=3600):
        return "Already processed"
    try:
        dispatch_notification(order_id)
    except TemporaryNetworkError as exc:
        cache.delete(f"sent_confirm:{order_id}")
        raise self.retry(exc=exc)

# Kafka Producer: Same order_id -> same partition -> guaranteed event order!
# producer.send("order-events", key=str(order_id).encode(), value=event_bytes)""",
        "sde2_answer_en": "I use Redis for sub-ms caching, distributed locks, and GEO rider lookups (protecting hot keys with mutex locks against cache stampedes). I use Celery with <code>acks_late=True</code> and idempotent retries for async jobs, and Kafka partitioned by <code>order_id</code> for decoupled, replayable event-driven microservice workflows.",
        "sde2_answer_hi": "Main Redis ko cache, distributed locks (`NX PX`) aur GEO rider tracking ke liye use karta hoon (cache stampede se bachav ke sath). Job processing ke liye Celery (`acks_late=True` + idempotent tasks) aur microservices event-driven architecture ke liye Kafka (`order_id` partition key ke sath) use karta hoon.",
        "qa": [
            {
                "q_en": "When do you choose Kafka vs Celery (with Redis/RabbitMQ)?",
                "q_hi": "Kafka aur Celery/RabbitMQ me se kab kaunsa choose karna chahiye?",
                "a_en": "Use Celery when you have background work/commands ('resize image', 'send email') consumed once and discarded. Use Kafka when multiple decoupled services need to react to domain events ('OrderCreated', 'RiderAssigned'), require strict per-key ordering, high throughput (100k+ msg/s), or event replayability.",
                "a_hi": "Celery tab jab ek specific background job kisi ek worker se karwani ho. Kafka tab jab ek event ('OrderCreated') ko multiple microservices ne independently sunna ho, ordering chahiye ho, ya purane events replay karne hon."
            },
            {
                "q_en": "What is Cache Stampede (Thundering Herd) and how do you fix it?",
                "q_hi": "Cache Stampede kya hota hai aur ise kaise solve karte hain?",
                "a_en": "When a heavily accessed cache key expires, hundreds of concurrent requests miss Redis simultaneously and hammer the DB. Fixes: acquire a short Redis NX lock so only 1 request rebuilds the cache while others wait briefly, add random jitter to TTLs, or refresh proactively in background.",
                "a_hi": "Jab koi bahut popular cache key expire hoti hai to hazaaron requests ek sath DB par attack karti hain. Fix: Redis NX lock lagao taaki sirf 1 request DB se cache rebuild kare, ya TTL me random jitter add karo."
            }
        ]
    },
    {
        "slug": "databases-postgres-mysql-mongo",
        "order": 15,
        "track": "backend",
        "badge": "5 YOE · Databases",
        "title": "Databases Deep-Dive: PostgreSQL, MySQL & MongoDB",
        "subtitle": "B-Tree/GIN Indexes, EXPLAIN ANALYZE, ACID & Isolation Levels, Deadlocks, MongoDB",
        "image": None,
        "mermaid": """flowchart TD
    Q["Slow Query (850ms)"] --> EXP["Run EXPLAIN ANALYZE"]
    EXP --> S{"Seq Scan or Index Scan?"}
    S -- "Seq Scan on 5M rows" --> IDX["Add Composite / Partial B-Tree Index"]
    S -- "JSONB / Full-Text" --> GIN["Add GIN Index"]
    IDX --> FAST["Index Only Scan (3ms!)"]
    GIN --> FAST""",
        "analogy_en": "A database without an index is reading a 1,000-page textbook from page 1 to find one word (<code>Seq Scan</code>). A <strong>B-Tree Index</strong> is the sorted index at the back of the book. And a <strong>Deadlock</strong> is two people holding one chopstick each and refusing to let go until the database forces one to retry!",
        "analogy_hi": "Bina index ke DB search karna poori 1,000 page ki kitaab shuru se end tak padhne jaisa hai (<code>Seq Scan</code>). <strong>B-Tree Index</strong> kitaab ke peeche wala index page hai jo seedha sahi page par le jaata hai. Aur <strong>Deadlock</strong> tab hota hai jab 2 transactions ek doosre ke locked row ka wait karein — isliye hamesha locks ko same order me lena chahiye.",
        "core_en": """<ul>
<li><strong>Index Mastery:</strong>
  - <em>B-Tree:</em> Default for <code>=</code>, <code>&lt;</code>, <code>&gt;</code>, <code>BETWEEN</code>, <code>ORDER BY</code>.<br>
  - <em>Composite Index Rule (Leftmost Prefix):</em> Index on <code>(user_id, created_at)</code> speeds up <code>WHERE user_id=1</code> AND <code>WHERE user_id=1 AND created_at &gt; ...</code>, but NOT <code>WHERE created_at &gt; ...</code> alone!<br>
  - <em>Partial &amp; GIN Indexes (PostgreSQL):</em> <code>CREATE INDEX ... WHERE is_active = true</code> saves 80% disk space; <code>GIN</code> indexes JSONB, arrays, and full-text search; <code>HNSW</code> indexes <code>pgvector</code> embeddings.</li>
<li><strong>ACID &amp; Isolation Levels:</strong>
  - <em>Read Committed (Postgres default):</em> Prevents dirty reads, allows non-repeatable reads.<br>
  - <em>Repeatable Read (MySQL InnoDB default):</em> Snapshot at txn start.<br>
  - <em>Serializable:</em> Strictest, slowest. For inventory/wallet decrement, use <code>SELECT ... FOR UPDATE</code> (pessimistic lock) or version column (optimistic lock).</li>
<li><strong>PostgreSQL/MySQL vs MongoDB:</strong>
  - <em>Postgres/MySQL:</em> Relational integrity, complex joins, ACID financial ledgers (orders, payments).<br>
  - <em>MongoDB:</em> Flexible nested schemas (restaurant menus with variable addons, scraping dumps, high-write logs) with Aggregation Pipelines and Compound Indexes.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>Indexes (5 YOE Most Asked):</strong>
  - <em>Composite Index Leftmost Rule:</em> Agar index <code>(status, created_at)</code> par hai, to sirf <code>status</code> ya <code>status + created_at</code> fast honge, akele <code>created_at</code> par index kaam nahi karega!<br>
  - <em>Partial Index (Postgres):</em> Sirf <code>WHERE status='PENDING'</code> rows ko index karne se index size 10x chhota aur super fast ho jaata hai.<br>
  - <em>GIN Index:</em> JSONB data aur full-text search ke liye.</li>
<li><strong>Deadlocks &amp; Transactions:</strong>
  - Wallet ya seat booking ke liye <code>SELECT ... FOR UPDATE</code> use karo. Deadlock se bachne ke liye hamesha rows ko consistent order (e.g. sorted <code>id</code> order) me lock karo aur transactions chhote rakho.</li>
<li><strong>SQL (Postgres/MySQL) vs NoSQL (MongoDB):</strong>
  - Financial orders, joins, strict ACID → <strong>PostgreSQL / MySQL</strong>. Nested dynamic data (restaurant menu items, scraped JSON, event logs) → <strong>MongoDB</strong>.</li>
</ul>""",
        "code_title": "PostgreSQL / Django: Composite & Partial Indexes + Diagnosis via EXPLAIN ANALYZE",
        "code": """# 1. Django Model Indexes (Composite + Partial for active orders)
class DeliveryOrder(models.Model):
    customer_id = models.BigIntegerField()
    status = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["customer_id", "-created_at"], name="idx_cust_recent"),
            models.Index(
                fields=["status", "created_at"],
                condition=models.Q(status__in=["PENDING", "ON_THE_WAY"]),
                name="idx_active_orders_partial",
            ),
        ]

# 2. Always verify slow queries in psql / Django:
# EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM delivery_order WHERE customer_id = 42 ORDER BY created_at DESC LIMIT 20;""",
        "sde2_answer_en": "When a Postgres/MySQL query slows down, I run <code>EXPLAIN (ANALYZE, BUFFERS)</code> first—never guess. I look for sequential scans or high buffer hits, design leftmost-prefix composite or partial indexes, prevent deadlocks via ordered row locking, and choose Postgres for ACID transactions vs MongoDB for variable-schema catalogs or scraping pipelines.",
        "sde2_answer_hi": "Jab koi SQL query slow hoti hai to main tukka nahi maarta, pehle <code>EXPLAIN (ANALYZE, BUFFERS)</code> chalata hoon. Fir leftmost-prefix rule follow karke composite ya partial B-Tree index banata hoon, transactions me consistent lock ordering se deadlocks rokta hoon, aur ACID ledgers ke liye Postgres vs dynamic catalog/JSON ke liye MongoDB choose karta hoon.",
        "qa": [
            {
                "q_en": "Can adding too many indexes hurt database performance?",
                "q_hi": "Kya database me bahut zyada indexes lagane se nuksan hota hai?",
                "a_en": "Yes! Every INSERT, UPDATE, or DELETE must also update every index on that table, slowing down write throughput and consuming extra RAM/disk. Only index columns used in high-frequency WHERE, JOIN, or ORDER BY clauses.",
                "a_hi": "Haan! Jitne zyada indexes honge, har INSERT/UPDATE/DELETE utna hi slow hoga aur disk/RAM badhegi. Sirf frequent WHERE, JOIN aur ORDER BY columns par hi index lagana chahiye."
            }
        ]
    },
    {
        "slug": "aws-docker-cicd",
        "order": 16,
        "track": "backend",
        "badge": "5 YOE · Cloud & DevOps",
        "title": "AWS Cloud (Lambda, S3, ECS/SQS), Docker & CI/CD",
        "subtitle": "AWS Lambda Cold Starts, S3 Pre-Signed URLs, Docker Multi-Stage, Git & CI/CD",
        "image": None,
        "mermaid": """flowchart LR
    DEV["Git Push (PR -> main)"] --> CI["CI Pipeline: Pytest + Lint + Docker Build"]
    CI --> ECR["Push Slim Image to AWS ECR"]
    ECR --> ECS["AWS ECS / Fargate Zero-Downtime Rolling Deploy"]
    U["User Upload"] -- "1. Get Pre-Signed URL" --> ECS
    U -- "2. Direct Upload" --> S3["AWS S3 Bucket"]
    S3 -- "3. Event Trigger" --> LAM["AWS Lambda (Resize / Ingest to RAG)"]""",
        "analogy_en": "Don't pass heavy 50MB files through your Django server—give the user an <strong>S3 Pre-Signed URL</strong> (a 5-minute VIP pass straight to the warehouse!). Use <strong>Docker Multi-Stage Builds</strong> to shrink images from 1GB to 150MB, and <strong>AWS Lambda</strong> for spiky event triggers like thumbnailing or document ingestion.",
        "analogy_hi": "50MB ki video/PDF ko apne Django server se mat gujaro — user ko <strong>S3 Pre-Signed URL</strong> de do taaki wo seedha S3 bucket me upload kare! <strong>Docker Multi-Stage</strong> se image 1GB se ghatkar 150MB ki ho jaati hai, aur S3 upload trigger par <strong>AWS Lambda</strong> automatically file process kar deta hai.",
        "core_en": """<ul>
<li><strong>AWS S3 Mastery:</strong> Always use <strong>Pre-Signed URLs</strong> for direct browser-to-S3 uploads/downloads (saves 100% Django bandwidth/worker time!), Multipart upload for huge files, and Lifecycle rules (move old logs to Glacier).</li>
<li><strong>AWS Lambda Best Practices:</strong> Event-driven serverless compute (S3 triggers, SQS consumers). Watch out for <strong>Cold Starts</strong> (keep dependencies slim, avoid heavy VPC overhead if unnecessary, use Provisioned Concurrency for latency-sensitive endpoints, and reuse DB connections outside the handler!).</li>
<li><strong>Docker Optimization:</strong> Use <code>python:3.11-slim</code>, multi-stage builds (compile wheels in builder stage, copy only wheels to final runtime), proper <code>.dockerignore</code>, and layer caching (<code>COPY requirements.txt</code> + <code>pip install</code> BEFORE <code>COPY . .</code>).</li>
<li><strong>Git &amp; CI/CD:</strong> Feature branch → PR → GitHub Actions runs <code>pytest</code> + flake8/ruff + backward-compatible DB migrations (expand-and-contract pattern!) → rolling/blue-green deploy with health checks.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>AWS S3 Pre-Signed URLs (Must-Know!):</strong> Heavy files Django se upload karwane par workers jam ho jaate hain. Django sirf 1ms me ek temporary <strong>S3 Pre-Signed URL</strong> deta hai aur browser seedha S3 par upload karta hai!</li>
<li><strong>AWS Lambda:</strong> S3 uploads ya SQS messages par automatic trigger hota hai. Cold Start kam karne ke liye package size chhota rakho, DB/boto3 client handler function ke bahar initialize karo taaki warm containers me reuse ho.</li>
<li><strong>Docker Multi-Stage &amp; Layer Caching:</strong> <code>requirements.txt</code> ko code se pehle copy karo taaki har code change par <code>pip install</code> dobara na chale; aur final stage me <code>-slim</code> base image use karo.</li>
<li><strong>Zero-Downtime Migrations (5-YOE Tip):</strong> Kabhi seedha running table ka column rename/drop mat karo — pehle naya column add karo (expand), code deploy karo, data backfill karo, fir purana drop karo!</li>
</ul>""",
        "code_title": "Python (boto3) S3 Pre-Signed Upload URL + Optimal Multi-Stage Dockerfile",
        "code": """import boto3

s3 = boto3.client("s3", region_name="ap-south-1")

def generate_upload_url(bucket: str, key: str, content_type: str):
    return s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": bucket, "Key": key, "ContentType": content_type},
        ExpiresIn=300,  # Valid for 5 minutes only
    )

# Dockerfile Layer Cache Pattern:
# FROM python:3.11-slim
# WORKDIR /app
# COPY requirements.txt .
# RUN pip install --no-cache-dir -r requirements.txt
# COPY . .
# CMD ["gunicorn", "lrv.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "4"]""",
        "sde2_answer_en": "On AWS, I offload static/media transfers via S3 pre-signed URLs, process spiky S3/SQS events using lightweight Lambda functions (initializing SDK/DB clients outside the handler to minimize cold-start penalties), containerize Django/FastAPI with cached multi-stage slim Docker builds, and run CI/CD with automated tests and backward-compatible DB migrations.",
        "sde2_answer_hi": "AWS par main files ke liye S3 pre-signed URLs use karta hoon taaki backend workers free rahein, spiky event jobs (S3/SQS) ke liye AWS Lambda (clients outside handler for warm reuse), slim multi-stage Docker images with layer caching, aur CI/CD me automated pytest + zero-downtime DB migrations chalata hoon.",
        "qa": [
            {
                "q_en": "How do you deploy a Django DB migration without causing downtime on a live production app?",
                "q_hi": "Live running production app me bina downtime ke Django migration kaise deploy karte hain?",
                "a_en": "Follow the Expand-and-Contract pattern: (1) Add new nullable column/table in Migration 1 while old app instances still run safely. (2) Deploy new code writing to both/reading new. (3) Backfill data asynchronously. (4) Drop old column only after all old containers are retired.",
                "a_hi": "Expand-and-Contract pattern follow karte hain: pehle naya nullable column add karke deploy karo (old code tootega nahi), fir naya code deploy + backfill karo, aur sabse end me jab purane servers band ho jayein tab purana column hatao."
            }
        ]
    },
]
