# Campus Hiring Evaluation - Backend

## Repository Structure

```
├── vehicle_scheduling/
│   ├── solution.py              ← Knapsack optimizer (Vehicle Maintenance Scheduler)
│   └── screenshots/             ← Output screenshots (add after running)
│
├── stage6_priority_inbox/
│   ├── priority_inbox.py        ← Priority Inbox working code (Stage 6)
│   └── screenshots/             ← Output screenshots (add after running)
│
└── notification_system_design.md  ← All 6 stages written responses
```

---

## Part 1: Vehicle Maintenance Scheduler

### Problem
For each depot with a fixed mechanic-hour budget, select the subset of vehicle tasks
that maximizes total operational impact without exceeding the budget.

### Algorithm
**0/1 Knapsack with Dynamic Programming**
- Time complexity: O(N × W) where N = number of tasks, W = mechanic-hours budget
- Backtracks the DP table to identify which tasks were selected

### How to Run
```bash
cd vehicle_scheduling
pip install requests
# Set your AUTH_TOKEN in solution.py
python solution.py
```

---

## Part 2: Campus Notifications Microservice

### Stage 1 — REST API Design + Real-Time Mechanism
### Stage 2 — Database Design (PostgreSQL) + Schema + Queries
### Stage 3 — Query Optimization Analysis
### Stage 4 — Caching Strategies (Redis)
### Stage 5 — Bulk Notification Redesign (Message Queue)
### Stage 6 — Priority Inbox Implementation

All written responses: `notification_system_design.md`

### Stage 6 - How to Run Priority Inbox
```bash
cd stage6_priority_inbox
pip install requests
# Set your AUTH_TOKEN in priority_inbox.py
python priority_inbox.py
```

---

## Setup

Both Python files require:
```bash
pip install requests
```

Replace `YOUR_BEARER_TOKEN_HERE` in both files with your actual evaluation token.
