# Notification System Design

---

## Stage 1

### Core Actions the Notification Platform Should Support

1. Get all notifications for a student
2. Get a single notification
3. Mark notification as read
4. Mark all notifications as read
5. Delete a notification
6. Get unread notification count

---

### REST API Endpoints

#### 1. Get All Notifications for a Student
```
GET /api/v1/students/{studentId}/notifications
```
**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```
**Query Params:**
```
?page=1&limit=20&type=Placement&isRead=false
```
**Response (200):**
```json
{
  "success": true,
  "data": {
    "notifications": [
      {
        "id": "uuid",
        "studentId": "uuid",
        "type": "Placement",
        "message": "Google is hiring",
        "isRead": false,
        "createdAt": "2026-04-22T17:49:42Z"
      }
    ],
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 100
    }
  }
}
```

---

#### 2. Get Single Notification
```
GET /api/v1/students/{studentId}/notifications/{notificationId}
```
**Headers:**
```
Authorization: Bearer <token>
```
**Response (200):**
```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "studentId": "uuid",
    "type": "Result",
    "message": "Mid-sem results are out",
    "isRead": false,
    "createdAt": "2026-04-22T17:49:42Z"
  }
}
```

---

#### 3. Mark Notification as Read
```
PATCH /api/v1/students/{studentId}/notifications/{notificationId}/read
```
**Headers:**
```
Authorization: Bearer <token>
```
**Response (200):**
```json
{
  "success": true,
  "message": "Notification marked as read"
}
```

---

#### 4. Mark All Notifications as Read
```
PATCH /api/v1/students/{studentId}/notifications/read-all
```
**Headers:**
```
Authorization: Bearer <token>
```
**Response (200):**
```json
{
  "success": true,
  "message": "All notifications marked as read"
}
```

---

#### 5. Delete a Notification
```
DELETE /api/v1/students/{studentId}/notifications/{notificationId}
```
**Headers:**
```
Authorization: Bearer <token>
```
**Response (200):**
```json
{
  "success": true,
  "message": "Notification deleted"
}
```

---

#### 6. Get Unread Count
```
GET /api/v1/students/{studentId}/notifications/unread-count
```
**Response (200):**
```json
{
  "success": true,
  "data": {
    "unreadCount": 5
  }
}
```

---

### Notification Schema (JSON)

```json
{
  "id": "uuid-v4",
  "studentId": "uuid-v4",
  "type": "Placement | Result | Event",
  "message": "string",
  "isRead": false,
  "createdAt": "ISO 8601 timestamp"
}
```

---

### Real-Time Notification Mechanism

**Chosen Approach: WebSockets**

- When a student logs in, the client opens a persistent WebSocket connection to the server.
- The server maintains a map of `studentId → WebSocket connection`.
- When HR triggers "Notify All", the backend sends the message through the WebSocket to all connected students instantly.
- For students who are offline, notifications are saved to the database and delivered on next login.

**Why WebSockets over SSE or Polling:**
- WebSockets are full-duplex — ideal for real-time bidirectional communication.
- SSE is one-way and polling is inefficient at scale.
- WebSockets have low latency and low overhead once connected.

**Connection Flow:**
```
Client → WS Handshake → Server authenticates token → Connection stored
Server → Event fires → Push to all connected studentIds → Client receives instantly
```

---

## Stage 2

### Recommended Database: PostgreSQL

**Why PostgreSQL:**
- Strong ACID compliance — critical for reliable notification delivery.
- Excellent support for ENUMs, UUIDs, and indexes.
- Mature ecosystem with great performance tuning options.
- Native support for JSONB if schema needs to be extended.

---

### DB Schema

```sql
-- Students table
CREATE TABLE students (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name       VARCHAR(255) NOT NULL,
  email      VARCHAR(255) UNIQUE NOT NULL,
  created_at TIMESTAMP DEFAULT NOW()
);

-- Notification type enum
CREATE TYPE notification_type AS ENUM ('Placement', 'Result', 'Event');

-- Notifications table
CREATE TABLE notifications (
  id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id        UUID NOT NULL REFERENCES students(id) ON DELETE CASCADE,
  notification_type notification_type NOT NULL,
  message           TEXT NOT NULL,
  is_read           BOOLEAN DEFAULT FALSE,
  created_at        TIMESTAMP DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX idx_notifications_student_id    ON notifications(student_id);
CREATE INDEX idx_notifications_is_read       ON notifications(is_read);
CREATE INDEX idx_notifications_created_at    ON notifications(created_at DESC);
CREATE INDEX idx_notifications_type          ON notifications(notification_type);

-- Composite index for common query pattern
CREATE INDEX idx_notifications_student_unread
  ON notifications(student_id, is_read, created_at DESC);
```

---

### Problems as Data Volume Grows and Solutions

| Problem | Solution |
|---|---|
| Table grows to millions of rows → slow queries | Partition table by `created_at` (monthly partitions) |
| Single DB can't handle read load | Add read replicas; route SELECT queries to replicas |
| Fetching unread count on every page load is expensive | Cache count in Redis, invalidate on new notification |
| Old notifications waste storage | Archive/delete notifications older than 6 months |
| Write bottleneck on 50,000 inserts | Use async job queue (e.g., BullMQ / Celery) for bulk inserts |

---

### SQL Queries Based on Stage 1 APIs

**Get all unread notifications for a student:**
```sql
SELECT *
FROM notifications
WHERE student_id = $1
  AND is_read = FALSE
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;
```

**Mark one notification as read:**
```sql
UPDATE notifications
SET is_read = TRUE
WHERE id = $1
  AND student_id = $2;
```

**Mark all as read:**
```sql
UPDATE notifications
SET is_read = TRUE
WHERE student_id = $1
  AND is_read = FALSE;
```

**Get unread count:**
```sql
SELECT COUNT(*)
FROM notifications
WHERE student_id = $1
  AND is_read = FALSE;
```

**Delete a notification:**
```sql
DELETE FROM notifications
WHERE id = $1
  AND student_id = $2;
```

---

## Stage 3

### Analysis of the Slow Query

```sql
SELECT * FROM notifications
WHERE studentID = 1042 AND isRead = false
ORDER BY createdAt DESC;
```

**Is the query accurate?**
Yes, the logic is correct — it fetches all unread notifications for a student, newest first.

**Why is it slow?**
- With 5,000,000 rows, no composite index means a full table scan.
- `SELECT *` fetches all columns including large TEXT fields unnecessarily.
- No `LIMIT` clause — it fetches every unread row even if the UI shows only 20.
- Sorting `ORDER BY createdAt DESC` on an unindexed column is expensive.

**What to change:**
```sql
-- Add a composite index covering all WHERE + ORDER BY columns
CREATE INDEX idx_notifications_student_unread
  ON notifications(student_id, is_read, created_at DESC);

-- Optimized query: select only needed columns, add pagination
SELECT id, notification_type, message, created_at
FROM notifications
WHERE student_id = 1042
  AND is_read = FALSE
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;
```

**Computation cost improvement:**
- Before: O(N) full table scan → O(N log N) sort → very slow
- After: O(log N) index seek + O(K) fetch where K = page size → very fast

---

**Is adding indexes on every column a good idea?**

No. This is bad advice. Reasons:
- Every index consumes disk space and memory.
- Every INSERT/UPDATE/DELETE must update all indexes — write performance degrades significantly.
- Indexes on low-cardinality columns (like boolean `isRead`) alone are not very selective.
- Only add indexes that match actual query patterns.

---

**Query: All students who got a Placement notification in the last 7 days:**
```sql
SELECT DISTINCT student_id
FROM notifications
WHERE notification_type = 'Placement'
  AND created_at >= NOW() - INTERVAL '7 days';
```

---

## Stage 4

### Problem
Notifications are fetched from the database on every page load for every student. At 50,000 students, this causes thousands of DB hits per minute.

---

### Solutions and Tradeoffs

#### Strategy 1: In-Memory Caching with Redis

Store each student's notification list in Redis with a TTL (e.g., 60 seconds).

```
GET  /notifications → Check Redis first → if miss, query DB → store in Redis → return
POST /notifications → Insert to DB → Invalidate Redis key for that student
```

**Tradeoffs:**
| Pro | Con |
|---|---|
| Drastically reduces DB load | Slight staleness (up to TTL seconds) |
| Sub-millisecond read latency | Cache invalidation logic adds complexity |
| Scales horizontally | Extra infrastructure (Redis server) |

---

#### Strategy 2: Unread Count Caching

Instead of caching the full list, only cache the unread count per student in Redis. This is the most-fetched piece of data (shown on the bell icon).

```
Redis key: unread_count:{studentId} → integer
Invalidate on: new notification inserted, notification marked read
```

**Tradeoffs:**
| Pro | Con |
|---|---|
| Very lightweight, easy to implement | Only solves count, not full list |
| Near-zero staleness with event-driven invalidation | Need to handle race conditions |

---

#### Strategy 3: Pagination + DB Query Optimization

Ensure every query uses `LIMIT/OFFSET` and the composite index from Stage 3. This reduces DB load significantly without any caching infrastructure.

**Tradeoffs:**
| Pro | Con |
|---|---|
| Simple, no extra infrastructure | DB is still hit on every page load |
| Accurate data always | Not as fast as cache for repeat requests |

---

#### Recommended Approach

Combine all three:
1. Use the composite index (Stage 3) for efficient queries.
2. Cache unread count in Redis (cheap and high-impact).
3. Cache full notification list in Redis with 30-60s TTL for repeat visitors.
4. Use WebSocket push (Stage 1) so the client only re-fetches when there is actually a new notification.

---

## Stage 5

### Shortcomings of the Original Implementation

```
function notify_all(student_ids: array, message: string):
    for student_id in student_ids:
        send_email(student_id, message)
        save_to_db(student_id, message)
        push_to_app(student_id, message)
```

**Problems:**
1. **Sequential processing** — 50,000 students processed one by one. If each takes 100ms, total time = 83 minutes. Unacceptable.
2. **No error handling** — if `send_email` fails for student 200, the loop crashes and remaining 49,800 students never get notified.
3. **No retry mechanism** — failed emails are lost permanently.
4. **Tight coupling** — email, DB, and push happen together. If DB is slow, email is blocked.
5. **No atomicity** — partial success leaves the system in an inconsistent state.

---

### What Happened (200 Failed Emails)

The `send_email` API call failed midway (network issue, rate limit, etc.). Since there is no retry, those 200 students never got the email. The system has no record of which students failed.

---

### Should DB save and email happen together?

**No.** They should be decoupled.
- Saving to DB should happen first and always — it is the source of truth.
- Email is a side effect and can be retried independently.
- If they are coupled and email fails, rolling back the DB insert means the student has no record of the notification at all — worse outcome.

---

### Redesigned Solution

**Architecture: Message Queue (e.g., Redis BullMQ / RabbitMQ)**

```
HR clicks "Notify All"
    → Save all 50,000 notifications to DB in bulk (single transaction)
    → Enqueue 50,000 jobs to the message queue
    → Return 202 Accepted to HR immediately

Queue Workers (run in parallel, e.g., 20 workers):
    → Dequeue job
    → send_email(student_id, message)    ← retried up to 3 times on failure
    → push_to_app(student_id, message)   ← retried up to 3 times on failure
    → Mark job as complete
    → Log failures to a dead-letter queue for manual review
```

---

### Revised Pseudocode

```
function notify_all(student_ids: array, message: string):

    # Step 1: Bulk insert all notifications to DB in one transaction
    BEGIN TRANSACTION
        FOR EACH student_id IN student_ids:
            save_to_db(student_id, message)
    COMMIT TRANSACTION
    # If this fails, nothing was saved — clean state

    # Step 2: Enqueue delivery jobs (non-blocking, returns immediately)
    FOR EACH student_id IN student_ids:
        enqueue_job(queue="notifications", payload={student_id, message})

    RETURN "Accepted - delivery in progress"


# Worker (runs in parallel across N worker processes)
function process_job(job):
    student_id = job.student_id
    message    = job.message

    TRY (up to 3 times with exponential backoff):
        send_email(student_id, message)
    ON FINAL FAILURE:
        log_to_dead_letter_queue(student_id, "email_failed")

    TRY (up to 3 times):
        push_to_app(student_id, message)
    ON FINAL FAILURE:
        log_to_dead_letter_queue(student_id, "push_failed")
```

**Key improvements:**
- DB insert is decoupled from email — DB always has the record.
- Parallel workers reduce 83 minutes → ~2-3 minutes with 20 workers.
- Failed jobs are retried automatically.
- Dead-letter queue captures persistent failures for manual review.
- HR gets an immediate response — no timeout.

---

## Stage 6

### Approach: Priority Score + Min-Heap

**Priority Formula:**
```
score = type_weight × 1,000,000,000 + unix_timestamp
```

Where:
- Placement → weight 3
- Result    → weight 2
- Event     → weight 1

Multiplying by 1 billion ensures type always dominates. Within the same type, more recent notifications rank higher due to larger unix timestamp.

**Why Min-Heap for Top-N:**
- A min-heap of size N is maintained as notifications arrive.
- For each new notification, compute its score and push to heap.
- If heap exceeds N, pop the minimum (lowest priority) item.
- Result: heap always contains the top-N highest-priority notifications.
- Time complexity: O(M log N) where M = total notifications, N = top count.
- This is far more efficient than sorting all M notifications every time.

**Handling Streaming / New Arrivals:**
- As new notifications arrive via WebSocket, compute score and push to the heap.
- If the new notification's score > heap minimum, it displaces the lowest-priority item.
- The top-N updates in O(log N) time — no full re-sort needed.

See `stage6_priority_inbox/priority_inbox.py` for full working implementation.
