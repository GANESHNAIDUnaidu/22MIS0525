"""
Stage 6 - Priority Inbox
Fetches notifications from API and returns top-N by weight (Placement > Result > Event) + recency.
Uses a Min-Heap to efficiently maintain top-N as new notifications stream in.
"""

import requests
import heapq
from datetime import datetime

# ── CONFIG ───────────────────────────────────────────────────────────────────
BASE_URL   = "http://4.224.186.213/evaluation-service"
AUTH_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJNYXBDbGFpbXMiOnsiYXVkIjoiaHR0cDovLzIwLjI0NC41Ni4xNDQvZXZhbHVhdGlvbi1zZXJ2aWNlIiwiZW1haWwiOiJnYW5lc2gucDIwMjJhQHZpdC5hYy5pbiIsImV4cCI6MTc3ODkyOTgzOCwiaWF0IjoxNzc4OTI4OTM4LCJpc3MiOiJBZmZvcmQgTWVkaWNhbCBUZWNobm9sb2dpZXMgUHJpdmF0ZSBMaW1pdGVkIiwianRpIjoiNGJkOTY2NmEtY2QzOC00Y2I4LTllZWEtZmY4ODBlYzI2N2ZiIiwibG9jYWxlIjoiZW4tSU4iLCJuYW1lIjoiZ2FuZXNoIHBlbW1hc2FuaSIsInN1YiI6IjViODMxNjQ5LWQyNzctNDU4YS1hZjJlLWI1MWQxYmYwZDM0MyJ9LCJlbWFpbCI6ImdhbmVzaC5wMjAyMmFAdml0LmFjLmluIiwibmFtZSI6ImdhbmVzaCBwZW1tYXNhbmkiLCJyb2xsTm8iOiIyMm1pczA1MjUiLCJhY2Nlc3NDb2RlIjoiU2ZGdVdnIiwiY2xpZW50SUQiOiI1YjgzMTY0OS1kMjc3LTQ1OGEtYWYyZS1iNTFkMWJmMGQzNDMiLCJjbGllbnRTZWNyZXQiOiJkckRHdnRyZEFKUER3ZlJIIn0.WnGb58srVfTkOseU5LjIHnEC_x4n6uuq4kOC46TAl5o"

HEADERS = {
    "Authorization": f"Bearer {AUTH_TOKEN}",
    "Content-Type": "application/json"
}

# Priority weights: higher = more important
TYPE_WEIGHT = {
    "Placement": 3,
    "Result"   : 2,
    "Event"    : 1
}

TOP_N = 10   # change to 15, 20, etc. as needed


# ── SCORING ──────────────────────────────────────────────────────────────────

def compute_score(notification):
    """
    Score = type_weight * 1_000_000_000 + unix_timestamp
    This ensures type priority dominates, then recency breaks ties.
    """
    weight    = TYPE_WEIGHT.get(notification["Type"], 0)
    timestamp = datetime.strptime(notification["Timestamp"], "%Y-%m-%d %H:%M:%S")
    unix_ts   = int(timestamp.timestamp())
    return weight * 1_000_000_000 + unix_ts


# ── FETCH ─────────────────────────────────────────────────────────────────────

def fetch_notifications():
    response = requests.get(f"{BASE_URL}/notifications", headers=HEADERS)
    response.raise_for_status()
    return response.json()["notifications"]


# ── TOP-N WITH MIN-HEAP ───────────────────────────────────────────────────────

def get_top_n(notifications, n=TOP_N):
    """
    Efficiently maintain top-N notifications using a min-heap of size N.
    As new notifications come in, this runs in O(log N) per notification.
    
    Heap stores (score, index, notification) — index breaks score ties.
    """
    heap = []   # min-heap

    for idx, notif in enumerate(notifications):
        score = compute_score(notif)
        # Push onto heap
        heapq.heappush(heap, (score, idx, notif))
        # Keep only top N
        if len(heap) > n:
            heapq.heappop(heap)   # remove lowest-score item

    # Sort descending (highest priority first)
    top = sorted(heap, key=lambda x: x[0], reverse=True)
    return [(score, notif) for score, _, notif in top]


# ── DISPLAY ───────────────────────────────────────────────────────────────────

def display_priority_inbox(top_notifications):
    print("\n" + "=" * 72)
    print(f"  🔔  PRIORITY INBOX  —  Top {TOP_N} Notifications")
    print("=" * 72)
    print(f"  {'#':<4} {'Type':<12} {'Message':<30} {'Timestamp':<22} {'Score'}")
    print(f"  {'-'*4} {'-'*12} {'-'*30} {'-'*22} {'-'*12}")

    for rank, (score, notif) in enumerate(top_notifications, start=1):
        icon = {"Placement": "🏢", "Result": "📊", "Event": "🎉"}.get(notif["Type"], "🔔")
        print(
            f"  {rank:<4} "
            f"{icon} {notif['Type']:<10} "
            f"{notif['Message']:<30} "
            f"{notif['Timestamp']:<22} "
            f"{score}"
        )

    print("=" * 72)
    print(f"\n  Priority Rule: Placement (3) > Result (2) > Event (1)")
    print(f"  Tie-breaker : More recent notifications rank higher\n")


# ── SIMULATE STREAMING ────────────────────────────────────────────────────────

def simulate_streaming(existing_notifications):
    """
    Simulates new notifications arriving in real-time.
    Adds 3 fake new notifications and re-computes top-N.
    """
    new_notifications = [
        {
            "ID"       : "new-0001",
            "Type"     : "Placement",
            "Message"  : "Google hiring - new arrival",
            "Timestamp": "2026-04-22 17:55:00"
        },
        {
            "ID"       : "new-0002",
            "Type"     : "Event",
            "Message"  : "Annual sports day",
            "Timestamp": "2026-04-22 17:54:00"
        },
        {
            "ID"       : "new-0003",
            "Type"     : "Result",
            "Message"  : "end-sem results published",
            "Timestamp": "2026-04-22 17:56:00"
        }
    ]

    print("\n[Streaming] 3 new notifications arrived...")
    all_notifications = existing_notifications + new_notifications
    top = get_top_n(all_notifications, TOP_N)

    print("\n" + "=" * 72)
    print(f"  🔔  PRIORITY INBOX (After New Arrivals)  —  Top {TOP_N}")
    print("=" * 72)
    print(f"  {'#':<4} {'Type':<12} {'Message':<30} {'Timestamp':<22} {'Score'}")
    print(f"  {'-'*4} {'-'*12} {'-'*30} {'-'*22} {'-'*12}")
    for rank, (score, notif) in enumerate(top, start=1):
        icon = {"Placement": "🏢", "Result": "📊", "Event": "🎉"}.get(notif["Type"], "🔔")
        print(
            f"  {rank:<4} "
            f"{icon} {notif['Type']:<10} "
            f"{notif['Message']:<30} "
            f"{notif['Timestamp']:<22} "
            f"{score}"
        )
    print("=" * 72)


# ── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    print("[1] Fetching notifications from API...")
    notifications = fetch_notifications()
    print(f"    Fetched {len(notifications)} notifications.")

    print(f"\n[2] Computing top {TOP_N} by priority (weight + recency)...")
    top = get_top_n(notifications, TOP_N)

    display_priority_inbox(top)

    print("[3] Simulating new incoming notifications (streaming test)...")
    simulate_streaming(notifications)


if __name__ == "__main__":
    main()
