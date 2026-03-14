"""Generate 3 days of synthetic desktop activity data for testing."""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from taskmining.db.engine import get_engine, get_session_factory, init_db
from taskmining.db.models import (
    AutomationCandidate,
    Episode,
    EpisodeEvent,
    RawEvent,
)

APPS = {
    "Google Chrome": [
        ("Gmail - Inbox", "https://mail.google.com"),
        ("Bloomberg Terminal", "https://bba.bloomberg.net"),
        ("Slack | #general", "https://app.slack.com"),
        ("Google Sheets - Portfolio Tracker", "https://docs.google.com/spreadsheets/d/abc"),
        ("Jira - Sprint Board", "https://company.atlassian.net"),
        ("Stack Overflow - Python", "https://stackoverflow.com/questions"),
    ],
    "Visual Studio Code": [
        ("main.py — project", None),
        ("utils.py — project", None),
        ("test_api.py — project", None),
        ("README.md — project", None),
    ],
    "Terminal": [
        ("zsh — ~/projects", None),
        ("python3 — ~/projects", None),
        ("git log — ~/projects", None),
    ],
    "Microsoft Excel": [
        ("Q1_Report.xlsx", None),
        ("bloomberg_data_20260313.csv", None),
        ("Portfolio_Analysis.xlsx", None),
    ],
    "Slack": [
        ("#general", None),
        ("#engineering", None),
        ("DM - Alice", None),
    ],
    "Finder": [
        ("Downloads", None),
        ("Documents", None),
    ],
    "Preview": [
        ("report.pdf", None),
    ],
}

TASK_TEMPLATES = [
    {"apps": ["Google Chrome", "Microsoft Excel"], "desc": "Bloomberg data export and cleanup",
     "duration_range": (5, 20), "steps_range": (30, 150)},
    {"apps": ["Google Chrome"], "desc": "Email triage and response",
     "duration_range": (3, 15), "steps_range": (20, 80)},
    {"apps": ["Visual Studio Code", "Terminal"], "desc": "Code development and testing",
     "duration_range": (15, 60), "steps_range": (100, 500)},
    {"apps": ["Slack", "Google Chrome"], "desc": "Team communication and review",
     "duration_range": (2, 10), "steps_range": (15, 60)},
    {"apps": ["Google Chrome"], "desc": "Jira ticket updates",
     "duration_range": (3, 10), "steps_range": (20, 50)},
    {"apps": ["Microsoft Excel"], "desc": "Spreadsheet analysis",
     "duration_range": (10, 30), "steps_range": (50, 200)},
    {"apps": ["Google Chrome", "Visual Studio Code"], "desc": "Research and documentation",
     "duration_range": (5, 25), "steps_range": (30, 120)},
    {"apps": ["Finder", "Preview"], "desc": "File management and review",
     "duration_range": (1, 5), "steps_range": (5, 25)},
]

EVENT_TYPES = ["click", "keystroke", "scroll", "focus"]
ELEMENTS = [
    "Send button", "Search field", "Save", "Close", "Menu item",
    "Tab", "Link", "Text field", "Dropdown", "Checkbox",
    "Submit", "Cancel", "Next", "Previous", "Refresh",
    None, None, None,  # Some events have no element
]


def generate_raw_events(start_ts: float, duration_min: float, apps: list[str], step_count: int) -> list[dict]:
    events = []
    ts = start_ts
    interval = (duration_min * 60) / max(step_count, 1)

    for i in range(step_count):
        app = random.choice(apps)
        windows = APPS[app]
        window_title, url = random.choice(windows)

        event_type = random.choices(EVENT_TYPES, weights=[40, 30, 20, 10])[0]

        events.append({
            "timestamp": ts,
            "event_type": event_type,
            "application": app,
            "window_title": window_title,
            "url": url,
            "element_description": random.choice(ELEMENTS),
            "x": random.randint(100, 1800) if event_type in ("click", "scroll") else None,
            "y": random.randint(100, 1000) if event_type in ("click", "scroll") else None,
            "meta": json.dumps({"synthetic": True}),
        })

        ts += interval + random.uniform(-interval * 0.3, interval * 0.3)

    return events


def seed(days: int = 3):
    engine = get_engine()
    init_db(engine)
    session_factory = get_session_factory(engine)
    session = session_factory()

    now = time.time()
    all_events = []
    all_episodes = []

    for day in range(days):
        day_start = now - ((days - day) * 86400)
        # Workday: 9am-6pm with some gaps
        work_start = day_start + (9 * 3600)
        current_time = work_start

        daily_tasks = random.sample(TASK_TEMPLATES, k=min(len(TASK_TEMPLATES), random.randint(6, 10)))
        # Allow duplicates for frequently repeated tasks
        daily_tasks += random.choices(TASK_TEMPLATES[:3], k=random.randint(1, 4))
        random.shuffle(daily_tasks)

        for task in daily_tasks:
            if current_time > day_start + (18 * 3600):
                break

            duration = random.uniform(*task["duration_range"])
            steps = random.randint(*task["steps_range"])

            events = generate_raw_events(current_time, duration, task["apps"], steps)
            all_events.extend(events)

            all_episodes.append({
                "start_time": current_time,
                "end_time": current_time + (duration * 60),
                "duration_minutes": round(duration, 2),
                "primary_application": task["apps"][0],
                "task_description": task["desc"],
                "step_count": steps,
                "cluster_label": f"task:{task['desc'].lower().replace(' ', '_')[:30]}",
                "event_indices": (len(all_events) - len(events), len(all_events)),
            })

            # Gap between tasks: 1-15 minutes
            current_time += (duration * 60) + random.uniform(60, 900)

    # Insert raw events
    print(f"Inserting {len(all_events)} raw events...")
    db_events = []
    for e in all_events:
        db_events.append(RawEvent(**e))
    session.add_all(db_events)
    session.flush()

    # Insert episodes with links
    print(f"Creating {len(all_episodes)} episodes...")
    for ep_data in all_episodes:
        start_idx, end_idx = ep_data.pop("event_indices")
        episode = Episode(**ep_data)
        session.add(episode)
        session.flush()

        for evt in db_events[start_idx:end_idx]:
            session.add(EpisodeEvent(episode_id=episode.id, event_id=evt.id))

    # Generate automation candidates
    print("Generating automation candidates...")
    from collections import Counter
    cluster_counts = Counter(ep["cluster_label"] for ep in all_episodes if "cluster_label" in ep)

    candidates = []
    for cluster, count in cluster_counts.most_common():
        matching = [ep for ep in all_episodes if ep.get("cluster_label") == cluster]
        durations = [ep["duration_minutes"] for ep in matching]
        steps = [ep["step_count"] for ep in matching]

        import numpy as np
        freq = count / (days / 7) if days >= 7 else count * (7 / days)
        avg_dur = np.mean(durations)
        variance = float(np.std(durations))
        complexity = float(np.mean(steps))
        roi = (freq * avg_dur) / max(complexity, 1)

        candidates.append((cluster, freq, avg_dur, variance, complexity, roi))

    candidates.sort(key=lambda x: -x[5])
    for rank, (cluster, freq, avg_dur, var, compl, roi) in enumerate(candidates, 1):
        session.add(AutomationCandidate(
            episode_cluster=cluster,
            frequency_week=round(freq, 2),
            avg_duration_min=round(avg_dur, 2),
            variance=round(var, 2),
            complexity=round(compl, 1),
            roi_score=round(roi, 2),
            rank=rank,
            updated_at=now,
        ))

    session.commit()
    session.close()

    print(f"\nDemo data seeded:")
    print(f"  - {len(all_events)} raw events")
    print(f"  - {len(all_episodes)} episodes")
    print(f"  - {len(candidates)} automation candidates")
    print(f"  - Spanning {days} days")


if __name__ == "__main__":
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    seed(days)
