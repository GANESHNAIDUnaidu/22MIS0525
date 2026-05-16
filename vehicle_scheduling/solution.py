"""
Vehicle Maintenance Scheduler Microservice
Uses 0/1 Knapsack (Dynamic Programming) to maximize Impact within MechanicHours budget.
"""

import requests
from logger import get_logger, http_get, log_timing

# ── LOGGER ───────────────────────────────────────────────────────────────────
log = get_logger("vehicle_scheduler")

# ── CONFIG ──────────────────────────────────────────────────────────────────
BASE_URL = "http://4.224.186.213/evaluation-service"
AUTH_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJNYXBDbGFpbXMiOnsiYXVkIjoiaHR0cDovLzIwLjI0NC41Ni4xNDQvZXZhbHVhdGlvbi1zZXJ2aWNlIiwiZW1haWwiOiJnYW5lc2gucDIwMjJhQHZpdC5hYy5pbiIsImV4cCI6MTc3ODkzMjQ5NCwiaWF0IjoxNzc4OTMxNTk0LCJpc3MiOiJBZmZvcmQgTWVkaWNhbCBUZWNobm9sb2dpZXMgUHJpdmF0ZSBMaW1pdGVkIiwianRpIjoiMTNlZDExODUtOWMzZi00MjQyLTg3ZGMtNDBiZTAyN2ZjNjcxIiwibG9jYWxlIjoiZW4tSU4iLCJuYW1lIjoiZ2FuZXNoIHBlbW1hc2FuaSIsInN1YiI6IjViODMxNjQ5LWQyNzctNDU4YS1hZjJlLWI1MWQxYmYwZDM0MyJ9LCJlbWFpbCI6ImdhbmVzaC5wMjAyMmFAdml0LmFjLmluIiwibmFtZSI6ImdhbmVzaCBwZW1tYXNhbmkiLCJyb2xsTm8iOiIyMm1pczA1MjUiLCJhY2Nlc3NDb2RlIjoiU2ZGdVdnIiwiY2xpZW50SUQiOiI1YjgzMTY0OS1kMjc3LTQ1OGEtYWYyZS1iNTFkMWJmMGQzNDMiLCJjbGllbnRTZWNyZXQiOiJkckRHdnRyZEFKUER3ZlJIIn0.63SnvdLH1o6jqUYFgAluHRPO-cVSqG1VXXRJI_x9O5A"

HEADERS = {
    "Authorization": f"Bearer {AUTH_TOKEN}",
    "Content-Type": "application/json"
}

# ── API CALLS ────────────────────────────────────────────────────────────────

@log_timing(logger=log)
def fetch_depots():
    """Fetch all depots and their mechanic-hour budgets."""
    depots = http_get(f"{BASE_URL}/depots", log, headers=HEADERS).json()["depots"]
    log.info("Depots fetched", extra={"count": len(depots)})
    return depots


@log_timing(logger=log)
def fetch_vehicles():
    """Fetch all vehicle maintenance tasks."""
    vehicles = http_get(f"{BASE_URL}/vehicles", log, headers=HEADERS).json()["vehicles"]
    log.info("Vehicles fetched", extra={"count": len(vehicles)})
    return vehicles


# ── KNAPSACK ALGORITHM (0/1 DP) ──────────────────────────────────────────────

@log_timing(logger=log)
def knapsack(tasks, capacity):
    """
    0/1 Knapsack using Dynamic Programming.

    tasks    : list of dicts with 'Duration' (weight) and 'Impact' (value)
    capacity : mechanic-hours available (the knapsack capacity)

    Returns:
        max_impact  : maximum total impact achievable
        chosen_tasks: list of tasks selected
    """
    log.debug("Knapsack started", extra={"task_count": len(tasks), "capacity": capacity})
    n = len(tasks)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        duration = tasks[i - 1]["Duration"]
        impact   = tasks[i - 1]["Impact"]
        for w in range(capacity + 1):
            dp[i][w] = dp[i - 1][w]
            if duration <= w:
                dp[i][w] = max(dp[i][w], dp[i - 1][w - duration] + impact)

    chosen_tasks = []
    w = capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            chosen_tasks.append(tasks[i - 1])
            w -= tasks[i - 1]["Duration"]

    log.debug("Knapsack finished",
              extra={"tasks_selected": len(chosen_tasks), "max_impact": dp[n][capacity]})
    return dp[n][capacity], chosen_tasks


# ── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    log.info("Vehicle Maintenance Scheduler starting")

    print("=" * 65)
    print("  Vehicle Maintenance Scheduler")
    print("=" * 65)

    print("\n[1] Fetching depots...")
    depots = fetch_depots()
    print(f"    Found {len(depots)} depots.")

    print("\n[2] Fetching vehicle tasks...")
    vehicles = fetch_vehicles()
    print(f"    Found {len(vehicles)} tasks.")

    print("\n[3] Running Knapsack Optimization per depot...\n")
    print("-" * 65)

    total_summary = []

    for depot in depots:
        depot_id       = depot["ID"]
        mechanic_hours = depot["MechanicHours"]

        log.info("Processing depot",
                 extra={"depot_id": depot_id, "mechanic_hours": mechanic_hours})

        max_impact, chosen = knapsack(vehicles, mechanic_hours)

        total_duration = sum(t["Duration"] for t in chosen)
        total_impact   = sum(t["Impact"]   for t in chosen)

        log.info("Depot optimisation complete",
                 extra={
                     "depot_id":       depot_id,
                     "tasks_selected": len(chosen),
                     "hours_used":     total_duration,
                     "hours_remaining": mechanic_hours - total_duration,
                     "total_impact":   total_impact,
                 })

        total_summary.append({
            "DepotID"       : depot_id,
            "Budget"        : mechanic_hours,
            "HoursUsed"     : total_duration,
            "HoursRemaining": mechanic_hours - total_duration,
            "TasksSelected" : len(chosen),
            "TotalImpact"   : total_impact
        })

        print(f"  Depot ID        : {depot_id}")
        print(f"  Mechanic Budget : {mechanic_hours} hours")
        print(f"  Tasks Selected  : {len(chosen)}")
        print(f"  Hours Used      : {total_duration} / {mechanic_hours}")
        print(f"  Hours Remaining : {mechanic_hours - total_duration}")
        print(f"  Total Impact    : {total_impact}")
        print()
        print(f"  {'TaskID':<40} {'Duration':>8} {'Impact':>7}")
        print(f"  {'-'*40} {'-'*8} {'-'*7}")
        for task in chosen:
            print(f"  {task['TaskID']:<40} {task['Duration']:>8} {task['Impact']:>7}")
        print("-" * 65)

    print("\n SUMMARY")
    print("=" * 65)
    print(f"  {'DepotID':>7} {'Budget':>8} {'Used':>6} {'Left':>6} {'Tasks':>6} {'Impact':>8}")
    print(f"  {'-'*7} {'-'*8} {'-'*6} {'-'*6} {'-'*6} {'-'*8}")
    for s in total_summary:
        print(f"  {s['DepotID']:>7} {s['Budget']:>8} {s['HoursUsed']:>6} "
              f"{s['HoursRemaining']:>6} {s['TasksSelected']:>6} {s['TotalImpact']:>8}")
    print("=" * 65)

    log.info("Vehicle Maintenance Scheduler finished",
             extra={"depots_processed": len(total_summary)})


if __name__ == "__main__":
    main()