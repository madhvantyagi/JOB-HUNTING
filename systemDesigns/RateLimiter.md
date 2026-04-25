# Rate Limiter — Deep Dive Interview Guide

> **Goal of this file:** Understand rate limiters deeply enough to design one in a system design interview, explain every algorithm trade-off, and connect theory to real production scenarios.

---

## Table of Contents

1. [What Is a Rate Limiter?](#1-what-is-a-rate-limiter)
2. [Real Scenarios vs Theory](#2-real-scenarios-vs-theory)
3. [Where Does It Live in the System?](#3-where-does-it-live-in-the-system)
4. [The 4 Core Algorithms](#4-the-4-core-algorithms)
5. [Algorithm Comparison](#5-algorithm-comparison)
6. [Best Algorithm Per Scenario](#6-best-algorithm-per-scenario)
7. [How It's Actually Implemented](#7-how-its-actually-implemented)
8. [Technologies That Power It](#8-technologies-that-power-it)
9. [Scaling to Millions of Requests](#9-scaling-to-millions-of-requests)
10. [Failure Modes — Fail Open vs Fail Closed](#10-failure-modes)
11. [Dynamic Rule Configuration](#11-dynamic-rule-configuration)
12. [Interview Cheat Sheet](#12-interview-cheat-sheet)

---

## 1. What Is a Rate Limiter?

A rate limiter is a **traffic controller**. It sits in your system and says:

> "This client has already made 100 requests this minute. The 101st gets rejected."

It returns **HTTP 429 Too Many Requests** when a client crosses the threshold.

```
Client                    Rate Limiter              Your Server
  |                           |                         |
  |----  POST /tweet  ------> |                         |
  |                           |-- check: 45/100 used    |
  |                           |-- allow ✓               |
  |                           |----------forward-------> |
  |                           |                         |
  |----  POST /tweet  ------> |                         |
  |                           |-- check: 100/100 used   |
  |                           |-- BLOCK ✗               |
  | <-- 429 Too Many Requests |                         |
```

**Three things it protects against:**
- **Abuse** — someone hammering your API maliciously
- **Overload** — one misbehaving client taking down your servers
- **Unfairness** — one user consuming all capacity, starving others

---

## 2. Real Scenarios vs Theory

| Scenario | Theoretical Expectation | What Actually Happens |
|----------|------------------------|----------------------|
| Twitter limits: 300 tweets/3 hours | User spreads tweets evenly | Users write a bot that fires 300 in the first minute |
| Stripe API: 100 req/sec | Traffic is smooth | Mobile apps retry on failure, tripling real traffic |
| Google Maps: 1000 req/day free tier | Developer tests moderately | A misconfigured cron job loops and hits 1000 in 5 minutes |
| GitHub API: 5000 req/hour | Requests spread across hour | CI/CD pipelines fire simultaneously on every merge |
| Login endpoint: 10 attempts/minute | Humans type slowly | Credential stuffing attack: 10,000 passwords/second |

**The pattern:** Real traffic is bursty, automated, and adversarial. Algorithms that assume smooth traffic fail in practice.

---

## 3. Where Does It Live in the System?

You have three choices. Each has a completely different trade-off.

---

### Option A — In-Process (Inside Each Server)

```
                   Load Balancer
                        |
          +-------------+-------------+
          |             |             |
    [Server A]     [Server B]     [Server C]
    Rate Limiter   Rate Limiter   Rate Limiter
    (local mem)    (local mem)    (local mem)
```

**How it works:** Each server keeps its own counters in memory. No network calls needed.

**The problem:**

```
User Alice sends 100 requests, spread evenly across 3 servers:
  Server A sees: 34 requests  → "Under limit, OK"
  Server B sees: 33 requests  → "Under limit, OK"
  Server C sees: 33 requests  → "Under limit, OK"

  Reality: Alice made 100 requests. All got through.
  Your limit: 50 requests.
  Result: Limit is completely broken.
```

**Use only when:** You have a single server, or limits can be approximate (e.g., internal caching).

---

### Option B — Dedicated Microservice

```
         Client
           |
    [Load Balancer]
           |
    +------+------+
    |             |
  [App A]       [App B]
    |             |
    +------+------+
           |
    [Rate Limit Service]  ← centralized
           |
         Redis
```

**How it works:** Every app server calls the rate limit service before processing. Centralized state means global accuracy.

**The problem:** Every single request now has an extra network hop. At 1M req/sec, even 5ms extra = your latency budget is gone.

**Use when:** You need business logic in rate limiting (e.g., "premium users get 10x limits") that requires application context.

---

### Option C — API Gateway ✓ (Best for most systems)

```
         Client
           |
    [API Gateway]  ← rate limiter lives HERE
    checks Redis
    blocks 429s
           |
    [Load Balancer]
           |
    +------+------+
    |             |
  [App A]       [App B]
```

**How it works:** The gateway is already the first thing traffic hits. Rate limiting happens there, before any app server is touched. Rejected requests never reach your backend.

**The problem:** The gateway only sees HTTP headers. It can't check "is this user a premium subscriber?" without an extra DB call.

**Use when:** You need centralized protection at scale. This is the standard production approach (used by AWS API Gateway, Kong, Nginx, Cloudflare).

---

## 4. The 4 Core Algorithms

---

### Algorithm 1 — Fixed Window Counter

**The idea:** Divide time into fixed buckets. Count requests per bucket. Reset when the bucket expires.

```
Time:    |--- 12:00 ---|--- 12:01 ---|--- 12:02 ---|
Limit:        100           100           100

Alice:        97            3             0
              ↑ allowed     ↑ allowed     ↑ allowed
```

**Data stored per user:**
```
{
  "alice:12:00": 97,
  "alice:12:01": 3,
}
```

**The boundary attack:**

```
Time:    11:59:59    12:00:00    12:00:01
             ↓           ↓
Alice sends 100     Alice sends 100
(end of window)   (start of new window)

Both allowed. Alice sent 200 requests in 2 seconds.
```

```
Window 1  [=========100=========]
Window 2                         [=========100=========]
                                  ^
                              Alice fires 100 here too.
                              200 total in ~2 seconds.
```

**Verdict:**
- Simplest to implement
- Cheapest memory (one integer per user)
- Vulnerable to boundary bursts
- Good enough for non-critical limits where exact enforcement doesn't matter

---

### Algorithm 2 — Sliding Window Log

**The idea:** Don't use buckets at all. Store the exact timestamp of every request. When a new request arrives, throw away timestamps older than the window, then count what's left.

```
Window: last 60 seconds
Limit:  5 requests

Alice's log at 12:01:45:
  [12:00:50, 12:01:10, 12:01:20, 12:01:30, 12:01:40]
                                                    ↑
                               New request at 12:01:45

Step 1: Remove timestamps older than 12:00:45
  → 12:00:50 is within 60s, keep it
  Log: [12:00:50, 12:01:10, 12:01:20, 12:01:30, 12:01:40]

Step 2: Count = 5. Limit = 5. REJECT.
```

**Data stored:**
```
alice_log: [ts1, ts2, ts3, ts4, ts5, ...]
```

**The problem at scale:**
```
User hits limit of 1000 req/min:
  Storing 1000 timestamps × 8 bytes each = 8KB per user
  10 million users × 8KB = 80GB of memory

  That's just for ONE endpoint.
```

**Verdict:**
- Perfectly accurate, zero boundary issues
- Memory-expensive at scale
- Good for low-traffic APIs where accuracy matters more than cost

---

### Algorithm 3 — Sliding Window Counter

**The idea:** A clever approximation. Use two fixed windows (current + previous), then estimate what a sliding window would have counted using weighted math.

```
Window: 1 minute. Current time: 12:01:45 (75% into the 12:01 window)

Previous window (12:00): 80 requests
Current window  (12:01): 30 requests

Estimate = (previous × weight of previous) + current
         = (80 × 0.25) + 30         ← 25% of prev window is in our 60s
         = 20 + 30
         = 50 requests estimated
```

**Visual:**

```
|---- 12:00 (80 req) ----|---- 12:01 (30 req) ----|
                    ↑ we're here (12:01:45, 75% in)
                    
Sliding window (last 60s):
  Takes 25% of 12:00 window + 100% of 12:01 window
  = 20 + 30 = 50
```

**Data stored:** Just 2 counters per user. Tiny.

**The trade-off:** Assumes traffic is evenly distributed within each window. If all 80 requests from the previous window came in the last second, the estimate is wrong. In practice, this error is small and acceptable.

**Verdict:**
- Near-accurate with fixed-window memory footprint
- Best balance of accuracy vs cost for most production systems
- Slightly harder to implement correctly

---

### Algorithm 4 — Token Bucket ✓ (Most Common in Production)

**The idea:** Each user has a "bucket" that fills with tokens at a steady rate. Each request costs 1 token. No tokens = rejected.

```
Bucket capacity: 10 tokens (max burst)
Refill rate:     2 tokens/second

State at 12:00:00:  [●●●●●●●●●●]  10 tokens full

User sends 7 requests fast:
State at 12:00:01:  [●●●  ]       3 tokens left

Waits 3 seconds (refills 6 tokens, capped at 10):
State at 12:00:04:  [●●●●●●●●●]  9 tokens

Sends 9 requests:
State at 12:00:05:  [ ]            0 tokens — next request REJECTED
```

**Data stored per user:**
```
{
  "alice:bucket": {
    "tokens": 3,
    "last_refill": 1640995200
  }
}
```

**Key insight — bursts are allowed:**

```
Fixed Window:   |====100====|====100====|  (cliff at window boundary)
Token Bucket:    ~~~~~~~~~~~~~~~~~~~~~~~~~~~  (smooth, allows burst up to capacity)
```

Token bucket says: "You can send 100 requests all at once IF you have 100 tokens saved up. But then you have to wait while tokens refill." This matches how real users behave — they open an app, make a burst of requests, then go quiet.

**Verdict:**
- Handles real-world bursty traffic naturally
- Simple state: just 2 numbers per user
- Used by Stripe, GitHub, AWS
- The go-to answer in system design interviews

---

### Bonus — Leaky Bucket

**The idea:** The opposite of Token Bucket. Requests go into a queue. The queue drains at a fixed rate. Queue full = reject.

```
         Requests in
              ↓↓↓↓
         [  queue  ]  ← max size = burst capacity
              |
              | drains at fixed rate (e.g., 10 req/sec)
              ↓
         Processed requests
```

**Difference from Token Bucket:** Token bucket allows bursts to be processed immediately. Leaky bucket smooths output to a constant rate regardless of input burst.

**Use when:** Downstream systems can only handle a steady rate. Example: a payment processor that crashes if you send 1000 transactions at once.

---

## 5. Algorithm Comparison

| Algorithm | Memory | Accuracy | Handles Bursts | Complexity | Best For |
|-----------|--------|----------|----------------|------------|----------|
| Fixed Window | ⭐⭐⭐⭐⭐ lowest | ⭐⭐ boundary bug | ✗ no | ⭐⭐⭐⭐⭐ trivial | Simple internal limits |
| Sliding Window Log | ⭐ expensive | ⭐⭐⭐⭐⭐ perfect | ✗ no | ⭐⭐⭐ moderate | Low-traffic, must-be-exact |
| Sliding Window Counter | ⭐⭐⭐⭐ good | ⭐⭐⭐⭐ ~1% error | ✗ no | ⭐⭐⭐ moderate | High-scale, good accuracy |
| Token Bucket | ⭐⭐⭐⭐ good | ⭐⭐⭐⭐ good | ✓ yes | ⭐⭐⭐⭐ easy | Most APIs, real traffic |
| Leaky Bucket | ⭐⭐⭐⭐ good | ⭐⭐⭐⭐ good | ✗ smooths | ⭐⭐⭐ moderate | Protecting slow downstreams |

---

## 6. Best Algorithm Per Scenario

| Scenario | Best Algorithm | Why |
|----------|---------------|-----|
| Public REST API (Stripe, GitHub) | **Token Bucket** | Real users burst then go idle. Token bucket handles this naturally. |
| Login endpoint (security) | **Fixed Window** | You just need a hard stop. Simple is fine here. |
| Social media feed (Twitter) | **Token Bucket** | Same as public API — users open app, burst, close. |
| Financial transaction processing | **Leaky Bucket** | Downstream payment processor needs steady rate, not bursts. |
| Search API with quota | **Sliding Window Counter** | Accurate quota tracking without storing every timestamp. |
| Internal microservice | **Fixed Window or Token Bucket** | Approximate is fine. Either works. |
| Free tier with daily quota | **Sliding Window Counter** | Need precise daily counts without storing 86,400 timestamps. |
| DDoS mitigation | **Fixed Window + blocklist** | Simple and fast. Block the IP after N violations. |

---

## 7. How It's Actually Implemented

### The Full Redis Flow (Token Bucket)

When a request arrives at the gateway:

```
Step 1: Extract identity
  → Parse JWT → get user ID "alice"
  → Key becomes: "alice:bucket"

Step 2: Fetch bucket state from Redis
  HMGET alice:bucket tokens last_refill
  → returns: [42, 1640995140]

Step 3: Calculate refill
  elapsed = now - last_refill = 1640995200 - 1640995140 = 60 seconds
  refill_amount = 60 × 1 token/sec = 60 tokens
  new_tokens = min(42 + 60, 100) = 100  (capped at bucket max)

Step 4: Check if request can proceed
  if new_tokens >= 1:
    allow = true
    new_tokens = new_tokens - 1  → 99
  else:
    allow = false

Step 5: Write back atomically
  HSET alice:bucket tokens 99
  HSET alice:bucket last_refill 1640995200
  EXPIRE alice:bucket 3600

Step 6: Return decision
  allow=true → forward to backend
  allow=false → return 429
```

### The Race Condition Problem

```
Gateway A reads alice's bucket: 1 token left
Gateway B reads alice's bucket: 1 token left (same read!)

Gateway A: "1 token, allow. Subtract 1 → 0 tokens."
Gateway B: "1 token, allow. Subtract 1 → 0 tokens."

Both allowed. But only 1 token existed.
Alice sent 2 requests when she should have sent 1.
```

### The Fix — Lua Script (Atomic Read-Modify-Write)

```lua
-- This entire script runs as ONE atomic operation in Redis
local key = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])
local now = tonumber(ARGV[3])

local bucket = redis.call("HMGET", key, "tokens", "last_refill")
local tokens = tonumber(bucket[1]) or capacity
local last_refill = tonumber(bucket[2]) or now

-- Calculate refill
local elapsed = now - last_refill
local new_tokens = math.min(capacity, tokens + elapsed * refill_rate)

-- Check and consume
if new_tokens >= 1 then
  new_tokens = new_tokens - 1
  redis.call("HMSET", key, "tokens", new_tokens, "last_refill", now)
  redis.call("EXPIRE", key, 3600)
  return 1  -- allowed
else
  return 0  -- rejected
end
```

Because Lua scripts in Redis are atomic, no two gateways can interleave their reads and writes. The race condition is gone.

### What a 429 Response Looks Like

```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1640995260
Retry-After: 60
Content-Type: application/json

{
  "error": "rate_limit_exceeded",
  "message": "100 requests per minute allowed. Retry in 60 seconds.",
  "retry_after": 60
}
```

| Header | Meaning |
|--------|---------|
| `X-RateLimit-Limit` | Max requests allowed in window |
| `X-RateLimit-Remaining` | How many requests left right now |
| `X-RateLimit-Reset` | Unix timestamp when limit resets |
| `Retry-After` | Seconds to wait before retrying |

Well-behaved clients (like Stripe's SDK) read these headers and back off automatically instead of hammering your server with more failing requests.

---

## 8. Technologies That Power It

### Redis

The core storage layer for almost every production rate limiter.

**Why Redis specifically:**
- Sub-millisecond reads and writes (stores everything in memory)
- Native support for atomic operations via `MULTI/EXEC` and Lua
- `EXPIRE` command auto-deletes idle user buckets (no manual cleanup needed)
- Can handle 100,000–200,000 operations/second per instance
- Can be replicated and clustered for high availability

**Key Redis commands used:**

```bash
# Store bucket state
HMSET alice:bucket tokens 99 last_refill 1640995200

# Read bucket state
HMGET alice:bucket tokens last_refill

# Auto-expire after 1 hour of inactivity
EXPIRE alice:bucket 3600

# Atomic multi-step transaction
MULTI
  HSET alice:bucket tokens 98
  HSET alice:bucket last_refill 1640995260
EXEC
```

---

### API Gateway

The layer where rate limiting actually runs in production. Popular options:

| Gateway | Used By | Rate Limiting Built In |
|---------|---------|----------------------|
| **Kong** | Many enterprises | Yes, plugin-based |
| **AWS API Gateway** | AWS users | Yes, per-stage/route |
| **Nginx** | High-traffic sites | Yes, `limit_req` module |
| **Cloudflare** | CDN-level protection | Yes, edge-level |
| **Envoy** | Service mesh (Istio) | Yes, with Ratelimit service |

The gateway intercepts every request, checks Redis, and either forwards or rejects. Your app servers never see rejected requests.

---

### ZooKeeper (for dynamic config)

ZooKeeper is a distributed coordination service. In rate limiting, it's used for **pushing config changes to all gateways instantly**.

```
Operator changes rule:
  "alice → 200 requests/min" (was 100)
        ↓
  Updates ZooKeeper config node
        ↓
  ZooKeeper pushes notification to all gateways simultaneously
        ↓
  All gateways update their rules within seconds
```

Without ZooKeeper (poll-based), you'd wait up to 30 seconds for the change to propagate. ZooKeeper makes it near-instant. Used when you need emergency rule changes (security incidents, traffic spikes).

---

### Redis Cluster (for sharding)

When one Redis instance isn't enough (at ~1M req/sec you need more), Redis Cluster splits keys across multiple nodes automatically.

```
Single Redis:
  All requests → one Redis → bottleneck at ~100k ops/sec

Redis Cluster (10 nodes):
  alice:bucket  → hashes to node 3
  bob:bucket    → hashes to node 7
  charlie:bucket → hashes to node 1
  ...
  Each node handles ~100k ops/sec → cluster handles ~1M ops/sec
```

The cluster uses consistent hashing internally. Your gateway just talks to the cluster as if it's one Redis — the routing is automatic.

---

## 9. Scaling to Millions of Requests

### The Sharding Problem

At 1M req/sec with one Redis instance:
```
Redis capacity:        ~100,000 ops/sec
Rate limit check cost: 2 ops (read + write)
Effective capacity:    ~50,000 checks/sec

Target:                1,000,000 checks/sec

Gap: 20× short. Need at least 20 Redis shards.
```

### How Sharding Works

```
Request arrives for user alice
  → Hash("alice") % 10 = shard 3
  → Gateway talks to Redis shard 3 only

Request arrives for user bob
  → Hash("bob") % 10 = shard 7
  → Gateway talks to Redis shard 7 only
```

All of alice's requests always land on shard 3. All of bob's always land on shard 7. State stays consistent per user, load distributes across shards.

### Geographic Distribution

```
User in Tokyo ────────────────────────────── Virginia Redis: 150ms latency
User in Tokyo ──── Tokyo Redis: 2ms latency ──────────────────────────────

Deploy rate limit Redis close to your gateway edge nodes.
Accept that Tokyo and Virginia Redis may be slightly out of sync (eventual consistency).
That's fine — a few extra requests getting through during sync is acceptable.
```

---

## 10. Failure Modes

When Redis goes down, you face a decision. There's no perfect answer — it depends on what your system is protecting.

### Fail Open

```
Redis down →  skip rate limit check →  allow all requests through
```

**Pro:** API stays up. Legitimate users unaffected.

**Con:** A Redis failure often happens during a traffic spike. Failing open floods your backend exactly when it's already stressed. This can turn a rate limiter outage into a full system outage.

**Use when:** Availability is more important than protection. Public-facing read APIs where a few extra requests won't cause real damage.

### Fail Closed

```
Redis down →  reject all requests → return 503 or 429
```

**Pro:** Backend is completely protected. No risk of cascade failure.

**Con:** Your API goes offline even though backend servers are healthy.

**Use when:** Protection is more important than availability. Payment processing, auth endpoints, anything where uncontrolled traffic is dangerous.

### The Real Answer (Replica Replication)

Rather than choosing a bad failure mode, prevent the failure:

```
Redis Primary ──── writes ──── read/write
     |
     └── Replica A (auto-promoted if primary fails)
     └── Replica B (backup)
```

Redis Cluster handles this automatically. If a primary shard fails, a replica is promoted within seconds. Most clients don't even notice.

---

## 11. Dynamic Rule Configuration

Your rate limit rules will change in production. You need a way to update them without redeploying code.

### Poll-Based (Simpler)

```
[Config Database]
       ↑
  Gateways poll every 30 seconds
  "Any new rules?"
  Update local cache if yes
```

**Delay:** Up to 30 seconds for a rule change to take effect.
**Good enough for:** Normal operations, planned launches, tier upgrades.

### Push-Based with ZooKeeper (Faster)

```
Operator → [ZooKeeper] → instantly notifies all Gateways
                              → Gateways update rules in <1 second
```

**Delay:** Near-instant.
**Use for:** Security incidents, DDoS response, emergency throttling.

---

## 12. Interview Cheat Sheet

### If asked "Design a Rate Limiter" — say this in order:

1. **Clarify scope:** "Are we limiting per user, per IP, per API key? What's the scale — requests per second, daily active users?"

2. **Pick placement:** "I'd put the rate limiter at the API Gateway layer. It's centralized, catches requests before they hit backend, and is the standard production approach."

3. **Pick algorithm:** "I'd use Token Bucket. It handles real-world bursty traffic, only stores 2 numbers per user, and is what Stripe and GitHub use in production."

4. **Pick storage:** "I'd store token bucket state in Redis. Sub-millisecond reads, atomic Lua scripts to avoid race conditions, EXPIRE for automatic cleanup."

5. **Identify the race condition:** "The challenge is that a read-then-write on two values isn't atomic. I'd solve this with a Lua script that runs the entire read-calculate-write as a single atomic Redis operation."

6. **Scale it:** "At 1M req/sec, a single Redis instance is the bottleneck. I'd shard with Redis Cluster — hash the user ID to a specific shard, so each user's state is always on one node."

7. **Handle failure:** "If Redis goes down, I'd fail closed for this system to prevent cascade failures. I'd also run Redis with master-replica replication to minimize downtime."

8. **Dynamic config:** "Rules get stored in a config service. Gateways poll every 30 seconds for normal updates. For emergencies, I'd add a ZooKeeper push mechanism for near-instant propagation."

---

### The Numbers to Know

| Thing | Number |
|-------|--------|
| Redis ops/sec per instance | ~100,000–200,000 |
| Redis latency | < 1ms |
| Target overhead for rate limit check | < 10ms |
| HTTP code for rate limited | 429 |
| HTTP code for rate limiter down | 503 |
| Redis TCP handshake cost (without pooling) | 20–50ms |
| Sliding window counter error margin | < 1% |

---

### Common Interviewer Follow-Ups

**"What if two requests arrive at exactly the same time for the same user?"**
→ Race condition. Solved with atomic Lua script in Redis — the entire read-modify-write runs as one operation.

**"What if Redis goes down?"**
→ Choose fail-open (availability) or fail-closed (protection) based on system requirements. Mitigate with master-replica replication and Redis Cluster failover.

**"How do you handle users behind the same IP (corporate NAT)?"**
→ Don't rely solely on IP. Use user ID for authenticated users, set IP limits higher to account for shared IPs, and prefer user-based limits for tighter control.

**"Can a client bypass the rate limiter?"**
→ Client-side rate limiting can't be trusted for security. Server-side is the source of truth. Clients can implement it as a courtesy (to avoid wasting their quota), but the server always enforces.

**"How do you rate limit a distributed microservices system?"**
→ Each service calls a centralized rate limit service (or shared Redis) rather than maintaining local state. Alternatively, enforce at the API Gateway level before traffic fans out to microservices.

---

*Last updated: 2026-04-20 | Source: hellointerview.com/learn/system-design/problem-breakdowns/distributed-rate-limiter*
