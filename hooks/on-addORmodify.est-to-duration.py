#!/usr/bin/env python3
"""
Taskwarrior hook: on-modify.est-to-duration
---
Intercepte l'UDA "est" (entier, 1 = 15 min) et le convertit
automatiquement en UDA "duration" (format ISO 8601, ex. PT45M).

Installation :
  cp on-modify.est-to-duration ~/.task/hooks/
  chmod +x ~/.task/hooks/on-modify.est-to-duration
"""

import json
import sys


def est_to_duration(est_value: int) -> str:
    """Convertit une valeur est (×15 min) en durée ISO 8601."""
    total_minutes = est_value * 15
    hours, minutes = divmod(total_minutes, 60)
    if hours and minutes:
        return f"PT{hours}H{minutes}M"
    elif hours:
        return f"PT{hours}H"
    else:
        return f"PT{minutes}M"


def main():
    # Taskwarrior passe deux lignes JSON sur stdin : original puis modifiée
    lines = sys.stdin.read().splitlines()
    if len(lines) == 1:
        modified = json.loads(lines[0])  # on-add
    elif len(lines) >= 2:
        modified = json.loads(lines[1])  # on-modify
    else:
        sys.exit(1)

    # Détecte la présence de l'UDA "est" dans la tâche modifiée
    est_raw = modified.get("est")

    if est_raw is not None:
        try:
            est_value = int(est_raw)
            if est_value <= 0:
                raise ValueError("est doit être un entier positif")
        except (ValueError, TypeError) as e:
            print(f"Hook est-to-duration : valeur 'est' invalide ({est_raw}) — {e}",
                  file=sys.stderr)
            print(json.dumps(modified))
            sys.exit(0)

        duration = est_to_duration(est_value)
        modified["duration"] = duration

        # Supprime l'UDA "est" pour ne pas polluer la tâche
        modified.pop("est", None)

        print(
            f"Hook est-to-duration : est:{est_value} → duration:{duration}",
            file=sys.stderr,
        )

    print(json.dumps(modified))
    sys.exit(0)


if __name__ == "__main__":
    main()
