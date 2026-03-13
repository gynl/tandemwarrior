#!/usr/local/bin/python3
# ~/.task/hooks/on-add-normalize-priority.py
import sys
import json

UDA_NAME = "priority"   # ou change le nom si tu utilises une UDA custom
ALLOWED = {"H", "M", "-", "L"}

def normalize(value):
    if value is None:
        return None
    v = str(value).strip()
    return v if v == "-" else v.upper()

def main():
    data = sys.stdin.read().splitlines()
    if len(data) != 1:
        print(f"Hook on-add: attendu 1 JSON, reçu {len(data)}", file=sys.stderr)
        # Par sécurité, si protocole inattendu, renvoyer tel quel la dernière
        if data:
            sys.stdout.write(data[-1] + "\n")
        sys.exit(0)

    task = json.loads(data[0])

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

    sys.stdout.write(json.dumps(task) + "\n")

if __name__ == "__main__":
    main()
