#!/usr/bin/env python3
"""
Taskwarrior hook: on-add+on-modify.est-to-duration
---
Intercepte l'UDA "est" et la convertit en UDA "duration" (ISO 8601).

Deux modes selon la valeur de "est" :
  - Entier pur (ex: est:2)      → ×15 min   → duration:PT30M
  - Durée explicite (ex: est:2h, est:5min, est:PT1H30M)
                                → parsée directement → duration:PT2H, etc.

Formats de durée explicite reconnus :
  ISO 8601 : PT5M, PT1H, PT1H30M, PT90M …
  Informel  : 2h, 5min, 5m, 1h30m, 1h30min, 90min …

Installation :
  cp on-addORmodify_est-to-duration.py ~/.task/hooks/on-add.est-to-duration
  cp on-addORmodify_est-to-duration.py ~/.task/hooks/on-modify.est-to-duration
  chmod +x ~/.task/hooks/on-add.est-to-duration
  chmod +x ~/.task/hooks/on-modify.est-to-duration
"""

import json
import re
import sys


# ---------------------------------------------------------------------------
# Conversion helpers
# ---------------------------------------------------------------------------

def minutes_to_iso(total_minutes: int) -> str:
    """Convertit un nombre de minutes en durée ISO 8601 (PT…H…M)."""
    hours, minutes = divmod(total_minutes, 60)
    if hours and minutes:
        return f"PT{hours}H{minutes}M"
    elif hours:
        return f"PT{hours}H"
    else:
        return f"PT{minutes}M"


def est_units_to_iso(est_value: int) -> str:
    """Règle maison : 1 unité est = 15 minutes."""
    return minutes_to_iso(est_value * 15)


# Regex pour ISO 8601 partiel (PTxHyM, PTxH, PTyM)
_ISO_RE = re.compile(
    r'^PT(?:(\d+)H)?(?:(\d+)M)?$',
    re.IGNORECASE,
)

# Regex pour le format informel : [Xh][Ymin|Ym]
# Exemples : 2h, 5min, 5m, 1h30m, 1h30min, 90min
_INFORMAL_RE = re.compile(
    r'^(?:(\d+)\s*h)?\s*(?:(\d+)\s*min?)?$',
    re.IGNORECASE,
)


def parse_explicit_duration(value: str) -> int | None:
    """
    Tente de parser une durée explicite et retourne le total en minutes.
    Retourne None si le format n'est pas reconnu.
    """
    v = value.strip()

    # --- ISO 8601 ---
    m = _ISO_RE.match(v)
    if m:
        hours = int(m.group(1) or 0)
        minutes = int(m.group(2) or 0)
        if hours == 0 and minutes == 0:
            return None  # PT seul ou PT0H0M → invalide
        return hours * 60 + minutes

    # --- Format informel ---
    m = _INFORMAL_RE.match(v)
    if m and (m.group(1) or m.group(2)):  # au moins un groupe capturé
        hours = int(m.group(1) or 0)
        minutes = int(m.group(2) or 0)
        if hours == 0 and minutes == 0:
            return None
        return hours * 60 + minutes

    return None


def looks_like_explicit_duration(value: str) -> bool:
    """Retourne True si la valeur contient au moins une lettre (→ durée explicite)."""
    return bool(re.search(r'[a-zA-Z]', value))


# ---------------------------------------------------------------------------
# Main hook logic
# ---------------------------------------------------------------------------

def process(task: dict) -> dict:
    est_raw = task.get("est")
    if est_raw is None:
        return task

    est_str = str(est_raw).strip()

    if looks_like_explicit_duration(est_str):
        # L'utilisateur a saisi une durée textuelle : on la parse directement.
        total_minutes = parse_explicit_duration(est_str)
        if total_minutes is None or total_minutes <= 0:
            print(
                f"Hook est-to-duration : durée explicite non reconnue ({est_str!r}), "
                "tâche inchangée.",
                file=sys.stderr,
            )
            return task  # on laisse "est" intact plutôt que de perdre la valeur

        duration = minutes_to_iso(total_minutes)
        print(
            f"Hook est-to-duration : est:{est_str!r} interprété comme durée explicite "
            f"→ duration:{duration}",
            file=sys.stderr,
        )
    else:
        # Valeur entière : règle ×15 min.
        try:
            est_value = int(est_str)
            if est_value <= 0:
                raise ValueError("est doit être un entier positif")
        except (ValueError, TypeError) as e:
            print(
                f"Hook est-to-duration : valeur 'est' invalide ({est_raw!r}) — {e}",
                file=sys.stderr,
            )
            print(json.dumps(task, ensure_ascii=False))
            sys.exit(0)

        duration = est_units_to_iso(est_value)
        print(
            f"Hook est-to-duration : est:{est_value} (unités) → duration:{duration}",
            file=sys.stderr,
        )

    task["duration"] = duration
    task.pop("est", None)
    return task


def main():
    lines = sys.stdin.read().splitlines()
    if len(lines) == 1:
        task = json.loads(lines[0])   # on-add
    elif len(lines) >= 2:
        task = json.loads(lines[1])   # on-modify
    else:
        sys.exit(1)

    task = process(task)
    print(json.dumps(task, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
