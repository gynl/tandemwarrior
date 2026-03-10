#!/usr/bin/env python3
import shutil
import subprocess
import json
from datetime import datetime, timedelta
from dateutil.parser import isoparse
from dateutil import tz
import argparse

# -----------------------
# Helpers
# -----------------------
def run_timewarrior(filters):
    cmd = ["timew", "export"] + filters
    result = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, text=True)
    return json.loads(result.stdout)

def parse_duration(dur):
    # ex: "T12:00PT45M"
    tpart, ppart = dur.split("PT")
    pause_start = datetime.strptime(tpart[1:], "%H:%M").time()
    mins = 0
    if "H" in ppart:
        h, rest = ppart.split("H")
        mins += int(h)*60
        ppart = rest
    if "M" in ppart:
        m = ppart.replace("M", "")
        mins += int(m)
    return pause_start, mins

def adjust_no_gaps(entries, pause=None):
    adjusted = []
    prev_end = None
    for e in entries:
        new = e.copy()
        if prev_end and "end" in new:
            start = isoparse(new["start"])
            if start > prev_end + timedelta(minutes=1):
                duration = isoparse(new["end"]) - start
                new_start = prev_end + timedelta(minutes=1)
                if pause:
                    p_time, p_len = pause
                    if new_start.time() >= p_time:
                        new_start += timedelta(minutes=p_len)
                new_end = new_start + duration
                new["start"] = new_start.isoformat()
                new["end"] = new_end.isoformat()
        if "end" in new:
            prev_end = isoparse(new["end"])
        else:
            prev_end = datetime.now(tz=tz.gettz("Europe/Brussels"))
        adjusted.append(new)
    return adjusted

def apply_pomodoro(entries):
    bonus_map = [5,5,5,15]
    out = []
    for e in entries:
        if "end" not in e: continue
        start = isoparse(e["start"])
        end = isoparse(e["end"])
        minutes = int((end - start).total_seconds()//60)
        bonus = bonus_map[0] if minutes > 0 else 1
        for i in range(1,len(bonus_map)):
            if minutes >= (i+1)*15:
                bonus += bonus_map[i]
        new = e.copy()
        new["end"] = (end + timedelta(minutes=bonus)).isoformat()
        out.append(new)
    return out

# -----------------------
# ASCII Timeline
# -----------------------
def draw_timeline(entries, width=None, start_hour=7, end_hour=17):
    block_size_in_minutes = 5
    if width is None:
        width = shutil.get_terminal_size((120,20)).columns
    blocks = int((end_hour - start_hour)*60 // block_size_in_minutes)
    bar = [" "] * blocks

    for e in entries:
        if "end" not in e: continue
        s = isoparse(e["start"]).astimezone(tz.gettz("Europe/Brussels"))
        en = isoparse(e["end"]).astimezone(tz.gettz("Europe/Brussels"))
        start_idx = int(((s.hour*60 + s.minute) - start_hour*60)/block_size_in_minutes)
        end_idx = int(((en.hour*60 + en.minute) - start_hour*60)/block_size_in_minutes)
        if 0 <= start_idx <blocks:
            bar[start_idx] = "▟"
        for i in range(max(0,start_idx), min(blocks,end_idx)):
            if bar[i] == " ":
                bar[i] = "█"

    scale = "".join(f"{(start_hour + (i*block_size_in_minutes)//60):02}" if (i*block_size_in_minutes)%60==0 else " " for i in range(blocks))
    print(scale)
    print("".join(bar))

# -----------------------
# Main
# -----------------------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("filter", nargs="*")
    args = parser.parse_args()
    filters = args.filter

    data = run_timewarrior(filters)
    pause = parse_duration("T12:00PT45M")
    print("\n=== Graphe brut ===")
    draw_timeline(data, start_hour=7, end_hour=22)

    print("\n=== Graphe ajusté + pomodoro + pause ===")
    draw_timeline(adjust_no_gaps(apply_pomodoro(data), pause=pause), start_hour=7, end_hour=22)

if __name__ == "__main__":
    main()
