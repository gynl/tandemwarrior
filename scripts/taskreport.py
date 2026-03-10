#!/home/geo/.venv/eisenhower/bin/python
#!/usr/bin/env python3
import json
import subprocess
import re
from datetime import datetime, timedelta
from collections import defaultdict
import sys
import argparse

BLOCK_MINUTES = 20

def get_tasks():
    result = subprocess.run(["task", "export"], capture_output=True, text=True)
    return json.loads(result.stdout)

def extract_sessions(task):
    """Retourne une liste de sessions (début, fin) depuis le log."""
    if "annotations" not in task:
        return []

    log = "\n".join(a["description"] for a in task["annotations"])
    sessions = []
    stack = []
    pattern_start = re.compile(r"Start set to '(.*?)'")
    pattern_stop = re.compile(r"Start deleted \(duration: (.*?)\)")
    pattern_change = re.compile(r"Start changed from '(.*?)' to '(.*?)'")

    lines = log.splitlines()
    for line in lines:
        if match := pattern_start.search(line):
            dt = parse_dt(match.group(1))
            stack.append(dt)
        elif match := pattern_change.search(line):
            # mise à jour du start
            stack.pop()
            dt = parse_dt(match.group(2))
            stack.append(dt)
        elif match := pattern_stop.search(line):
            if stack:
                start = stack.pop()
                end = extract_timestamp_from_log_line(line)
                if end is None:
                    end = start + parse_duration(match.group(1))
                sessions.append((start, end))
    return sessions

def parse_dt(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")

def extract_timestamp_from_log_line(line):
    # ligne log de type : 2025-06-09 16:37:49 Start deleted (duration: 3:00:49).
    match = re.match(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line)
    if match:
        return parse_dt(match.group(1))
    return None

def parse_duration(s):
    h, m, s = [int(part) for part in s.split(":")]
    return timedelta(hours=h, minutes=m, seconds=s)

def group_by_day(sessions):
    per_day = defaultdict(timedelta)
    for start, end in sessions:
        current = start
        while current.date() < end.date():
            midnight = datetime.combine(current.date() + timedelta(days=1), datetime.min.time())
            per_day[current.date()] += midnight - current
            current = midnight
        per_day[current.date()] += end - current
    return per_day

def print_report(day_map, est_map):
    print("Date       │ Réel   │ Estimé │ Graphique")
    print("───────────┼────────┼────────┼───────────────────────────────")
    for date in sorted(day_map):
        actual = day_map[date]
        est = est_map.get(date, 0)
        real_hours = round(actual.total_seconds() / 3600, 1)
        est_blocks = est
        est_hours = est_blocks * BLOCK_MINUTES / 60
        bar_real = "█" * int(real_hours * 2)
        bar_est = "░" * int(est_hours * 2)
        print(f"{date:%Y-%m-%d} │ {real_hours:5}h │ {est_blocks:>4}b │ {bar_real}{bar_est}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("period", nargs="*", help="today | yesterday | YYYYMMDD | YYYYMM | from YYYYMMDD to YYYYMMDD")
    args = parser.parse_args()

    # Détection de la période
    today = datetime.today().date()
    if not args.period or args.period == ["today"]:
        start_date = end_date = today
    elif args.period == ["yesterday"]:
        start_date = end_date = today - timedelta(days=1)
    elif len(args.period) == 1 and re.match(r"\d{8}$", args.period[0]):
        y, m, d = int(args.period[0][:4]), int(args.period[0][4:6]), int(args.period[0][6:])
        start_date = end_date = datetime(y, m, d).date()
    elif len(args.period) == 1 and re.match(r"\d{6}$", args.period[0]):
        y, m = int(args.period[0][:4]), int(args.period[0][4:6])
        start_date = datetime(y, m, 1).date()
        if m == 12:
            end_date = datetime(y+1, 1, 1).date() - timedelta(days=1)
        else:
            end_date = datetime(y, m+1, 1).date() - timedelta(days=1)
    elif args.period[:2] == ["from", "to"] and len(args.period) == 4:
        start_date = datetime.strptime(args.period[2], "%Y%m%d").date()
        end_date = datetime.strptime(args.period[3], "%Y%m%d").date()
    else:
        print("Syntaxe invalide.")
        sys.exit(1)

    tasks = get_tasks()
    total_day = defaultdict(timedelta)
    est_day = defaultdict(int)

    for task in tasks:
        sessions = extract_sessions(task)
        for start, end in sessions:
            if "start" in task and "end" not in task:
                continue  # Tâche encore en cours
            grouped = group_by_day([(start, end)])
            for date, duration in grouped.items():
                if start_date <= date <= end_date:
                    total_day[date] += duration
                    if "estimate" in task:
                        est_day[date] += int(task["estimate"])

    print_report(total_day, est_day)

if __name__ == "__main__":
    main()

