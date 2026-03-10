#!/usr/bin/env python3
import argparse
import subprocess
import json
from datetime import datetime, timedelta
from icalendar import Calendar, Event
import sys

PAUSE_START = (12, 0)  # 12:00
PAUSE_DURATION = timedelta(minutes=45)

def run_timewarrior(date_str):
    cmd = ["timew", "export", date_str]
    try:
        result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, text=True)
    except subprocess.CalledProcessError as e:
        print("Erreur lors de l'appel à timewarrior:", e, file=sys.stderr)
        sys.exit(1)
    return json.loads(result.stdout)

def adjust_entries(entries):
    adjusted = []
    prev_end = None
    for entry in entries:
        new_entry = entry.copy()
        if "end" in new_entry:
            start = datetime.fromisoformat(new_entry["start"].replace("Z", "+00:00"))
            end = datetime.fromisoformat(new_entry["end"].replace("Z", "+00:00"))
            duration = end - start

            if prev_end:
                new_start = prev_end + timedelta(minutes=1)
                # Pause fixe
                pause_start_dt = new_start.replace(hour=PAUSE_START[0]-1, minute=PAUSE_START[1], second=0, microsecond=0)
                pause_end_dt = pause_start_dt + PAUSE_DURATION
                # ✅ Comparaison en naïf pour éviter TypeError
                ns = new_start.replace(tzinfo=None)
                ps = pause_start_dt.replace(tzinfo=None)
                pe = pause_end_dt.replace(tzinfo=None)
                if ns >= ps and ns < pe:
                    new_start = pause_end_dt
                new_end = new_start + duration
                new_entry["start"] = new_start.isoformat()
                new_entry["end"] = new_end.isoformat()
            prev_end = datetime.fromisoformat(new_entry["end"].replace("Z", "+00:00"))
        else:
            prev_end = datetime.now()
        adjusted.append(new_entry)
    return adjusted

def extend_pomodoro(entry):
    if "end" not in entry:
        return entry
    start = datetime.fromisoformat(entry["start"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(entry["end"].replace("Z", "+00:00"))
    minutes = int((end - start).total_seconds() // 60)
    bonus_map = [5, 5, 5, 15]
    bonus = 0
    if minutes > 0:
        bonus += bonus_map[0]
    for i in range(1, len(bonus_map)):
        if minutes >= (i + 1) * 15:
            bonus += bonus_map[i]
    new_end = end + timedelta(minutes=bonus)
    new_entry = entry.copy()
    new_entry["end"] = new_end.isoformat()
    return new_entry

def make_ics(entries, category):
    cal = Calendar()
    cal.add("prodid", "-//Timewarrior Export Simplifié//tw2ics//")
    cal.add("version", "2.0")

    for entry in entries:
        event = Event()
        start = datetime.fromisoformat(entry["start"].replace("Z", "+00:00"))
        event.add("dtstart", start)
        if "end" in entry:
            end = datetime.fromisoformat(entry["end"].replace("Z", "+00:00"))
            event.add("dtend", end)
        else:
            event.add("dtend", datetime.now())
        tags = entry.get("tags", [])
        description = ""
        summary = []
        for tag in tags:
            if tag.startswith("-TW-"):
                description = tag
            else:
                summary.append(tag)
        event.add("summary", ", ".join(summary)) if summary else "(sans titre)"
        if description:
            event.add("description",description)
        event.add("categories", category)
        event.add("class", "PRIVATE")
        cal.add_component(event)
    return cal.to_ical()

def main():
    parser = argparse.ArgumentParser(description="Exporter Timewarrior en .ics pour une date spécifique")
    parser.add_argument("--date", default="today", help="Date au format YYYY-MM-DD")
    parser.add_argument("--pomodoro", "-p",  action="store_false" )
    parser.add_argument("--adjust", "-a",  action="store_false" )
    parser.add_argument("--title", "-t")
    parser.add_argument("--category", "-c", default="did")
    args = parser.parse_args()
    date_str = args.date
    data = run_timewarrior(date_str)
    if args.pomodoro:
        data = [extend_pomodoro(e) for e in data]
    if args.adjust:
        data = adjust_entries(data)

    ics_bytes = make_ics(data,args.category)
    filename = f"timew_export_{args.title if args.title else date_str}.ics"
    with open(filename, "wb") as f:
        f.write(ics_bytes)
    print(f"Exporté vers {filename}")

if __name__ == "__main__":
    main()
