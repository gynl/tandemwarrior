#!/usr/bin/env python3
# ~/.task/hooks/on-add-normalize-priority.py
# Symlink: on-modify-normalize-priority.py -> on-add-normalize-priority.py
#
# Protocole Taskwarrior :
#   on-add    → 1 JSON sur stdin  (nouvelle tâche)
#   on-modify → 2 JSON sur stdin  (ancienne tâche, nouvelle tâche)
# Le script détecte le mode selon le nombre de lignes reçues.

import sys
import json

UDA_NAME = "priority"
ALLOWED = {"H", "M", "-", "L"}


def normalize(value):
    if value is None:
        return None
    v = str(value).strip()
    return v if v == "-" else v.upper()


def main():
    data = sys.stdin.read().splitlines()

    if len(data) == 1:
        # Mode on-add
        task = json.loads(data[0])
    elif len(data) == 2:
        # Mode on-modify : on ignore l'ancienne tâche, on traite la nouvelle
        task = json.loads(data[1])
    else:
        print(
            f"Hook normalize-priority: attendu 1 ou 2 JSON, reçu {len(data)}",
            file=sys.stderr,
        )
        if data:
            sys.stdout.write(data[-1] + "\n")
        sys.exit(0)

    if UDA_NAME in task:
        v = normalize(task.get(UDA_NAME))
        if v in ALLOWED:
            task[UDA_NAME] = v
        else:
            print(
                f"Valeur invalide pour '{UDA_NAME}': {task.get(UDA_NAME)!r}. "
                f"Autorisées: {', '.join(sorted(ALLOWED))}",
                file=sys.stderr,
            )
            sys.exit(1)

    sys.stdout.write(json.dumps(task, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
