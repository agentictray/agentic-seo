"""Write events.csv and paid.csv for Pipewren's example customers.   python3 tests/demo_usage.py FOLDER"""
import csv
import datetime
import os
import sys

DAY = datetime.date(2026, 12, 28)
# account, monthly price, agent calls a day, days since the agent's last call, days since a person's last call, actions, 429s in the last week of calls
ACCOUNTS = [
    ("Harbor Dental", 400, 160, 25, 1, ["contacts.list", "notes.create", "deals.create"], 212),
    ("Oakline Roofing", 400, 90, 19, 19, ["contacts.list", "contacts.create"], 0),
    ("Fernhill Legal", 900, 300, 0, 0, ["contacts.search", "deals.create", "notes.create", "deals.edit"], 640),
    ("Brightmoor Gyms", 400, 40, 0, 2, ["contacts.list"], 0),
    ("Tallow Studio", 400, 0, None, 96, ["contacts.list"], 0),
    ("Copperfield Foods", 900, 220, 0, 0, ["contacts.search", "contacts.create", "deals.edit"], 0),
    ("Marsh and Vale", 400, 75, 0, 3, ["deals.create", "deals.edit"], 0),
    ("Juniper Freight", 400, 0, None, 1, ["contacts.list", "deals.create"], 0),
]


def write(folder, today=DAY, days=120):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "events.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["account", "date", "via", "feature", "status", "calls"])
        for name, _, agent, a_gap, p_gap, acts, walls in ACCOUNTS:
            for back in range(days, -1, -1):
                d = today - datetime.timedelta(days=back)
                for i, act in enumerate(acts):
                    if agent and back >= a_gap:
                        slow = 3 if name == "Marsh and Vale" and back < 14 else 1
                        w.writerow([name, d, "agent", act, 200, max(1, agent // len(acts) // slow)])
                    if back >= p_gap and (back + i) % 3 == 0:
                        w.writerow([name, d, "person", act, 200, 4 + i])
                if walls and a_gap <= back < a_gap + 7:
                    w.writerow([name, d, "agent", acts[0], 429, walls // 7 + (1 if back - a_gap < walls % 7 else 0)])
    with open(os.path.join(folder, "paid.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["account", "monthly"])
        w.writerows((a[0], a[1]) for a in ACCOUNTS)


if __name__ == "__main__":
    write(sys.argv[1] if len(sys.argv) > 1 else ".")
