# Modules 17 & 18: 5 YOE System Design (HLD/LLD + Microservices Food Delivery) & DSA 15 Core Patterns

SDE2_DESIGN_DSA_TOPICS = [
    {
        "slug": "system-design-food-delivery-hld",
        "order": 17,
        "track": "design_dsa",
        "badge": "5 YOE · Flagship HLD",
        "title": "System Design (HLD): Microservices Food Delivery System & Core Blueprints",
        "subtitle": "Food Delivery Microservices, Kafka Outbox, Redis Geo, WebSockets, Rate Limiter, High Availability",
        "image": "interviews/images/food_delivery_hld.jpg",
        "mermaid": """flowchart TD
    APP["Customer / Rider App"] --> GW["API Gateway (JWT + Redis Rate Limiter)"]
    GW --> ORD["Order Service (Django/FastAPI + Postgres)"]
    GW --> LOC["Location Service (FastAPI + Redis GEOADD)"]
    ORD -- "Transactional Outbox" --> KAF["Kafka Event Bus"]
    KAF --> DISP["Rider Dispatch Service"]
    KAF --> NOTIF["Notification Service (WebSockets / FCM)"]
    KAF --> PAY["Payment Service (Idempotency Key)"]
    DISP --> LOC""",
        "analogy_en": "Think of a <strong>Food Delivery Microservices System</strong> like a modern airport: the <strong>API Gateway</strong> is security check (JWT + Rate Limit), the <strong>Order Service</strong> logs your ticket safely in Postgres, <strong>Kafka</strong> is the flight announcement speaker notifying Kitchen, Rider Dispatch, and Notifications simultaneously, and <strong>Redis GEO</strong> is the live radar tracking every delivery partner every 5 seconds!",
        "analogy_hi": "<strong>Food Delivery Microservices</strong> ek smart city traffic control jaisa hai: <strong>API Gateway</strong> par JWT + Rate Limit checking hoti hai, <strong>Order Service</strong> Postgres me pakka order likhta hai, <strong>Kafka</strong> announce karta hai taaki Kitchen, Rider Dispatch aur Notification services ek sath kaam shuru karein, aur <strong>Redis GEO</strong> radar ki tarah har 5 second me riders ki live GPS location track karta hai!",
        "core_en": """<ul>
<li><strong>How to Structure ANY 5-YOE HLD Interview (45-Min Framework):</strong>
  1. <em>Clarify Requirements (5m):</em> Functional + Non-functional (e.g., 50k active orders, &lt;200ms API latency, 99.99% availability, real-time rider tracking).<br>
  2. <em>Back-of-the-Envelope Math (3m):</em> DAU, QPS, peak QPS (3x average at 8 PM dinner rush), storage.<br>
  3. <em>Core APIs &amp; Data Model (7m):</em> SQL (Postgres) for orders/payments vs NoSQL (MongoDB) for dynamic menus vs Redis GEO for live coordinates.<br>
  4. <em>High-Level Architecture &amp; Deep-Dives (25m):</em> Kafka Outbox Pattern, Saga/Idempotency, Consistent Hashing, WebSockets/SSE, Circuit Breakers.</li>
<li><strong>Microservices Food Delivery Deep-Dives (Your Resume Superpower!):</strong>
  - <em>Live Rider GPS Tracking:</em> Riders ping coordinates every 5s → don't write 100k GPS writes/sec to Postgres! Write to <strong>Redis <code>GEOADD</code></strong> (in-memory) and batch-flush history to S3/Timescale asynchronously. Query nearby riders in &lt;2ms with <code>GEORADIUS / GEOSEARCH</code>.<br>
  - <em>Real-Time Order Updates:</em> Use <strong>WebSockets (FastAPI/Django Channels + Redis Pub/Sub)</strong> or SSE to push 'Order Accepted → Cooking → Picked Up' straight to the customer app.<br>
  - <em>Transactional Outbox Pattern:</em> How do you save an Order in Postgres AND publish to Kafka atomically without losing events if Kafka blinks? Save both <code>Order</code> and an <code>OutboxEvent</code> row inside the SAME Postgres ACID transaction, and a Debezium/relay worker publishes it reliably to Kafka!<br>
  - <em>High Availability &amp; Resilience:</em> Circuit Breakers (stop calling a dead restaurant/payment gateway), Multi-AZ Postgres Read Replicas, Graceful Degradation (if recommendations fail, still show restaurants!).</li>
<li><strong>Other Must-Know HLD Classics:</strong>
  - <em>Distributed Rate Limiter:</em> Redis Sliding Window Log / Token Bucket via atomic Lua script.<br>
  - <em>Notification System:</em> Priority Kafka topics (OTP = High, Promo = Low) → Celery/workers → FCM/SMS/Email with per-user deduplication.<br>
  - <em>URL Shortener:</em> Base62 encoding of distributed Snowflake/counter IDs + Redis Read-Through Cache.</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>5-YOE System Design Answer Template (45 Min Plan):</strong> Pehle Requirements &amp; Scale (QPS, dinner peak load) poochho → APIs &amp; DB Schema (Postgres vs Mongo vs Redis) → High-Level Diagram → Bottlenecks &amp; Trade-offs (Outbox, Circuit Breaker, Caching).</li>
<li><strong>Food Delivery System Deep-Dive (Aapke Resume Ka Sabse Strong Topic!):</strong>
  - <em>Live Rider Tracking (100k pings/sec):</em> Har 5 second me rider GPS Postgres me mat likho (DB crash ho jayega)! FastAPI se seedha <strong>Redis <code>GEOADD</code></strong> me update karo aur <code>GEOSEARCH</code> se &lt;2ms me 3km ke andar free riders dhoondho.<br>
  - <em>Transactional Outbox Pattern (90% SDE-2 Question!):</em> Order Postgres me save hua par Kafka crash ho gaya to event miss ho jayega! Fix: Order aur Outbox row ek hi Postgres transaction me save karo, fir relay worker use Kafka me bhejega (Guaranteed delivery!).<br>
  - <em>Real-Time Updates:</em> WebSockets (Django Channels / FastAPI + Redis Pub/Sub) ya SSE se customer screen par live status update bhejo.<br>
  - <em>High Availability:</em> Payment par Idempotency Key, dead downstream APIs par Circuit Breaker, aur Multi-AZ DB Replicas.</li>
<li><strong>Doosre Must-Know HLD Designs:</strong> Distributed Rate Limiter (Redis Lua Token Bucket), Notification System (Priority Kafka queues), URL Shortener (Base62 + Redis Cache).</li>
</ul>""",
        "code_title": "Redis GEO Rider Search + Transactional Outbox Pattern (Python/Django)",
        "code": """# 1. Redis GEO: Track rider & find nearest 5 riders within 3 km in < 2ms
redis_client.geoadd("riders:active:blr", (lon, lat, f"rider:{rider_id}"))
nearby = redis_client.geosearch(
    "riders:active:blr", longitude=rest_lon, latitude=rest_lat,
    radius=3, unit="km", sort="ASC", count=5, withdist=True
)

# 2. Transactional Outbox: Atomic DB Commit + Guaranteed Kafka Event
with transaction.atomic():
    order = Order.objects.create(user=user, total=amount, status="PLACED")
    OutboxEvent.objects.create(
        topic="order-events",
        aggregate_id=str(order.id),
        payload={"event": "ORDER_PLACED", "order_id": order.id, "total": float(amount)},
    )""",
        "sde2_answer_en": "In our microservices Food Delivery system, the biggest scalability pitfalls are high-frequency GPS writes, dual-write failures between DB and Kafka, and cascading payment timeouts. We solve GPS writes using Redis GEO (<code>GEOADD/GEOSEARCH</code>), eliminate dual-write inconsistency with the Transactional Outbox pattern into Kafka partitioned by <code>order_id</code>, push real-time status over WebSockets backed by Redis Pub/Sub, and protect availability with idempotency keys and circuit breakers.",
        "sde2_answer_hi": "Food Delivery microservices me 3 sabse badi challenges hoti hain: high-frequency GPS writes, DB+Kafka dual-write failure, aur payment timeouts. Hum GPS tracking Redis GEO (`GEOADD/GEOSEARCH`) se karte hain, dual-write bugs ko Transactional Outbox pattern se khatam karte hain, real-time updates WebSockets + Redis Pub/Sub se bhejte hain, aur availability ke liye idempotency + circuit breakers lagate hain.",
        "qa": [
            {
                "q_en": "What is the Dual-Write Problem between PostgreSQL and Kafka, and how do you solve it?",
                "q_hi": "PostgreSQL aur Kafka ke beech Dual-Write Problem kya hoti hai aur ise kaise solve karte hain?",
                "a_en": "If Order Service commits to Postgres and then crashes before calling kafka.produce(), downstream Dispatch/Notification services never learn about the order. Solution: Transactional Outbox Pattern—write the Order and an Outbox row in the same Postgres ACID transaction, then let Debezium CDC or a polling relay publish Outbox rows to Kafka with at-least-once delivery.",
                "a_hi": "Agar Order DB me save ho gaya par Kafka ko message bhejne se pehle server crash ho gaya to order atak jaayega. Solution: Transactional Outbox — Order aur Outbox event ek hi DB transaction me likho, fir background relay worker ya Debezium CDC use Kafka me bhejega."
            },
            {
                "q_en": "How do you design a Distributed Rate Limiter in Redis without race conditions?",
                "q_hi": "Bina race condition ke Redis me Distributed Rate Limiter kaise design karoge?",
                "a_en": "Use a Token Bucket or Sliding Window Counter implemented inside an atomic Redis Lua script (so check-and-decrement execute as one atomic command on the Redis server without needing client-side locks).",
                "a_hi": "Token Bucket ya Sliding Window algorithm ko Redis ke atomic Lua script ke andar chalate hain taaki check aur increment ek sath bina kisi race condition ke execute ho."
            }
        ]
    },
    {
        "slug": "lld-and-dsa-patterns",
        "order": 18,
        "track": "design_dsa",
        "badge": "5 YOE · LLD + DSA 15 Patterns",
        "title": "LLD Design Patterns, Machine Coding & Top 15 DSA Patterns (Python)",
        "subtitle": "SOLID, Strategy/Factory/Observer, LRU Cache, Order State Machine, Top 15 DSA Patterns",
        "image": None,
        "mermaid": """flowchart LR
    DSA["DSA Problem Seen"] --> Q1{"Sorted / Monotonic?"}
    Q1 -- Yes --> BS["Binary Search on Answer / Two Pointers"]
    Q1 -- No --> Q2{"Subarray / Window?"}
    Q2 -- Yes --> SW["Sliding Window + HashMap"]
    Q2 -- No --> Q3{"Top-K / Scheduling?"}
    Q3 -- Yes --> HP["Heap (heapq) / Intervals"]
    Q3 -- No --> Q4{"Choices / Dependencies?"}
    Q4 -- "Dependencies" --> GR["Graph BFS / TopoSort / Dijkstra"]
    Q4 -- "Optimal Substructure" --> DP["DP (Memo / Tabulation)"]""",
        "analogy_en": "Don't memorize 500 LeetCode problems! Almost 90% of SDE-2 coding interviews come from <strong>15 reusable patterns</strong> (like keys that unlock 50 doors each), and LLD interviews test whether your classes follow <strong>SOLID + clean Design Patterns</strong> (like Strategy for payment methods &amp; State pattern for Order lifecycle).",
        "analogy_hi": "500 LeetCode sawal ratne ki zaroorat nahi hai! SDE-2 ke ~90% coding questions sirf <strong>15 core patterns</strong> par aate hain (ek pattern = 30 sawalon ki chaabi). Aur LLD round me bas ye dekha jaata hai ki kya aap clean <strong>SOLID + Strategy / State / Factory</strong> code likh sakte hain (jaise Payment Gateway ya Order Lifecycle).",
        "core_en": """<ul>
<li><strong>Top 5 Must-Know Design Patterns (Pythonic):</strong>
  1. <em>Strategy:</em> Swap Pricing / Surge / Payment providers (UPI, Card, Wallet) cleanly without giant <code>if/elif</code> chains.<br>
  2. <em>Factory:</em> Instantiate PrestaShop vs Odoo vs Shopify connector dynamically by config.<br>
  3. <em>Observer:</em> Trigger Email, SMS, Analytics when an Order state changes.<br>
  4. <em>Decorator:</em> Retry, auth, rate-limit, timing wrappers.<br>
  5. <em>State Machine (Food Delivery Order):</em> Strict transitions (<code>PLACED → ACCEPTED → PREPARING → PICKED_UP → DELIVERED</code>, blocking illegal transitions like <code>DELIVERED → CANCELLED</code>).</li>
<li><strong>Classic Machine Coding Checklist:</strong> <strong>LRU Cache</strong> (<code>OrderedDict</code> or HashMap + Doubly Linked List in O(1)), <strong>Parking Lot</strong>, <strong>Splitwise</strong>, <strong>BookMyShow</strong> (row lock concurrency!).</li>
<li><strong>15 Core DSA Patterns (90% SDE-2 Coding Coverage):</strong>
  1. Two Pointers &amp; Fast/Slow (Cycle, 3Sum) &nbsp;|&nbsp; 2. Sliding Window (Longest Substring Without Repeating, Min Window)<br>
  3. Binary Search on Answer (Koko Eating Bananas, Allocate Books) &nbsp;|&nbsp; 4. Prefix Sum + HashMap (Subarray Sum = K)<br>
  5. Monotonic Stack (Next Greater Element, Daily Temperatures) &nbsp;|&nbsp; 6. Intervals Merge (Merge Intervals, Meeting Rooms II)<br>
  7. Top-K / Two Heaps (<code>heapq</code>: Top K Frequent, Median Stream) &nbsp;|&nbsp; 8. Linked List Reverse In-Place<br>
  9. Tree BFS / Level Order &amp; DFS (LCA, Diameter, Validate BST) &nbsp;|&nbsp; 10. Graph BFS/DFS (Number of Islands, Clone Graph)<br>
  11. Topological Sort (Course Schedule) &nbsp;|&nbsp; 12. Shortest Path Dijkstra (<code>heapq</code>, Network Delay)<br>
  13. Backtracking (Subsets, Permutations, Word Search) &nbsp;|&nbsp; 14. 1D/2D DP (House Robber, Coin Change, LCS, Knapsack)<br>
  15. Trie &amp; Union-Find (Autocomplete, Connected Components).</li>
</ul>""",
        "core_hi": """<ul>
<li><strong>LLD Aur Top 5 Design Patterns (Python):</strong>
  - <em>Strategy Pattern:</em> UPI / Card / COD payment logic ya delivery surge pricing ko alag classes me clean rakhna (bina bade <code>if/elif</code> ke).<br>
  - <em>Factory Pattern:</em> Connector type ke hisab se PrestaShop / Odoo / WooCommerce client banana.<br>
  - <em>Order State Machine:</em> Valid state transitions enforce karna (<code>PLACED → ACCEPTED → DELIVERED</code>) taaki delivered order cancel na ho sake.<br>
  - <em>Classic Machine Coding:</em> <strong>LRU Cache (O(1))</strong>, Parking Lot, BookMyShow (seat concurrency lock), Splitwise.</li>
<li><strong>Top 15 DSA Patterns (SDE-2 Coding Ka 90% Syllabus):</strong>
  - <em>Arrays/Strings:</em> Sliding Window, Two Pointers, Prefix Sum + Dict, Binary Search on Answer.<br>
  - <em>Stacks/Intervals/Heaps:</em> Monotonic Stack (Daily Temps), Merge Intervals, Top-K / Two Heaps (<code>heapq</code>).<br>
  - <em>Trees/Graphs:</em> Tree BFS/DFS (LCA, Diameter), Number of Islands, Topological Sort (Course Schedule), Dijkstra.<br>
  - <em>Recursion/DP/Advanced:</em> Backtracking (Subsets), 1D/2D DP (Coin Change, House Robber, LCS), Trie, Union-Find.</li>
</ul>""",
        "code_title": "Python Classics: O(1) Thread-Safe LRU Cache (LLD) + Binary Search on Answer (DSA)",
        "code": """from collections import OrderedDict
import threading

# 1. LLD Classic: O(1) Thread-Safe LRU Cache
class LRUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.cache = OrderedDict()
        self.lock = threading.Lock()

    def get(self, key: int) -> int:
        with self.lock:
            if key not in self.cache:
                return -1
            self.cache.move_to_end(key)
            return self.cache[key]

    def put(self, key: int, value: int) -> None:
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
            self.cache[key] = value
            if len(self.cache) > self.cap:
                self.cache.popitem(last=False)

# 2. DSA Pattern Template: Binary Search on Answer (O(N log M))
def min_delivery_speed(orders_dist, max_hours):
    lo, hi = 1, max(orders_dist)
    while lo < hi:
        mid = (lo + hi) // 2
        hours = sum((d + mid - 1) // mid for d in orders_dist)
        if hours <= max_hours:
            hi = mid
        else:
            lo = mid + 1
    return lo""",
        "sde2_answer_en": "For LLD at 5 YOE, I clarify core entities, enforce invariants via State Machines and Strategy/Factory patterns, and keep concurrency/thread-safety (locks, idempotency) front and center—like thread-safe <code>OrderedDict</code> or Doubly-Linked-List + HashMap for O(1) LRU Cache. For DSA, recognizing which of the 15 patterns fits the constraint lets me hit optimal O(N) or O(N log N) reliably.",
        "sde2_answer_hi": "5 YOE LLD interviews me main pehle core entities aur state transitions define karta hoon, Strategy/Factory patterns se code extensible banata hoon, aur thread-safety/concurrency (locks, atomic transitions) dikhata hoon. DSA me 15 patterns identify karke seedha optimal O(N) ya O(N log N) solution code karta hoon.",
        "qa": [
            {
                "q_en": "Explain SOLID principles in one crisp sentence each with a Python backend example.",
                "q_hi": "SOLID principles ko 1-1 line me Python backend example ke sath samjhao.",
                "a_en": "S (Single Responsibility): OrderService shouldn't render PDF invoices. O (Open/Closed): Add a new Wallet payment via Strategy class without editing existing payment processor. L (Liskov Substitution): Any BaseConnector subclass works seamlessly in sync loop. I (Interface Segregation): Split ReadOnlyRepo and WriteRepo protocols. D (Dependency Inversion): Service accepts abstract Storage/Notifier interface, not hardcoded S3/SMTP.",
                "a_hi": "S: Ek class ka ek hi kaam (OrderService sirf order handle kare, PDF nahi). O: Naya payment method (Wallet) add karne par purana code edit na karna pade (Strategy). L: Har subclass parent ki jagah bina crash hue chal sake. I: Bade interface ko chhote focused interfaces me todna. D: Hardcoded S3/SMTP ke bajaye abstract interface inject karna."
            },
            {
                "q_en": "How do you decide in 30 seconds if a DSA problem needs Sliding Window vs DP?",
                "q_hi": "30 second me kaise pehchanein ki sawal Sliding Window ka hai ya DP ka?",
                "a_en": "If the problem asks for longest/shortest contiguous subarray/substring with a monotonic condition (like positive numbers or at-most-K distinct chars) -> Sliding Window O(N). If choices overlap and shrinking the left pointer doesn't fix validity (negative numbers, subsets, min coins, step choices) -> Dynamic Programming.",
                "a_hi": "Agar lagataar (contiguous) subarray/substring me positive numbers ya fixed condition ho jahan window aage-peeche karne se result adjust hota hai -> Sliding Window O(N). Agar negative numbers hon ya har element par Pick/Skip choices le kar best subset banana ho -> DP."
            }
        ]
    },
]
