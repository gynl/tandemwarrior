#!/usr/local/bin/python3
# ~/.task/hooks/on-modify-normalize-priority.py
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

    if len(data) != 2:
        print(f"Hook on-modify: attendu 2 JSON (old,new), reçu {len(data)}", file=sys.stderr)
        # Par sécurité, si protocole inattendu, renvoyer la dernière si dispo
        if data:
            sys.stdout.write(data[-1] + "\n")
        sys.exit(0)

    old_task = json.loads(data[0])  # non utilisé mais nécessaire au protocole
    new_task = json.loads(data[1])

    if UDA_NAME in new_task:
        v = normalize(new_task.get(UDA_NAME))
        if v in ALLOWED:
            new_task[UDA_NAME] = v
        else:
            print(
                f"Valeur invalide pour '{UDA_NAME}': {new_task.get(UDA_NAME)!r}. "
                f"Autorisées: {', '.join(sorted(ALLOWED))}",
                file=sys.stderr,
            )
            sys.exit(1)

    # ⚠️ Sortie: exactement 1 JSON (la tâche modifiée)
    sys.stdout.write(json.dumps(new_task) + "\n")

if __name__ == "__main__":
    main()
